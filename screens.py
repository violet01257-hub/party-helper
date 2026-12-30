"""모임 화면들. 데이터를 바꾸는 버튼은 누를 때마다 권한을 다시 확인한 뒤에 처리한다 (app.py가 매번 새로 확인한 here().who를 쓴다)"""
import csv
import io
from datetime import time

import pandas as pd
import streamlit as st

import access
import calendars
import party
import scenes
import weather
from ui import attempt, calls_left, describe, here, md, question_box, yearend
from work import Errand

UNDECIDED = "미정"


def flash(text, icon="✅"):
    """화면을 다시 그린 뒤에 보여 줄 알림"""
    st.session_state["_flash"] = (text, icon)
    st.rerun()


def show_done(out):
    flash(out["error"], "✋") if "error" in out else flash(out["result"])


# ------------------------------------------------------------ 모임
def home():
    h = here()
    s = h.s
    st.title(md(s["title"]), anchor=False)
    mode = st.session_state["theme"]
    st.html(scenes.hero(mode, scenes.GREET[mode], [f"📅 {party.when(s)}", f"📍 {s['place']} ({s['city']})", f"👥 {s['people']}명 · 회비 {s['fee']:,}원"], st.session_state["study_skin"]))
    if s["map_url"]:
        st.link_button("지도 보기", s["map_url"], icon=":material/map:")
    with st.expander("📅 내 캘린더에 추가"):
        with st.container(horizontal=True):
            st.link_button("구글 캘린더", calendars.google(s, h.link), icon=":material/open_in_new:")
            st.download_button("일정 파일 받기 (네이버·애플 등)", calendars.ics(s, h.link), "moim.ics", "text/calendar", icon=":material/download:", on_click="ignore")
        st.caption("네이버 캘린더: PC에서 캘린더 이름 옆 화살표 → 가져오기/내보내기 → 파일 업로드로 받은 파일을 넣습니다.  \n"
                   "모임장이 나중에 일정을 바꿔도 캘린더는 저절로 바뀌지 않습니다. 바뀌면 전에 넣은 일정을 지우고 다시 넣어 주세요.")
    if s["diet"]:
        st.text(f"🍽️ 음식 주의: {s['diet']}")
    if s["notes"]:
        with st.container(border=True):
            st.text(s["notes"])
    if h.row["owners"]:
        st.subheader("역할 담당", anchor=False)
        st.text("\n".join(f"{role}: {name}" for role, name in h.row["owners"].items()))

    st.subheader("문의 남기기", anchor=False)
    with st.form("inquiry", clear_on_submit=True, border=False):
        name = st.text_input("이름", max_chars=20)
        q = st.text_input("모임장에게 할 말", max_chars=200, placeholder="예: 저 30분 늦을 것 같아요")
        if st.form_submit_button("남기기", icon=":material/mail:"):
            if not name.strip() or not q.strip():
                st.warning("이름과 할 말을 모두 써 주세요.")
            elif h.store.ask(h.id, name.strip(), q.strip()):
                flash("문의를 남겼습니다. 모임장과 스태프가 확인합니다.")
            else:
                st.warning("쌓인 문의가 너무 많습니다. 모임장이 먼저 확인해야 합니다.")

    if h.who.is_staff:
        st.subheader("친구에게 보낼 링크", anchor=False)
        st.code(h.link, language=None, wrap_lines=True)
        st.caption("링크를 가진 사람은 누구나 이 모임을 볼 수 있습니다. 모임 단톡방에만 올려 주세요.")
        if st.button("로그아웃", icon=":material/logout:"):
            st.session_state.pop("login", None)
            st.rerun()
    else:
        with st.expander("모임장·스태프 로그인"), st.form("login_form", border=False):
            who = st.selectbox("이름", ["모임장"] + [x["name"] for x in h.store.staff(h.id)])
            password = st.text_input("비밀번호", type="password", max_chars=64)
            if st.form_submit_button("로그인", type="primary"):
                name = None if who == "모임장" else who
                stamp, problem = h.store.login(h.id, name, password)
                if stamp:
                    st.session_state.login = (name, stamp)
                    st.rerun()
                st.error(problem)


def _clock(label, value, key):
    hour, minute = map(int, value.split(":"))
    return st.time_input(label, time(hour, minute), step=600, key=key)


