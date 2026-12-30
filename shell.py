"""두 앱의 뼈대: 화면 목록, 첫 화면, 권한 확인. app.py(모든 모임)와 yearend_app.py(연말 파티 전용)가 main()을 부른다"""
import html
import os
import time
from datetime import time as clock
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import streamlit as st

import access
import cards
import party
import roles
import scenes
import screens
import ui
from store import KEEP_DAYS, Store, today

# (화면, 탭 이름, 아이콘, 주소, 누가 보는가). guest는 모두, staff는 스태프부터, manager는 공동 모임장부터
TABS = [
    (screens.home, "모임", "🏠", "home", "guest"),
    (screens.items, "준비물", "🛍️", "items", "guest"),
    (roles.page, "역할 정하기", "🎉", "roles", "guest"),
    (screens.fee, "회비 계산", "🧮", "fee", "guest"),
    (screens.weather_page, "날씨", "⛅", "weather", "guest"),
    (screens.ask, "모임 질문", "💬", "ask", "guest"),
    ("lottery.py", "추첨기", "🎱", "lottery", "guest"),
    (cards.page, "카드 만들기", "💌", "cards", "guest"),
    (screens.errand, "심부름 게임", "🛒", "errand", "guest"),
    (screens.settings, "모임 설정", "⚙️", "settings", "staff"),
    (screens.menu, "메뉴 정하기", "🍕", "menu", "staff"),
    (screens.plan, "계획 검토", "🧐", "plan", "staff"),
    (screens.invite, "초대 문자", "📨", "invite", "staff"),
    (screens.fee_message, "회비 문자", "💸", "fee_message", "staff"),
    (screens.approvals, "신청 승인", "🧾", "approvals", "staff"),
    (screens.inbox, "문의함", "📬", "inbox", "staff"),
    (screens.bulk, "문의 한꺼번에", "📋", "bulk", "staff"),
    (screens.compare, "AI 비교", "🔍", "compare", "staff"),
    (screens.tool, "도구 호출", "🔧", "tool", "staff"),
    (screens.exam, "AI 시험", "💯", "exam", "staff"),
    (screens.staff, "스태프 관리", "🔑", "staff", "manager"),
]


# 연말 파티판에서 뺀 화면: 실제 모임 운영보다 AI를 시험하고 배우는 데 쓰는 것
NOT_IN_YEAREND = {"errand", "bulk", "compare", "tool", "exam"}


@st.cache_resource
def open_store(edition):
    return Store(name="yearend.db" if edition == "yearend" else "parties.db")        # 두 앱의 모임은 서로 섞이지 않는다


@st.cache_resource(ttl=3600)
def tidy(edition):
    """한 시간에 한 번, 지난 모임을 지운다"""
    open_store(edition).purge()
    return time.time()


def landing(store, yearend):
    mode = ui.mode_switcher("xmas" if today().month == 12 else "party")
    with st.container(key="card"):
        st.title("🎄 연말 파티 도우미" if yearend else "🎈 모임 준비 도우미", anchor=False)
        ui.skin_toggle()
        st.html(scenes.hero(mode, "파티를 만들고 링크만 보내세요!" if yearend else "모임을 만들고 링크만 보내세요!", ["산타와 함께 연말 파티를 준비해요."] if yearend else ["위에서 모임에 어울리는 모드를 골라 보세요."], st.session_state["study_skin"]))
        st.markdown("모임을 만들고 링크를 보내면, 친구들과 일정·회비·준비물·역할을 함께 볼 수 있습니다.  \n가입은 필요 없습니다.")
        if st.session_state.pop("not_found", False):
            st.warning("모임을 찾을 수 없습니다. 링크를 다시 확인해 주세요. 끝난 지 오래된 모임은 지워집니다.")
        with st.form("create", border=False):
            st.subheader("새 모임 만들기", anchor=False)
            title = st.text_input("모임 이름", "우리들의 연말 파티" if yearend else "", max_chars=40, placeholder="예: 연말 파티")
            a, b, c = st.columns(3)
            day = a.date_input("날짜", today().replace(month=12, day=31) if yearend else today() + timedelta(days=7), min_value=today(), max_value=today() + timedelta(days=730))
            start = b.time_input("시작", clock(18, 0), step=600)
            end = c.time_input("끝", clock(21, 0), step=600)
            a, b = st.columns(2)
            place = a.text_input("장소", max_chars=60, placeholder="예: 우리 집, ○○파티룸")
            city = b.text_input("지역 (날씨에 씁니다)", max_chars=40, placeholder="예: 전주, 서울 마포구")
            a, b = st.columns(2)
            people = a.number_input("인원", 1, party.MAX_PEOPLE, 6)
            fee = b.number_input("한 사람당 회비 (원)", 0, 100_000_000, 15000, 1000)
            a, b = st.columns(2)
            support = a.number_input("지원금 (원, 없으면 0)", 0, 100_000_000, 0, 1000)
            room = b.number_input("장소 대여비 (원, 없으면 0)", 0, 100_000_000, 0, 1000)
            password = st.text_input("모임장 비밀번호 (8자 이상)", type="password", max_chars=64, help="설정을 고칠 때 씁니다. 잊으면 되찾을 수 없으니 적어 두세요.")
            need = os.getenv("CREATE_CODE")
            code = st.text_input("초대 코드", type="password", max_chars=64) if need else None
            if st.form_submit_button("모임 만들기", type="primary"):
                raw = party.new_settings(title, day, start.strftime("%H:%M"), end.strftime("%H:%M"), place, city, int(people), int(fee), yearend) | {"theme": mode, "support": int(support), "room": int(room)}
                settings, problems = party.clean(raw)
                if len(password) < 8:
                    problems.append("비밀번호는 8자 이상이어야 합니다.")
                if need and code != need:
                    problems.append("초대 코드가 맞지 않습니다.")
                if problems:
                    st.error("\n\n".join(ui.md(p) for p in problems))
                else:
                    party_id = store.create(settings, password)
                    st.session_state.clear()
                    st.session_state.login = (None, store.get(party_id)["leader_hash"])
                    st.session_state.party_id = party_id
                    st.session_state["_flash"] = ("모임을 만들었습니다. '모임 설정'에서 준비물과 음식을 실제 값으로 바꿔 주세요.", "🎉")
                    st.query_params["m"] = party_id
                    st.rerun()
        with st.form("enter", border=False):
            st.subheader("받은 링크로 들어가기", anchor=False)
            link = st.text_input("모임 링크", max_chars=300)
            if st.form_submit_button("들어가기") and link.strip():
                st.query_params["m"] = parse_qs(urlparse(link.strip()).query).get("m", [link.strip()])[0]
                st.rerun()
        st.caption(f"모임이 끝나고 {KEEP_DAYS}일이 지나면 모든 내용을 자동으로 지웁니다. 전화번호나 계좌번호 같은 민감한 정보는 적지 마세요. "
                   "AI 기능을 쓰면 모임 정보와 질문이 OpenAI로 전송됩니다.")


