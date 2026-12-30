"""자동 시험: python test_party.py  (AI와 인터넷을 쓰지 않는다)
모임끼리 섞이지 않는지, 권한이 지켜지는지, 돈과 시간 계산이 맞는지 본다"""
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import access
import calendars
import draws
import party
import roles
import store as st
from work import Errand, Work

folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
S = st.Store(f"{folder.name}/test.db")


def make(**change):
    s = party.new_settings("모임", st.today() + timedelta(days=3), "18:00", "21:00", "파티룸", "대전", 6, 15000) | change
    clean, problems = party.clean(s)
    assert not problems, problems
    return clean


def test_money():
    s = make(support=50000, room=80000)
    assert party.budget(s) == 60000
    assert party.split_cost(s, 104000) == {"total": 104000, "budget": 60000, "short": 44000, "people": 6, "per_person": 7400}
    assert party.split_cost(s, 60000)["per_person"] == 0


def test_food():
    rows = {(o["food"], o["way"]): o for o in party.food_options(make(order_at="17:50", meal_by="19:00"))}
    pizza = rows["피자", "배달"]
    assert (pizza["count"], pizza["total"], pizza["arrive"], pizza["in_time"]) == ("2판", 50000, "18:30", True)
    assert rows["피자", "픽업"]["arrive"] == "18:30"          # 준비 30분 + 오가는 10분
    assert not {(o["food"], o["way"]): o for o in party.food_options(make(order_at="17:00"))}["피자", "배달"]["in_time"]
    late = make(start="23:50", end="03:00", order_at="23:40", meal_by="00:50")
    assert party.food_options(late)[0]["in_time"]              # 자정을 넘는 모임
    assert list(party.hours(late))[-1] == 27 and "다음 날" in party.when(late)


def test_clean():
    base = make()
    for change in ({"title": " "}, {"people": 0}, {"fee": -1}, {"map_url": "javascript:alert(1)"}, {"roles": []}, {"members": ["가", "가"]}, {"end": "18:00"}):
        assert party.clean(base | change)[1], change
    empty = party.clean(base | {"items": [{"name": float("nan"), "price": float("nan")}], "foods": []})
    assert not empty[1] and empty[0]["items"] == []


def test_parties_do_not_mix():
    a, b = S.create(make(), "password-a"), S.create(make(), "password-b")
    S.buy(a, "과자", 10000)
    asked = S.request(a, "refund_item", {"item": "과자"})
    assert S.bought(b) == [] and S.waiting(b) == []
    assert "error" in S.decide(b, asked["approval_id"], True)          # 다른 모임의 신청은 승인할 수 없다
    assert "result" in S.decide(a, asked["approval_id"], True)
    assert "error" in S.decide(a, asked["approval_id"], True)          # 두 번 승인해도 한 번만
    S.delete(a)
    assert S.get(a) is None and S.bought(a) == [] and S.get(b)


def test_rules_are_in_code():
    a = S.create(make(), "password-a")
    S.buy(a, "케이크", 30000)
    asked = S.request(a, "refund_item", {"item": "케이크"})
    assert "error" in S.decide(a, asked["approval_id"], True, ["케이크"])
    assert S.bought(a)[0]["refunded_at"] is None
    w = Work(S, a, S.get(a)["settings"], {}, None)
    assert "error" in w.tools["refund_item"][0]("케이크")
    assert "허용되지 않은 도구" in w.run_tool("refund_item", '{"item": "과자"}', ["get_item"])


def test_access():
    a = S.create(make(), "password-a")
    row = lambda: S.get(a)
    assert S.login(a, None, "wrong")[0] is None
    leader = (None, S.login(a, None, "password-a")[0])
    assert access.check(S, row(), leader).is_leader
    assert S.add_staff(a, "민지", "staff-1", False, []) and not S.add_staff(a, "민지", "other-1", True, [])
    login = ("민지", S.login(a, "민지", "staff-1")[0])
    who = access.check(S, row(), login)
    assert who.is_staff and not who.is_manager and not who.can("settings") and not who.can("money")
    S.change_staff(a, "민지", False, ["money"])                        # 권한은 다시 로그인하지 않아도 바로 바뀐다
    who = access.check(S, row(), login)
    assert who.can("money") and not who.can("settings")
    S.change_staff(a, "민지", True, [])
    who = access.check(S, row(), login)
    assert who.is_manager and who.can("settings") and not who.is_leader
    S.change_staff(a, "민지", False, [], "new-pass")                   # 비밀번호가 바뀌면 들어와 있던 사람도 나간다
    assert access.check(S, row(), login).level == "guest"
    S.remove_staff(a, "민지")
    assert S.login(a, "민지", "new-pass")[0] is None
    S.set_leader_password(a, "password-new")
    assert access.check(S, row(), leader).level == "guest"
    b = S.create(make(), "password-a")
    assert access.check(S, S.get(b), leader).level == "guest"          # 같은 비밀번호여도 다른 모임에는 못 들어간다