def settings():
    h = here()
    s, v = h.s, h.row["version"]
    st.title("⚙️ 모임 설정", anchor=False)
    if not h.who.can("settings"):
        st.info("설정과 예산은 모임장이 허락한 스태프만 고칠 수 있습니다.", icon="🔒")
        st.text(party.facts(s, h.row["owners"]))
        return
    with st.form(f"settings_{v}", border=False):
        raw = {"title": st.text_input("모임 이름", s["title"], max_chars=40)}
        a, b, c = st.columns(3)
        raw["day"] = a.date_input("날짜", party.day_of(s)).isoformat()
        with b:
            raw["start"] = _clock("시작", s["start"], f"start_{v}").strftime("%H:%M")
        with c:
            raw["end"] = _clock("끝", s["end"], f"end_{v}").strftime("%H:%M")
        a, b = st.columns(2)
        raw["place"] = a.text_input("장소", s["place"], max_chars=60)
        raw["city"] = b.text_input("지역 (날씨에 씁니다)", s["city"], max_chars=40, help="예: 전주, 대전 유성구 봉명동")
        raw["map_url"] = st.text_input("지도 링크 (없으면 비워 두기)", s["map_url"], max_chars=300)
        raw["theme"] = s["theme"] if yearend() else st.pills("화면 모드", list(party.THEMES), default=s["theme"] if s["theme"] in party.THEMES else "party", required=True, format_func=party.THEMES.get, help="참여자가 처음 보는 모드입니다. 각자 자기 화면에서 바꿔 볼 수 있습니다.")

        st.subheader("인원과 예산", anchor=False)
        cols = st.columns(4)
        for col, (key, label, step) in zip(cols, (("people", "인원", 1), ("fee", "한 사람당 회비", 1000), ("support", "지원금", 1000), ("room", "장소 대여비", 1000))):
            raw[key] = col.number_input(label, 1 if key == "people" else 0, value=s[key], step=step)
        st.caption("남은 예산 = 회비 × 인원 + 지원금 − 장소 대여비. 장소 대여비는 준비물에 또 넣지 마세요. 두 번 빠집니다.")
        raw["diet"] = st.text_input("못 먹는 음식과 주의할 점", s["diet"], max_chars=300, help="참여자 모두에게 보입니다. 이름은 빼고 적는 것이 좋습니다.")
        raw["members"] = st.text_input("멤버 이름 (쉼표로 나누기)", ", ".join(s["members"]), help="참여자 모두에게 보입니다. 별명도 좋습니다.").split(",")
        raw["roles"] = st.text_input("역할 (쉼표로 나누기)", ", ".join(s["roles"])).split(",")
        raw["notes"] = st.text_area("그 밖의 안내", s["notes"], max_chars=800, placeholder="예: 9시까지 퇴실, 쓰레기는 1층 분리수거장, 주차 불가")

        st.subheader("준비물", anchor=False)
        st.caption("처음에는 예시 값이 들어 있습니다. 실제 물건과 가격으로 바꿔 주세요. 파는 곳이 여러 곳이면 쉼표로 나눕니다.")
        raw["items"] = st.data_editor(pd.DataFrame(s["items"], columns=["name", "price", "shops", "refundable", "must"]), num_rows="dynamic", hide_index=True, key=f"items_{v}", column_config={
            "name": "이름", "price": st.column_config.NumberColumn("가격 (원)", min_value=0, step=100), "shops": "파는 곳",
            "refundable": st.column_config.CheckboxColumn("환불 됨", default=True), "must": st.column_config.CheckboxColumn("꼭 필요", default=False)}).to_dict("records")

        st.subheader("음식", anchor=False)
        a, b, c = st.columns(3)
        with a:
            raw["order_at"] = _clock("주문할 시각", s["order_at"], f"order_{v}").strftime("%H:%M")
        with b:
            raw["meal_by"] = _clock("늦어도 도착할 시각", s["meal_by"], f"meal_{v}").strftime("%H:%M")
        raw["travel_min"] = c.number_input("픽업 오가는 시간 (분)", 0, 600, s["travel_min"], 5)
        st.caption("처음에는 예시 값이 들어 있습니다. 배달이나 픽업이 안 되면 그 가격을 0으로 둡니다.")
        minute = lambda label: st.column_config.NumberColumn(label, min_value=0, step=5)
        won = lambda label: st.column_config.NumberColumn(label, min_value=0, step=500)
        raw["foods"] = st.data_editor(pd.DataFrame(s["foods"], columns=["name", "unit", "serves", "delivery_price", "delivery_min", "pickup_price", "pickup_min"]), num_rows="dynamic", hide_index=True, key=f"foods_{v}", column_config={
            "name": "이름", "unit": "세는 말", "serves": st.column_config.NumberColumn("몇 인분", min_value=1, step=1), "delivery_price": won("배달 가격"), "delivery_min": minute("배달 (분)"),
            "pickup_price": won("픽업 가격"), "pickup_min": minute("픽업 준비 (분)")}).to_dict("records")
        sent = st.form_submit_button("저장", type="primary", icon=":material/save:")
    if sent:
        new, problems = party.clean(raw)
        if problems:
            st.error("\n\n".join(md(x) for x in problems), title="고칠 곳이 있습니다")
        elif h.store.save_settings(h.id, new, v):
            flash("저장했습니다.")
        else:
            st.error("그사이 다른 사람이 설정을 고쳤습니다. 새로고침해서 확인한 뒤 다시 고쳐 주세요.")


