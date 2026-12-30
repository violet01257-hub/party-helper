"""저장소: 모든 모임의 데이터를 SQLite 파일 하나에 둔다. 모든 표에 party_id가 있고, 모든 조회가 party_id를 거친다
저장 위치는 환경 변수 DATA_DIR로 바꾼다. 배포할 때는 서버를 다시 켜도 지워지지 않는 디스크여야 한다"""
import hashlib
import json
import os
import secrets
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))        # 이 폴더의 .env만 읽는다 (위 폴더의 수업용 키를 쓰지 않는다). 아래 설정보다 먼저 읽어야 한다

KST = ZoneInfo("Asia/Seoul")             # 서버가 외국에 있어도 날짜는 한국 시간으로 센다
KEEP_DAYS = 30                           # 모임이 끝나고 이만큼 지나면 데이터를 지운다
MAX_FAILS, LOCK_SECONDS = 5, 300         # 비밀번호를 5번 틀리면 5분 동안 막는다
MAX_OPEN_INQUIRIES = 100
MAX_WAITING = 50
MAX_STAFF = 20

LIMITS = {"guest": int(os.getenv("AI_DAILY_GUEST", "40")),        # 모임 하나에서 참여자 모두가 하루에 쓰는 AI 호출
          "party": int(os.getenv("AI_DAILY_PARTY", "150")),       # 모임 하나가 하루에 쓰는 AI 호출
          "all": int(os.getenv("AI_DAILY_TOTAL", "1000"))}        # 서비스 전체가 하루에 쓰는 AI 호출

SCHEMA = """
CREATE TABLE IF NOT EXISTS parties (
    id TEXT PRIMARY KEY, settings TEXT NOT NULL, owners TEXT NOT NULL DEFAULT '{}', version INTEGER NOT NULL DEFAULT 1,
    leader_hash TEXT NOT NULL, day TEXT NOT NULL, created_at TEXT NOT NULL,
    fails INTEGER NOT NULL DEFAULT 0, locked_until REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS staff (
    party_id TEXT NOT NULL REFERENCES parties(id) ON DELETE CASCADE, name TEXT, hash TEXT NOT NULL,
    co_leader INTEGER NOT NULL DEFAULT 0, grants TEXT NOT NULL DEFAULT '[]', PRIMARY KEY (party_id, name));
CREATE TABLE IF NOT EXISTS purchases (
    party_id TEXT NOT NULL REFERENCES parties(id) ON DELETE CASCADE, item TEXT, price INTEGER, refunded_at TEXT, PRIMARY KEY (party_id, item));
CREATE TABLE IF NOT EXISTS bringing (
    party_id TEXT NOT NULL REFERENCES parties(id) ON DELETE CASCADE, item TEXT, name TEXT, PRIMARY KEY (party_id, item));
CREATE TABLE IF NOT EXISTS approvals (
    id INTEGER PRIMARY KEY AUTOINCREMENT, party_id TEXT NOT NULL REFERENCES parties(id) ON DELETE CASCADE,
    tool TEXT, arguments TEXT, status TEXT DEFAULT '대기', result TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS inquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT, party_id TEXT NOT NULL REFERENCES parties(id) ON DELETE CASCADE,
    author TEXT, question TEXT, category TEXT, route TEXT DEFAULT '미처리', draft TEXT, created_at TEXT, finished_at TEXT);
CREATE TABLE IF NOT EXISTS usage (day TEXT, scope TEXT, calls INTEGER, PRIMARY KEY (day, scope));
"""


class LimitReached(Exception):
    """하루 사용 한도를 넘음"""


def now():
    return datetime.now(KST).isoformat(timespec="seconds")


def today():
    return datetime.now(KST).date()


def hash_password(password):
    salt = secrets.token_bytes(16)
    return salt.hex() + ":" + hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


def same_password(password, stored):
    if not stored:
        return False
    salt, digest = stored.split(":")
    return secrets.compare_digest(digest, hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex())