def test_login_lock():
    a = S.create(make(), "password-a")
    for _ in range(st.MAX_FAILS):
        S.login(a, None, "wrong")
    assert "막혔습니다" in S.login(a, None, "password-a")[1]


def test_limits():
    old, st.LIMITS = st.LIMITS, {"guest": 3, "party": 5, "all": 1000}
    try:
        a = S.create(make(), "password-a")

        def call(guest):
            try:
                S.take_call(a, guest)
                return 1
            except st.LimitReached:
                return 0
        with ThreadPoolExecutor(8) as pool:
            assert sum(pool.map(call, [True] * 20)) == 3               # 한꺼번에 눌러도 한도를 넘지 않는다
            assert sum(pool.map(call, [False] * 20)) == 2              # 참여자가 다 써도 스태프 몫은 남는다
    finally:
        st.LIMITS = old


def test_settings_conflict_and_purge():
    a = S.create(make(), "password-a")
    assert S.save_settings(a, make(title="먼저"), 1) and not S.save_settings(a, make(title="나중"), 1)
    old = S.create(make() | {"day": (st.today() - timedelta(days=st.KEEP_DAYS + 1)).isoformat()}, "password-a")
    just = S.create(make() | {"day": (st.today() - timedelta(days=st.KEEP_DAYS)).isoformat()}, "password-a")
    S.purge()
    assert S.get(old) is None and S.get(just) and S.get(a)


def test_roles_and_game():
    for people, names in ((6, ["가"]), (2, list("가나다라마"))):
        fitted = roles.fit(names, people)
        assert len(fitted) == people and {r for g in fitted for r in g.split(roles.JOIN)} >= set(names)
        owners, *_ = roles.assign([str(i) for i in range(people)], fitted, {})
        assert set(owners) == set(fitted) and len(set(owners.values())) == people
    g = Errand(make())
    for step in (("go", "다이소"), ("buy", "모임용품"), ("go", "카페"), ("buy", "케이크"), ("arrive",)):
        g.do(*step)
    assert g.done and g.money == 45000


def test_yearend():
    s, problems = party.clean(party.new_settings("연말", st.today(), "18:00", "21:00", "우리 집", "대전", 6, 15000, True))
    assert not problems and len(s["items"]) == 8 and len(s["foods"]) == 3 and s["roles"] == party.YEAREND_ROLES
    a, b = st.Store(f"{folder.name}/one.db"), st.Store(f"{folder.name}/two.db")
    assert b.get(a.create(s, "password-a")) is None                                    # 두 앱의 모임은 섞이지 않는다


def test_calendar():
    link = "http://localhost/?m=abc"
    s = make(title="송년회, 2차; " + "가" * 30, day="2026-12-31", start="22:00", end="01:00")
    text = calendars.ics(s, link).decode()
    assert all(len(line.encode()) <= 75 for line in text.split("\r\n"))
    text = text.replace("\r\n ", "")
    assert "DTSTART:20261231T130000Z" in text and "DTEND:20261231T160000Z" in text       # 한국 22시~다음 날 1시
    assert "SUMMARY:송년회\\, 2차\\; " + "가" * 30 in text and link in text
    query = parse_qs(urlparse(calendars.google(s, link)).query)
    assert query["dates"] == ["20261231T130000Z/20261231T160000Z"] and query["text"] == [s["title"]]


def test_draws():
    for kind in draws.GAMES:
        for people in (2, 6, 36):
            dealt = draws.deal(kind, people, ["가", "나", "다"])
            assert sorted(who for who, _ in dealt) == list(range(people))              # 모두 한 번씩만 뽑힌다
            assert len(draws.bunch(people)[0]) == people
    assert [x for _, x in draws.deal("celebrate", 5, ["1등", "2등", "참가상"])] == ["1등", "2등", "참가상", "참가상", "참가상"]
    assert sorted(x for _, x in draws.deal("party", 4, ["커피", "꽝"])) == ["꽝", "꽝", "꽝", "커피"]


if __name__ == "__main__":
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_")]
    for name, test in tests:
        test()
        print("통과", name)
    print(f"{len(tests)}개 모두 통과")