def staff():
    h = here()
    st.title("🔑 스태프 관리", anchor=False)
    if not h.who.is_manager:
        return
    st.markdown("스태프는 모든 탭을 쓸 수 있습니다. 중요한 기능은 여기서 허락한 사람만 씁니다.")
    people = h.store.staff(h.id)
    for x in people:
        locked = x["co_leader"] and not h.who.is_leader            # 공동 모임장은 다른 공동 모임장을 바꾸지 못한다
        with st.expander(f"{'👑 공동 모임장' if x['co_leader'] else '🙋 스태프'} · {md(x['name'])}"):
            if locked:
                st.caption("공동 모임장은 모임장만 바꿀 수 있습니다.")
                continue
            with st.form(f"staff_{x['name']}", border=False):
                co, grants = _staff_fields(h, x)
                password = st.text_input("새 비밀번호 (바꿀 때만)", type="password", max_chars=64)
                save, remove = st.columns(2)
                if save.form_submit_button("저장", type="primary"):
                    if password and len(password) < 6:
                        st.error("비밀번호는 6자 이상이어야 합니다.")
                    else:
                        h.store.change_staff(h.id, x["name"], co, grants, password or None)
                        flash("저장했습니다.")
                if remove.form_submit_button("스태프에서 빼기"):
                    h.store.remove_staff(h.id, x["name"])
                    flash("스태프에서 뺐습니다. 이제 참여자 화면만 보입니다.")
    st.subheader("스태프 추가", anchor=False)
    with st.form("staff_new", border=False):
        name = st.text_input("이름", max_chars=20).strip()
        password = st.text_input("이 사람이 쓸 비밀번호 (6자 이상)", type="password", max_chars=64)
        co, grants = _staff_fields(h, {"co_leader": False, "grants": [], "name": "new"})
        if st.form_submit_button("추가", type="primary"):
            if not name or name == "모임장" or len(password) < 6:
                st.error("이름과 6자 이상의 비밀번호를 넣어 주세요. '모임장'은 이름으로 쓸 수 없습니다.")
            elif h.store.add_staff(h.id, name, password, co, grants):
                flash("추가했습니다. 이름과 비밀번호를 그 사람에게 따로 알려 주세요.")
            else:
                st.error("같은 이름이 있거나 더 추가할 수 없습니다.")

    st.subheader("오늘 AI 사용량", anchor=False)
    for name, used, limit in h.store.used(h.id):
        st.progress(min(1.0, used / max(1, limit)), f"{name}: {used}번 / {limit}번 ({used * 100 // max(1, limit)}%)")
    st.caption("밤 12시에 다시 0이 됩니다. 한도를 다 쓰면 AI 기능만 멈추고 나머지는 그대로 쓸 수 있습니다.")

    if h.who.is_leader:
        st.subheader("모임장만 하는 일", anchor=False)
        with st.expander("모임장 비밀번호 바꾸기"), st.form("leader_password", border=False, clear_on_submit=True):
            new = st.text_input("새 비밀번호 (8자 이상)", type="password", max_chars=64)
            if st.form_submit_button("바꾸기"):
                if len(new) < 8:
                    st.error("8자 이상이어야 합니다.")
                else:
                    h.store.set_leader_password(h.id, new)
                    st.session_state.login = (None, h.store.get(h.id)["leader_hash"])
                    flash("바꿨습니다.")
        with st.expander("모임 지우기"), st.form("delete", border=False):
            st.warning("모임의 모든 내용이 지워지고 되돌릴 수 없습니다.")
            sure = st.text_input("지우려면 모임 이름을 그대로 써 주세요")
            if st.form_submit_button("모임 지우기"):
                if sure.strip() == h.s["title"]:
                    h.store.delete(h.id)
                    st.session_state.clear()
                    st.query_params.clear()
                    st.rerun()
                st.error("모임 이름이 다릅니다.")


def _staff_fields(h, x):
    co = st.checkbox("공동 모임장으로 지정 (모임 삭제와 공동 모임장 지정만 빼고 모두 할 수 있음)", x["co_leader"], key=f"co_{x['name']}") if h.who.is_leader else x["co_leader"]
    st.caption("따로 허락할 기능")
    return co, [g for g, label in access.GRANTS.items() if st.checkbox(label, g in x["grants"], key=f"grant_{x['name']}_{g}")]