def main(edition="all"):
    yearend = edition == "yearend"
    name, icon = ("연말 파티 도우미", "🎄") if yearend else ("모임 준비 도우미", "🎈")
    st.set_page_config(page_title=name, page_icon=icon)
    ui.keep_settings()
    store = open_store(edition)
    tidy(edition)
    ss = st.session_state
    asked = st.query_params.get("m")
    if asked and asked != ss.get("party_id"):          # 다른 모임의 링크로 왔으면 앞 모임의 로그인과 결과를 버린다
        ss.clear()
        ss.party_id = asked
    ss["edition"] = edition
    row = store.get(ss["party_id"]) if ss.get("party_id") else None
    if not row:
        if ss.pop("party_id", None):
            ss.not_found = True
            st.query_params.clear()
        st.navigation([st.Page(lambda: landing(store, yearend), title=name, icon=icon, url_path="start", default=True)], position="hidden").run()
        return
    st.query_params["m"] = row["id"]                    # 탭을 옮기면 주소에서 사라지므로 다시 적는다 (새로고침해도 남게)

    who = access.check(store, row, ss.get("login"))
    if ss.get("login") and who.level == "guest":
        ss.pop("login")
        ss["_flash"] = ("권한이 바뀌어 로그아웃되었습니다.", "🔒")
    here = urlparse(st.context.url or "")
    ss["_here"] = ui.Here(store, row["id"], row, who, f"{here.scheme}://{here.netloc}/?m={row['id']}")
    first = row["settings"]["theme"]

    allowed = {"guest"} | ({"staff"} if who.is_staff else set()) | ({"manager"} if who.is_manager else set())
    tabs = [t for t in TABS if t[4] in allowed and not (yearend and t[3] in NOT_IN_YEAREND)]          # 권한이 없는 화면은 주소를 직접 쳐도 열리지 않는다
    pages = []
    for i, (screen, title, icon, path, _) in enumerate(tabs):
        pages.append(st.Page(screen, title=title, icon=icon, url_path=path, default=i == 0))
    page = st.navigation(pages, position="hidden")
    ui.mode_switcher(first if first in ui.MODES else "party")
    ss["_pages"] = {t[3]: p for p, t in zip(pages, tabs)}

    def links(wanted):
        for i, (item, (_, title, icon, _, level)) in enumerate(zip(pages, tabs)):
            if (level == "guest") == wanted:
                with st.container(key=f"tab_{'on' if item == page else 'off'}_{i}"):
                    st.page_link(item, label=title, icon=icon)

    with st.container(key="tabs"):
        links(True)
    if who.is_staff:                                     # 준비하는 사람만 쓰는 화면은 접어 둔다. 그 안의 화면을 보는 동안에는 펼친다
        inside = next(t[4] for p, t in zip(pages, tabs) if p == page) != "guest"
        with st.container(key=f"toolbox_{int(inside)}"), st.expander("준비 도구", icon="🧰", expanded=inside), st.container(key="tools"):
            links(False)
    if who.is_staff:
        st.html(f'<p class="who">{"👑" if who.is_manager else "🙋"} {html.escape(who.label)}</p>')
    if "_flash" in ss:
        text, icon = ss.pop("_flash")
        st.toast(ui.md(text), icon=icon)
    if page.url_path == "lottery":                       # 이 화면은 자기 카드를 직접 그린다
        page.run()
    else:
        with st.container(key="card"):
            ui.skin_toggle()
            page.run()