class Store:
    def __init__(self, path=None, name="parties.db"):
        self.path = Path(path or Path(os.getenv("DATA_DIR", Path(__file__).parent / "data")) / name)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        con = self._connect()
        try:
            con.execute("PRAGMA journal_mode=WAL")          # 여러 명이 동시에 읽고 써도 덜 막힌다
            con.executescript(SCHEMA)
        finally:
            con.close()

    def _connect(self):
        con = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        return con

    def _write(self, work):
        """work(con)을 한 덩어리로 실행한다. 도중에 에러가 나면 모두 취소한다"""
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            try:
                out = work(con)
                con.execute("COMMIT")
                return out
            except BaseException:
                con.execute("ROLLBACK")
                raise
        finally:
            con.close()

    def run(self, sql, params=()):
        return self._write(lambda con: [dict(r) for r in con.execute(sql, params).fetchall()])

    # ---------------------------------------------------- 모임
    def create(self, settings, password, party_id=None):
        party_id = party_id or secrets.token_urlsafe(12)     # 추측할 수 없는 주소
        self.run("INSERT INTO parties (id, settings, leader_hash, day, created_at) VALUES (?,?,?,?,?)",
                 (party_id, json.dumps(settings, ensure_ascii=False), hash_password(password), settings["day"], now()))
        return party_id

    def get(self, party_id):
        rows = self.run("SELECT * FROM parties WHERE id=?", (party_id,))
        return rows[0] | {"settings": json.loads(rows[0]["settings"]), "owners": json.loads(rows[0]["owners"])} if rows else None

    def save_settings(self, party_id, settings, version):
        """그사이 다른 사람이 먼저 고쳤으면 덮어쓰지 않고 False를 돌려준다"""
        return bool(self.run("UPDATE parties SET settings=?, day=?, version=version+1 WHERE id=? AND version=? RETURNING id",
                             (json.dumps(settings, ensure_ascii=False), settings["day"], party_id, version)))

    def save_owners(self, party_id, owners):
        self.run("UPDATE parties SET owners=? WHERE id=?", (json.dumps(owners, ensure_ascii=False), party_id))

    def set_leader_password(self, party_id, password):
        self.run("UPDATE parties SET leader_hash=? WHERE id=?", (hash_password(password), party_id))

    def delete(self, party_id):
        self.run("DELETE FROM parties WHERE id=?", (party_id,))

    def purge(self):
        """모임이 끝나고 KEEP_DAYS일이 지난 모임과 오래된 사용량 기록을 지운다"""
        self.run("DELETE FROM parties WHERE day < ?", ((today() - timedelta(days=KEEP_DAYS)).isoformat(),))
        self.run("DELETE FROM usage WHERE day < ?", ((today() - timedelta(days=7)).isoformat(),))

    # ---------------------------------------------------- 스태프와 로그인
    def staff(self, party_id):
        rows = self.run("SELECT name, hash, co_leader, grants FROM staff WHERE party_id=? ORDER BY co_leader DESC, name", (party_id,))
        return [r | {"co_leader": bool(r["co_leader"]), "grants": json.loads(r["grants"])} for r in rows]

    def add_staff(self, party_id, name, password, co_leader, grants):
        """같은 이름이 있거나 자리가 없으면 False"""
        hashed = hash_password(password)

        def work(con):
            if con.execute("SELECT count(*) FROM staff WHERE party_id=?", (party_id,)).fetchone()[0] >= MAX_STAFF:
                return False
            return bool(con.execute("INSERT OR IGNORE INTO staff VALUES (?,?,?,?,?) RETURNING name",
                                    (party_id, name, hashed, int(co_leader), json.dumps(list(grants)))).fetchone())
        return self._write(work)

    def change_staff(self, party_id, name, co_leader, grants, password=None):
        self.run("UPDATE staff SET co_leader=?, grants=? WHERE party_id=? AND name=?", (int(co_leader), json.dumps(list(grants)), party_id, name))
        if password:                                         # 비밀번호가 바뀌면 이미 들어와 있던 사람도 나간다
            self.run("UPDATE staff SET hash=? WHERE party_id=? AND name=?", (hash_password(password), party_id, name))

    def remove_staff(self, party_id, name):
        self.run("DELETE FROM staff WHERE party_id=? AND name=?", (party_id, name))

    def login(self, party_id, name, password):
        """name이 None이면 모임장. 맞으면 (저장된 비밀번호 표시, None), 틀리면 (None, 이유)"""
        party = self.get(party_id)
        if not party:
            return None, "모임을 찾을 수 없습니다."
        if party["locked_until"] > time.time():
            return None, "비밀번호를 여러 번 틀려 잠시 막혔습니다. 5분 뒤에 다시 해 주세요."
        stored = party["leader_hash"] if name is None else next((s["hash"] for s in self.staff(party_id) if s["name"] == name), None)
        if same_password(password, stored):
            self.run("UPDATE parties SET fails=0 WHERE id=?", (party_id,))
            return stored, None
        self.run("UPDATE parties SET locked_until=CASE WHEN fails+1>=? THEN ? ELSE locked_until END, fails=CASE WHEN fails+1>=? THEN 0 ELSE fails+1 END WHERE id=?",
                 (MAX_FAILS, time.time() + LOCK_SECONDS, MAX_FAILS, party_id))
        return None, "비밀번호가 맞지 않습니다."

    # ---------------------------------------------------- AI 사용량
    def take_call(self, party_id, guest):
        """AI를 부르기 전에 한 번을 먼저 센다. 한도를 넘으면 부르지 않는다"""
        day = today().isoformat()
        scopes = [("all", "all", "오늘 서비스 전체의"), ("party", f"party:{party_id}", "오늘 이 모임의")]
        if guest:
            scopes.append(("guest", f"guest:{party_id}", "오늘 참여자용"))

        def work(con):
            for kind, scope, label in scopes:
                row = con.execute("SELECT calls FROM usage WHERE day=? AND scope=?", (day, scope)).fetchone()
                if (row["calls"] if row else 0) >= LIMITS[kind]:
                    raise LimitReached(f"{label} AI 사용 한도를 다 썼습니다. 내일 다시 쓸 수 있습니다.")
            for _, scope, _ in scopes:
                con.execute("INSERT INTO usage VALUES (?,?,1) ON CONFLICT (day, scope) DO UPDATE SET calls=calls+1", (day, scope))
        self._write(work)

    def used(self, party_id):
        """오늘 쓴 AI 호출: [(이름, 쓴 횟수, 한도)]"""
        rows = {r["scope"]: r["calls"] for r in self.run("SELECT scope, calls FROM usage WHERE day=?", (today().isoformat(),))}
        return [("이 모임 전체", rows.get(f"party:{party_id}", 0), LIMITS["party"]), ("그중 참여자", rows.get(f"guest:{party_id}", 0), LIMITS["guest"])]

    def calls_left(self, party_id, guest):
        used = {r["scope"]: r["calls"] for r in self.run("SELECT scope, calls FROM usage WHERE day=?", (today().isoformat(),))}
        left = [LIMITS["all"] - used.get("all", 0), LIMITS["party"] - used.get(f"party:{party_id}", 0)]
        if guest:
            left.append(LIMITS["guest"] - used.get(f"guest:{party_id}", 0))
        return max(0, min(left))

    # ---------------------------------------------------- 준비물
    def bought(self, party_id):
        return self.run("SELECT item, price, refunded_at FROM purchases WHERE party_id=? ORDER BY item", (party_id,))

    def bringing(self, party_id):
        return {r["item"]: r["name"] for r in self.run("SELECT item, name FROM bringing WHERE party_id=?", (party_id,))}

    def buy(self, party_id, item, price):
        self.run("INSERT INTO purchases VALUES (?,?,?,NULL) ON CONFLICT (party_id, item) DO UPDATE SET price=excluded.price, refunded_at=NULL",
                 (party_id, item, price))

    def unbuy(self, party_id, item):
        self.run("DELETE FROM purchases WHERE party_id=? AND item=?", (party_id, item))

    def unbring(self, party_id, item):
        self.run("DELETE FROM bringing WHERE party_id=? AND item=?", (party_id, item))

    # ---------------------------------------------------- 승인함
    def request(self, party_id, tool, args):
        """바로 실행하지 않고 승인함에 넣는다. 같은 신청이 기다리고 있으면 새로 만들지 않는다"""
        text = json.dumps(args, ensure_ascii=False, sort_keys=True)

        def work(con):
            waiting = con.execute("SELECT id, arguments FROM approvals WHERE party_id=? AND tool=? AND status='대기'", (party_id, tool)).fetchall()
            for row in waiting:
                if row["arguments"] == text:
                    return {"status": "이미 승인 대기 중", "approval_id": row["id"]}
            if len(waiting) >= MAX_WAITING:
                return {"error": "기다리는 신청이 너무 많다. 모임장이 먼저 처리해야 한다"}
            row = con.execute("INSERT INTO approvals (party_id, tool, arguments, created_at) VALUES (?,?,?,?) RETURNING id",
                              (party_id, tool, text, now())).fetchone()
            return {"status": "승인 대기", "approval_id": row["id"], "안내": "모임장이나 스태프가 승인하면 처리된다. 아직 완료가 아니다."}
        return self._write(work)

    def waiting(self, party_id):
        rows = self.run("SELECT * FROM approvals WHERE party_id=? AND status='대기' ORDER BY id", (party_id,))
        return [r | {"arguments": json.loads(r["arguments"])} for r in rows]

    def decide(self, party_id, approval_id, yes, no_refund=()):
        """승인하면 그때 실행한다. 두 번 눌러도 한 번만 실행된다. 규칙은 AI가 아니라 코드가 지킨다"""
        def work(con):
            row = con.execute("SELECT * FROM approvals WHERE id=? AND party_id=? AND status='대기'", (approval_id, party_id)).fetchone()
            if not row:
                return {"error": "이미 처리했거나 없는 신청입니다."}
            args = json.loads(row["arguments"])
            out = {"result": "거절했습니다."} if not yes else ACTIONS[row["tool"]](con, party_id, args, no_refund)
            status = "거절" if not yes else "실패" if "error" in out else "승인"
            con.execute("UPDATE approvals SET status=?, result=? WHERE id=?", (status, json.dumps(out, ensure_ascii=False), approval_id))
            return out
        return self._write(work)

    # ---------------------------------------------------- 문의함
    def ask(self, party_id, author, question):
        def work(con):
            waiting = con.execute("SELECT count(*) FROM inquiries WHERE party_id=? AND route='미처리'", (party_id,)).fetchone()[0]
            if waiting >= MAX_OPEN_INQUIRIES:
                return False
            con.execute("INSERT INTO inquiries (party_id, author, question, created_at) VALUES (?,?,?,?)", (party_id, author, question, now()))
            return True
        return self._write(work)

    def inquiries(self, party_id):
        return self.run("SELECT * FROM inquiries WHERE party_id=? ORDER BY id", (party_id,))

    def finish(self, party_id, inquiry_id, category, route, draft):
        self.run("UPDATE inquiries SET category=?, route=?, draft=?, finished_at=? WHERE id=? AND party_id=?",
                 (category, route, draft, now(), inquiry_id, party_id))


def _refund(con, party_id, args, no_refund):
    item = args["item"]
    if item in no_refund:
        return {"error": f"{item}: 환불이 안 되는 물건입니다."}
    done = con.execute("UPDATE purchases SET refunded_at=? WHERE party_id=? AND item=? AND refunded_at IS NULL RETURNING price",
                       (now(), party_id, item)).fetchone()
    return {"result": f"{item} {done['price']:,}원을 환불 처리했습니다."} if done else {"error": f"{item}: 산 물건이 아니거나 이미 환불했습니다."}


def _bring(con, party_id, args, _):
    item, name = args["item"], args["name"]
    if con.execute("SELECT 1 FROM purchases WHERE party_id=? AND item=? AND refunded_at IS NULL", (party_id, item)).fetchone():
        return {"error": f"{item}: 이미 산 물건입니다."}
    added = con.execute("INSERT OR IGNORE INTO bringing VALUES (?,?,?) RETURNING item", (party_id, item, name)).fetchone()
    return {"result": f"{item}: {name} 님이 가져옵니다."} if added else {"error": f"{item}: 다른 사람이 가져오기로 했습니다."}


ACTIONS = {"refund_item": _refund, "bring_item": _bring}