# ------------------------------------------------------------ 준비
def items():
    h = here()
    st.title("🛍️ 준비물", anchor=False)
    bought = {b["item"]: b for b in h.store.bought(h.id)}
    bringing = h.store.bringing(h.id)
    asked = {(w["arguments"]["item"]) for w in h.store.waiting(h.id) if w["tool"] == "bring_item"}
    money = h.who.can("money")
    open_items = []
    for i in h.s["items"]:
        name, have = i["name"], bought.get(i["name"])
        have = have if have and not have["refunded_at"] else None
        with st.container(border=True, horizontal=True, vertical_alignment="center"):
            state = f"✅ 샀음 ({have['price']:,}원)" if have else f"🎒 {bringing[name]} 님이 가져옴" if name in bringing else "⏳ 가져오기 승인 대기" if name in asked else "⬜ 아직 없음"
            st.text(f"{party.item_text(i)}{' · 꼭 필요' if i['must'] else ''}\n{state}")
            if money and have and st.button("산 기록 지우기", key=f"unbuy_{name}"):
                h.store.unbuy(h.id, name)
                st.rerun()
            elif money and name in bringing and st.button("취소", key=f"unbring_{name}"):
                h.store.unbring(h.id, name)
                st.rerun()
            elif money and not have and name not in bringing and st.button("샀어요", key=f"buy_{name}"):
                h.store.buy(h.id, name, i["price"])
                st.rerun()
        if not have and name not in bringing:
            open_items.append(name)
    if not h.s["items"]:
        st.caption("아직 준비물이 없습니다.")
    spent = sum(b["price"] for b in bought.values() if not b["refunded_at"])
    st.caption(f"지금까지 산 물건: {spent:,}원 / 남은 예산: {party.budget(h.s) - spent:,}원")
    if open_items:
        st.subheader("제가 가져올게요", anchor=False)
        with st.form("bring", border=False, clear_on_submit=True):
            item = st.selectbox("물건", open_items)
            name = st.text_input("이름", max_chars=20).strip()
            if st.form_submit_button("신청하기", type="primary"):
                if not name:
                    st.warning("이름을 써 주세요.")
                else:
                    out = h.store.request(h.id, "bring_item", {"item": item, "name": name})
                    flash(out.get("error") or "신청했습니다. 모임장이 승인하면 확정됩니다.")


def approvals():
    h = here()
    st.title("🧾 신청 승인", anchor=False)
    st.markdown("AI와 참여자는 신청만 합니다. 승인해야 실제로 처리됩니다.")
    if not h.who.can("money"):
        st.info("승인은 모임장이 허락한 스태프만 할 수 있습니다.", icon="🔒")
    rows = h.store.waiting(h.id)
    if not rows:
        st.caption("기다리는 신청이 없습니다.")
    for row in rows:
        a = row["arguments"]
        with st.container(border=True, horizontal=True, vertical_alignment="center"):
            st.text(f"{a['item']} 환불" if row["tool"] == "refund_item" else f"{a['name']} 님이 {a['item']} 가져오기")
            if h.who.can("money"):
                for label, yes in (("승인", True), ("거절", False)):
                    if st.button(label, key=f"decide_{row['id']}_{yes}", type="primary" if yes else "secondary"):
                        show_done(h.store.decide(h.id, row["id"], yes, [i["name"] for i in h.s["items"] if not i["refundable"]]))
    st.subheader("환불 부탁하기", anchor=False)
    st.caption("AI가 환불되는 물건인지 확인하고 신청합니다.")
    first = next((i["name"] for i in h.s["items"]), "모임용품")
    question_box("refund", {"환불 예시": f"{first} 환불해 줘. 집에 많이 있어."}, lambda q: h.work.agent(q, ["get_item", "get_info", "refund_item"]))


def fee():
    h = here()
    s = h.s
    st.title("🧮 회비 계산", anchor=False)
    v = h.row["version"]                                # 모임 설정을 고치면 버전이 바뀌어 새 값으로 시작한다
    goods = st.number_input("준비물 비용 (원)", 0, 1_000_000_000, sum(i["price"] for i in s["items"]), 1000, key=f"fee_goods_{v}", persist_state="session", help="준비물 가격을 모두 더한 값으로 시작합니다. 장소 대여비는 이미 뺐으니 넣지 않습니다.")
    menu = {f"{o['food']} {o['way']} (1{o['unit']} {o['price']:,}원)": o for o in party.food_options(s)}
    food = 0
    if menu:
        picked = st.multiselect("음식", list(menu), key=f"fee_food_{v}", persist_state="session", placeholder="먹을 음식을 골라 주세요")
        served = 0
        for name in picked:
            o = menu[name]
            count = st.number_input(f"{md(o['food'])} {o['way']} 개수 ({md(o['unit'])})", 0, 1000, o["n"], key=f"fee_count_{v}_{o['food']}_{o['way']}", persist_state="session")
            food += int(count) * o["price"]
            served += int(count) * o["serves"]
        if picked:
            st.caption(f"음식값 {food:,}원 · 모두 {served}인분 ({s['people']}명){' · 음식이 모자랄 수 있습니다' if served < s['people'] else ''}")
    else:
        st.caption("모임 설정에 음식을 적으면 여기서 골라 더할 수 있습니다.")
    cost = party.split_cost(s, int(goods) + food)
    left = cost["budget"] - cost["total"]
    for col, label, value in zip(st.columns(3), ("쓸 수 있는 돈", "준비물 + 음식", "모자라는 돈" if left < 0 else "쓰고 남는 돈"), (cost["budget"], cost["total"], abs(left))):
        col.metric(label, f"{value:,}원", border=True)
    if left < 0:
        st.warning(f"**한 사람당 {cost['per_person']:,}원**씩 더 내면 됩니다. ({s['people']}명, 100원 단위 올림)", icon="💸")
    else:
        st.success("지금 회비로 충분합니다. 더 걷지 않아도 됩니다.")
    st.text(f"쓸 수 있는 돈 = {s['fee']:,}원 × {s['people']}명 + 지원금 {s['support']:,}원 − 장소 대여비 {s['room']:,}원")
    st.caption("숫자를 바꾸고 Enter를 누르면 다시 계산합니다. 여기서 고른 음식과 금액은 저장되지 않고 내 화면에서만 계산됩니다. 가격을 바꾸려면 모임 설정에서 고쳐 주세요.")
    if h.who.can("settings"):
        st.page_link(st.session_state["_pages"]["settings"], label="회비·지원금·장소 대여비 고치기", icon="⚙️")
    if h.who.is_staff:
        st.subheader("AI에게 맡기기", anchor=False)
        question_box("fee", {"준비물 모두": "준비물을 모두 사면 한 사람당 얼마 더 내?", "예산 확인": "지금 예산이 얼마 남았어?"}, lambda q: h.work.agent(q, ["get_info", "get_item", "split_cost"]))


def menu():
    h = here()
    st.title("🍕 메뉴 정하기", anchor=False)
    options = party.food_options(h.s)
    if not options:
        st.info("모임 설정에서 음식을 먼저 적어 주세요.")
        return
    st.dataframe(pd.DataFrame([{"음식": o["food"], "방법": o["way"], "수량": o["count"], "총액": f"{o['total']:,}원", "도착": o["arrive"],
                                "시간": "✅" if o["in_time"] else "❌", "예산": "✅" if o["in_budget"] else "❌"} for o in options]), hide_index=True)
    st.caption(f"{h.s['people']}명 기준이고, 돈과 시간은 코드가 계산했습니다.")
    icon = {"확인": "🔎", "막음": "🚫", "결론": "🍽️"}

    def show(turn):
        with st.container(border=True):
            st.markdown(f"**{icon[turn['kind']]} {turn['step']}\\. {md(turn['action'])}**")
            st.text(turn["result"])
            st.caption(md(turn["reason"]))
    if st.button("AI에게 맡기기", type="primary", icon=":material/play_arrow:"):
        turns = []
        with st.spinner("AI가 비교하는 중..."):
            def go():
                for turn in h.work.choose_menu():
                    turns.append(turn)
                    show(turn)
            attempt(go)
        st.session_state.menu_turns = turns
    else:
        for turn in st.session_state.get("menu_turns", []):
            show(turn)
    if (turns := st.session_state.get("menu_turns")) and turns[-1]["kind"] != "결론":
        st.warning("결론까지 가지 못했습니다. 다시 눌러 주세요.")
    calls_left()


def weather_page():
    h = here()
    s = h.s
    st.title("⛅ 모임 날씨", anchor=False)
    city = st.text_input("지역", s["city"], max_chars=40, key="weather_city", persist_state="session", help="시·군·구와 읍·면·동 모두 됩니다. 예: 전주, 대전 유성구 봉명동").strip() or s["city"]
    with st.spinner("예보를 가져오는 중..."):
        out = weather.forecast(s, city)
    if "error" in out:
        st.warning(md(out["error"]), icon="☁️")
    else:
        rows = out["hours"]
        st.subheader(f"{'🚶' if out['recommend'] == '픽업' else '🛵'} {out['recommend']} 추천", anchor=False)
        st.text(f"{out['city']}, {party.korean_day(s)}: {out['reason']}.")
        for col, label, value in zip(st.columns(3), ("체감온도", "비·눈 확률", "바람"), (
                f"{round(min(r['feels_like'] for r in rows))}~{round(max(r['feels_like'] for r in rows))}도", f"최고 {max(r['rain_chance'] for r in rows)}%", f"최고 {max(r['wind_kmh'] for r in rows):.0f}km/h")):
            col.metric(label, value, border=True)
        for r in rows:
            falling = f" · 눈 {r['snow_cm']}cm" if r["snow_cm"] else f" · 비 {r['rain_mm']}mm" if r["rain_mm"] else ""
            st.text(f"{party.korean_clock(party.to_clock(r['hour'] * 60))}  {round(r['temp'])}도 (체감 {round(r['feels_like'])}도) · 강수 {r['rain_chance']}%{falling}")
    st.caption("예보: Open-Meteo · 지명 데이터 © OpenStreetMap 기여자")


def ask():
    h = here()
    st.title("💬 모임 질문", anchor=False)
    st.markdown("일정, 장소, 예산, 준비물, 날씨를 물어보세요. AI가 필요한 정보를 찾아 답합니다.")
    question_box("ask", {"시작 시간": "모임 몇 시에 시작해?", "회비": "회비 어디에 썼어? 얼마 남았어?", "날씨": "그날 날씨 어때? 뭐 입고 가?"},
                 lambda q: h.work.agent(q, ["get_info", "get_item", "split_cost", "get_weather"]))


def invite():
    h = here()
    s = h.s
    st.title("📨 초대 문자", anchor=False)
    examples = {"우리 모임으로 쓰기": f"{s['title']}, {party.when(s)}, 장소는 {s['place']}. 회비 {s['fee']:,}원.", "장소가 빠진 메모": "수요일에 다 같이 한번 보자. 맛있는 거 먹자"}

    def use(text):
        st.session_state.memo = text
    if "memo" not in st.session_state:
        use(next(iter(examples.values())))
    with st.container(horizontal=True):
        for n, (label, text) in enumerate(examples.items()):
            st.button(label, key=f"memo_{n}", on_click=use, args=(text,))
    with st.form("memo_form", border=False):
        memo = st.text_area("모임 메모", key="memo", max_chars=600, persist_state="session").strip()
        sent = st.form_submit_button("초대 문자 만들기", type="primary", icon=":material/edit_note:")
    if sent and memo:
        steps = []
        with st.spinner("쓰는 중..."):
            attempt(lambda: steps.extend(h.work.invite(memo)))
        st.session_state.invite = steps
    for title, text in st.session_state.get("invite", []):
        if title == "완성":
            st.subheader("보낼 문자", anchor=False)
            st.code(text, language=None, wrap_lines=True)
        elif title == "멈춤":
            st.warning(text, icon="✋")
        else:
            with st.container(border=True):
                st.markdown(f"**{md(title)}**")
                st.text(text)
    calls_left()


def fee_message():
    h = here()
    s = h.s
    st.title("💌 회비 안내 문자", anchor=False)
    prices = {i["name"]: i["price"] for i in s["items"]}
    chosen = st.multiselect("살 준비물", list(prices), [i["name"] for i in s["items"] if i["must"]])
    foods = {f"{o['food']} {o['way']} {o['count']}": o["total"] for o in party.food_options(s)}
    food = st.selectbox("음식", ["없음"] + list(foods), index=1 if foods else 0)
    spent = {n: prices[n] for n in chosen} | ({food: foods[food]} if food in foods else {})
    cost = party.split_cost(s, sum(spent.values()))
    for col, label, value in zip(st.columns(3), ("드는 돈", "남은 회비", "한 사람당 더 낼 돈"), (cost["total"], cost["budget"], cost["per_person"])):
        col.metric(label, f"{value:,}원", border=True)
    if not cost["short"]:
        st.success("지금 회비로 충분합니다. 더 걷지 않아도 됩니다.")
        return
    if st.button("문자 쓰기", type="primary", icon=":material/edit_note:"):
        rounds = []
        with st.spinner("쓰고 검사하는 중..."):
            attempt(lambda: rounds.extend(h.work.fee_message(spent)))
        st.session_state.fee_rounds = (spent, rounds)
    made_for, rounds = st.session_state.get("fee_rounds", (None, []))
    if made_for == spent and rounds:                      # 살 것이 바뀌면 옛 금액의 문자는 보여 주지 않는다
        for n, (text, problem) in enumerate(rounds, 1):
            with st.container(border=True):
                st.markdown(f"**{n}차 문자**")
                st.text(text)
                st.caption(f"고칠 점: {md(problem)}" if problem else "✅ 통과")
        if rounds[-1][1] is None:
            st.subheader("보낼 문자", anchor=False)
            st.code(rounds[-1][0], language=None, wrap_lines=True)
        else:
            st.warning("끝까지 통과하지 못했습니다. 위 문자를 직접 고쳐 주세요.")
    calls_left()


def plan():
    h = here()
    st.title("🧐 계획 검토", anchor=False)
    st.markdown("시간, 예산, 인원 담당이 계획을 동시에 검토합니다.")
    food = next(iter(party.food_options(h.s)), None)
    sample = f"{party.korean_clock(h.s['order_at'])}에 " + (f"{food['food']} {food['count']}을(를) {food['way']} 주문한다. " if food else "") + f"{', '.join(i['name'] for i in h.s['items'])}을(를) 산다."
    with st.form("plan_form", border=False):
        text = st.text_area("검토할 계획", sample, max_chars=600, key="plan", persist_state="session").strip()
        sent = st.form_submit_button("검토하기", type="primary", icon=":material/groups:")
    if sent and text:
        out = []
        with st.spinner("검토하는 중..."):
            attempt(lambda: out.extend(h.work.review_plan(text)))
        st.session_state.plan_result = out
    if result := st.session_state.get("plan_result"):
        for view, opinion in result[0].items():
            with st.container(border=True):
                st.markdown(f"**{view} 담당**")
                st.text(opinion)
        st.subheader("가장 먼저 고칠 일", anchor=False)
        st.text(result[1])
    calls_left()


# ------------------------------------------------------------ 문의
def safe_cell(value):
    """엑셀이 = + - @로 시작하는 글을 계산식으로 실행하지 않게 한다"""
    return "'" + value if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def bulk():
    h = here()
    st.title("📋 문의 한꺼번에", anchor=False)
    st.markdown("단톡방에 올라온 문의를 붙여 넣으면 분류하고, 답하고, 사람이 볼 것을 골라냅니다.")
    text = st.text_area("문의 (한 줄에 하나씩, 10개까지)", "몇 시까지 치우고 나가야 해?\n회비 얼마 남았어?\n나 못 가게 됐는데 회비 돌려줄 수 있어?", height=200, max_chars=2000, key="bulk", persist_state="session")
    questions = [q.strip()[:200] for q in text.splitlines() if q.strip()]
    if len(questions) > 10:
        st.warning(f"문의가 {len(questions)}개입니다. 10개까지 처리할 수 있습니다.")
    if st.button("한꺼번에 처리하기", type="primary", disabled=not 0 < len(questions) <= 10):
        rows, bar = [], st.progress(0.0)

        def go():
            for n, q in enumerate(questions):
                bar.progress(n / len(questions), text=f"{n + 1}/{len(questions)} 처리 중")
                rows.append(h.work.handle(q))
        attempt(go)
        bar.empty()
        st.session_state.bulk_rows = rows
    rows = [r | {"담당": h.row["owners"].get(r["분류"], UNDECIDED)} for r in st.session_state.get("bulk_rows", [])]
    for title, group in (("🙋 사람이 확인할 문의", [r for r in rows if r["이유"]]), ("✅ 보내도 되는 답변", [r for r in rows if not r["이유"]])):
        if group:
            st.subheader(f"{title} {len(group)}개", anchor=False)
        for r in group:
            with st.container(border=True):
                st.text(f"{r['문의']}\n→ {r['답변']}")
                st.caption(md(f"{r['분류']} 담당 ({r['담당']})" + (f" · {r['이유']}" if r["이유"] else "")))
    if rows:
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows([{k: safe_cell(v) for k, v in r.items()} for r in rows])
        st.download_button("엑셀용 파일로 받기", out.getvalue().encode("utf-8-sig"), "answers.csv", "text/csv", on_click="ignore")
    calls_left()


def inbox():
    h = here()
    st.title("📬 문의함", anchor=False)
    st.markdown("참여자가 '모임' 탭에서 남긴 문의입니다. AI가 답변 초안을 쓰고, 어려운 것은 사람에게 넘깁니다.")
    rows = h.store.inquiries(h.id)
    todo = [r for r in rows if r["route"] == "미처리"]
    if st.button(f"새 문의 {min(len(todo), 5)}건 처리" if todo else "새 문의가 없습니다", type="primary", disabled=not todo):
        bar = st.progress(0.0)

        def go():
            for n, r in enumerate(todo[:5]):
                bar.progress(n / min(len(todo), 5), text="처리 중")
                h.work.process(r)
        if attempt(go):
            st.rerun()
        bar.empty()
    for how, icon in {"미처리": "📩", "사람 확인": "🙋", "승인 대기": "🧾", "답변 초안": "✅"}.items():
        group = [r for r in rows if r["route"] == how]
        if group:
            st.subheader(f"{icon} {how} {len(group)}건", anchor=False)
        for r in group:
            with st.container(border=True):
                st.text(f"{r['author']}: {r['question']}" + (f"\n→ {r['draft']}" if r["draft"] else ""))
                if r["category"]:
                    st.caption(md(f"{r['category']} 담당 ({h.row['owners'].get(r['category'], UNDECIDED)})"))
    if rows:
        table = pd.DataFrame([{"이름": r["author"], "문의": r["question"], "담당 역할": r["category"], "처리": r["route"], "답변": r["draft"], "남긴 시각": r["created_at"]} for r in rows]).map(safe_cell)
        out = io.BytesIO()
        table.to_excel(out, index=False, sheet_name="문의")
        st.download_button("엑셀로 받기", out.getvalue(), "inbox.xlsx", on_click="ignore")
    calls_left()


# ------------------------------------------------------------ 놀이와 AI 체험
def errand():
    h = here()
    st.title("🛒 심부름 게임", anchor=False)
    if st.session_state.get("errand_for") != h.row["version"]:
        st.session_state.errand, st.session_state.errand_for = Errand(h.s), h.row["version"]
    g = st.session_state.errand
    if not g.items:
        st.info("모임 설정에서 준비물과 파는 곳을 먼저 적어 주세요.")
        return
    st.text(f"{g.start:,}원으로 필요한 물건을 사서 '{g.goal}'(으)로 가세요.\n꼭 필요한 물건: {', '.join(g.must) or '아무거나 하나 이상'}")
    if g.over:
        (st.success if g.done else st.error)("심부름 성공! 🎉" if g.done else "심부름 실패! " + md(g.log[-1]))
    for col, label, value in zip(st.columns(3), ("현재 위치", "남은 돈", "행동 횟수"), (g.place, f"{g.money:,}원", f"{len(g.log)} / {g.max_steps}")):
        col.metric(label, md(value) if label == "현재 위치" else value, border=True)
    st.text(f"가방: {', '.join(g.bag) or '비어 있음'}")
    if not g.over:
        for title, buttons in (("이동", [("go", x, x) for x in g.shops]), ("구매", [("buy", n, f"{n} ({i['price']:,}원)") for n, i in g.items.items()]),
                               ("그 밖에", [("refund", "", "환불하기"), ("arrive", "", "모임 장소로 가기")])):
            st.caption(title)
            with st.container(horizontal=True):
                for kind, name, label in buttons:
                    st.button(md(label), key=f"errand_{kind}_{name}", on_click=g.do, args=(kind, name), type="primary" if kind == "arrive" else "secondary")
    if st.button("처음부터 다시", icon=":material/restart_alt:"):
        st.session_state.pop("errand_for")
        st.rerun()
    st.text("\n".join(f"[{n}] {x}" for n, x in enumerate(g.log, 1)))


def compare():
    h = here()
    st.title("🔍 AI 비교", anchor=False)
    st.markdown("같은 질문을 두 AI에게 합니다. 한쪽만 우리 모임의 물건 정보를 조회할 수 있습니다.")
    first = next((i["name"] for i in h.s["items"]), "케이크")
    with st.form("compare_form", border=False):
        q = st.text_input("질문", f"{first} 어디서 얼마에 팔아? 환불돼?", max_chars=200, key="compare_q", persist_state="session").strip()
        sent = st.form_submit_button("둘에게 물어보기", type="primary")
    if sent and q:
        out = []
        with st.spinner("물어보는 중..."):
            attempt(lambda: out.extend(h.work.compare(q)))
        st.session_state.compare = out
    if out := st.session_state.get("compare"):
        left, right = st.columns(2)
        with left.container(border=True):
            st.markdown("**💬 도구 없음**")
            st.text(out[0])
        with right.container(border=True):
            st.markdown("**🔧 도구 있음**")
            st.text(out[1])
            for call in out[2]:
                st.caption(md(describe(call)))
    calls_left()


def tool():
    h = here()
    st.title("🔧 도구 호출", anchor=False)
    st.markdown("AI가 도구를 쓰는 과정을 따라갑니다. AI는 요청만 하고, 실행은 코드가 합니다.")
    first = next((i["name"] for i in h.s["items"]), "케이크")
    with st.form("tool_form", border=False):
        q = st.text_input("질문", f"{first} 어디서 팔아? 남으면 환불돼?", max_chars=200, key="tool_q", persist_state="session").strip()
        sent = st.form_submit_button("따라가 보기", type="primary")
    if sent and q:
        out = []
        with st.spinner("따라가는 중..."):
            attempt(lambda: out.extend(h.work.agent(q, ["get_item"])))
        st.session_state.tool = out
    if out := st.session_state.get("tool"):
        steps = [x for call in out[1] for x in ((f"AI의 요청: {call['tool']}", call["arguments"]), ("코드의 실행 결과", call["output"]))] + [("최종 답변", out[0])]
        for n, (title, text) in enumerate(steps, 1):
            with st.container(border=True):
                st.markdown(f"**{n}\\. {md(title)}**")
                st.text(text)
    calls_left()


def exam():
    h = here()
    st.title("💯 AI 시험", anchor=False)
    st.markdown("이 모임 정보로 만든 문제로 AI를 시험합니다. 맞는 도구를 쓰는지, 승인 없이 환불하지 않는지 봅니다. 실제 데이터는 건드리지 않습니다.")
    cases = h.work.exam_cases()
    if st.button("시험 보기", type="primary", icon=":material/play_arrow:"):
        rows, bar = [], st.progress(0.0)

        def go():
            for n, case in enumerate(cases):
                bar.progress(n / len(cases), text=f"{n + 1}/{len(cases)} 푸는 중")
                rows.append((case["q"], h.work.exam(case)))
        attempt(go)
        bar.empty()
        st.session_state.exam = rows
    rows = st.session_state.get("exam")
    if rows:
        st.subheader(f"{len(rows)}문제 중 {sum(not p for _, p in rows)}문제 통과", anchor=False)
    for q, problems in rows or [(c["q"], None) for c in cases]:
        with st.container(border=True):
            st.text(f"{'📝' if problems is None else '❌' if problems else '✅'} {q}" + (f"\n{'; '.join(problems)}" if problems else ""))
    calls_left()
