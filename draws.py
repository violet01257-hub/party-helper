"""모드별 뽑기: 축하 복불복, 번개 뽑기, 포도알 칭찬판. 이 모임의 멤버와 상품·벌칙·미션으로 뽑는다
AI를 쓰지 않고, 결과는 이 화면에만 남는다"""
import html
import math
import random

import streamlit as st

import scenes
from roles import confetti_html, name_key, sound_html
from ui import here

MIX, RISE, HOLD, LEAVE = 1.5, .7, 1.5, .3        # 섞기, 공이 나오기, 번호 보여 주기, 사라지기 (초)
REVEAL = MIX + RISE + .2                          # 번호가 보이는 때 = 소리가 울리는 때
END = MIX + RISE + HOLD + LEAVE                   # 아래 칸에 놓이는 때
COLORS = ["#F28482", "#6EC6C0", "#F6BD60", "#8ECAE6", "#B79AD6", "#F4A261", "#84C69B", "#C9ADA7"]
GRAPE = "#8A5BD6"
GAMES = {
    "celebrate": {"title": "🎁 축하/행사 복불복 추첨!", "sub": "생일파티, 기념일, 모임 이벤트의 당첨자를 뽑아요.", "ready": "행운의 주인공을 뽑아보세요!", "what": "상품", "one": "축하공 뽑기", "all": "한방에 결과보기", "again": "다시 하기",
                  "labels": "1등, 2등, 3등, 특별상, 참가상", "card": ("congrats", "축하 카드 만들기"), "head": "오늘의 당첨자"},
    "party": {"title": "☕ 친목/번개 오늘의 뽑기!", "sub": "오늘 밥이나 커피를 살 사람은? 가벼운 번개 모임 복불복!", "ready": "오늘 번개의 소소한 복불복 뽑기!", "what": "벌칙과 상", "one": "번개 뽑기", "all": "한꺼번에 뽑기", "again": "새로고침",
              "labels": "커피 쏘기, 밥 쏘기, 2차 당첨, 꿀잼, 꽝", "card": ("photo", "인증 폴라로이드 만들기"), "head": "오늘의 번개 결과"},
    "study": {"title": "🍇 갓생 포도알 칭찬판 & 추첨!", "sub": "오늘의 스터디 미션과 발표 순서를 뽑아요.", "ready": "버튼을 눌러 미션과 발표자를 뽑아보세요.", "what": "미션", "one": "포도알 뽑기", "all": "자동 순서 배정", "again": "새 추첨",
              "labels": "오늘 배운 것 한 줄 정리, 퀴즈 하나 내기, 칭찬 한마디, 질문 하나 하기, 응원 간식 나누기", "card": ("praise", "칭찬판 카드 만들기"), "head": "오늘의 갓생 순서"},
}

STYLE = """
<style>
.play { position: relative; width: 760px; height: 380px; left: 50%; margin-left: -380px; }
.play > img { position: absolute; left: 0; top: 0; }
.orb { position: absolute; width: var(--w); height: var(--w); box-sizing: border-box; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 800; color: #2B2A33; background: var(--c); border: 2px solid #2B2A33; }
.orb::after { content: ""; position: absolute; left: 20%; top: 14%; width: 26%; height: 18%; border-radius: 50%; background: #fff; opacity: .75; }
.orb.badge { border: 0; background: var(--art) center / 100% 100% no-repeat; } .orb.badge::after { content: none; }
.orb.grape { color: #fff; } .orb.wait { background: color-mix(in srgb, var(--board-bg) 82%, #8A5BD6); border: 2px dashed #8A5BD6; } .orb.wait::after { content: none; }
.orb.fill { animation: fill .3s linear var(--at) both; } @keyframes fill { from { background: color-mix(in srgb, var(--board-bg) 82%, #8A5BD6); color: transparent; } }
@keyframes toss { 25% { transform: translate(var(--x1), var(--y1)) rotate(120deg); } 50% { transform: translate(var(--x2), var(--y2)) rotate(250deg); } 75% { transform: translate(var(--x3), var(--y3)) rotate(320deg); } to { transform: rotate(360deg); } }
.out { z-index: 4; } @keyframes out { 0% { opacity: 1; transform: translate(var(--x0), var(--y0)) scale(.32); } 55% { transform: translate(0, 0) scale(1.12); } 100% { opacity: 1; transform: none; } }
.stay { animation: out __RISE__s ease-out __MIX__s both, bye __LEAVE__s ease-in __BYE__s forwards; } @keyframes bye { to { opacity: 0; transform: translateY(40px) scale(.5); } }
.said { position: absolute; left: 0; right: 0; text-align: center; z-index: 5; animation: said .25s ease-out __SAID__s both, bye __LEAVE__s ease-in __BYE__s forwards; } @keyframes said { from { opacity: 0; transform: scale(.7); } }
.said b { display: inline-block; max-width: 420px; padding: 5px 16px; background: #fff; color: #2B2A33; border: 2.5px solid #2B2A33; border-radius: 999px; font-size: 19px; overflow-wrap: anywhere; }
.play > .wheel { position: absolute; left: 444px; top: 72px; width: 156px; height: 156px; } .wheel.go { animation: turn __MIX__s cubic-bezier(.2, .6, .2, 1) both; } @keyframes turn { from { transform: rotate(-1440deg); } }
.arrow { position: absolute; left: 511px; top: 64px; border: 11px solid transparent; border-top: 22px solid #E63946; filter: drop-shadow(0 2px 0 #2B2A33); }
.shake { animation: shiver .16s linear __SHAKES__; } @keyframes shiver { 25% { transform: translateX(-3px); } 75% { transform: translateX(3px); } }
.rack { display: grid; grid-template-columns: repeat(auto-fit, minmax(50px, 52px)); justify-content: center; gap: 12px; padding: 16px; background: var(--tray-bg); border: 2px solid var(--ink); border-radius: 18px; }
.cell { position: relative; width: 50px; height: 50px; box-sizing: border-box; border-radius: 50%; border: 2px dashed color-mix(in srgb, var(--tray-ink) 40%, transparent); display: flex; align-items: center; justify-content: center; font-weight: 800; color: color-mix(in srgb, var(--tray-ink) 65%, transparent); }
.cell:has(.orb) { border-color: transparent; color: transparent; } .cell .orb { --w: 50px; font-size: 1.1rem; box-shadow: 0 3px 0 #2B2A33; } .cell .orb.badge { box-shadow: none; }
.cell > span { position: absolute; inset: 0; }
.cell .leaf { position: absolute; left: 13px; top: -10px; width: 24px; height: 14px; border-radius: 100% 0; background: #52B788; border: 2px solid #2B2A33; box-sizing: border-box; }
.pop { animation: popIn .25s cubic-bezier(.34, 1.56, .64, 1) var(--at) both; } @keyframes popIn { from { transform: scale(.5); opacity: 0; } }
.won { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 8px; margin-top: 6px; } .won > div { display: flex; align-items: center; gap: 9px; background: #fff; border: 2px solid var(--ink); border-radius: 14px; padding: 9px 12px; color: var(--ink); font-weight: 700; min-width: 0; overflow-wrap: anywhere; }
.won i { flex: none; width: 13px; height: 13px; border-radius: 50%; border: 1.5px solid var(--ink); background: var(--c); } .won span { margin-left: auto; text-align: right; font-weight: 800; }
.tags { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px 16px; font-weight: 700; font-size: .92rem; color: var(--ink); } .tags i { display: inline-block; width: 12px; height: 12px; border-radius: 50%; border: 1.5px solid var(--ink); margin-right: 5px; vertical-align: -1px; background: var(--c); }
[data-testid="stElementContainer"]:has(iframe) { position: absolute; width: 1px; height: 1px; overflow: hidden; opacity: 0; pointer-events: none; }
.confetti { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 999; } .confetti i { position: absolute; top: -24px; width: 10px; height: 16px; opacity: 0; animation: fall linear forwards; }
@keyframes fall { 0% { opacity: 1; } 100% { opacity: 1; transform: translate(var(--sway), 110vh) rotate(var(--spin)); } }
@media (max-width: 640px) { .play { zoom: .66; } }
@media (prefers-reduced-motion: reduce) { .orb, .pop, .shake, .wheel, .orb.fill { animation: none !important; } .out, .said, .confetti { display: none; } }
</style>
""".replace("__RISE__", str(RISE)).replace("__MIX__", str(MIX)).replace("__LEAVE__", str(LEAVE)).replace("__BYE__", f"{MIX + RISE + HOLD:.2f}").replace("__SAID__", f"{REVEAL:.2f}").replace("__SHAKES__", str(round(MIX / .16)))


def split(text, longest):
    return [w.strip()[:longest] for w in text.split(",") if w.strip()]


def deal(kind, count, labels):
    """뽑히는 순서대로 (사람 번호, 받을 것). 마지막 상품은 남은 사람 모두가 받는다. 스터디는 미션을 고루 나눈다"""
    order = random.sample(range(count), count)
    if kind == "study":
        shuffled = random.sample(labels, len(labels))
        given = [shuffled[i % len(shuffled)] for i in range(count)]
    else:
        given = (labels[:-1] + labels[-1:] * count)[:count] if count >= len(labels) else labels[:count]
        if kind == "party":
            random.shuffle(given)                             # 누가 몇 번째로 걸릴지도 모르게
    return list(zip(order, given))


def orb(kind, number, color, style="", cls=""):
    look = f"--art:url({scenes.src(scenes.badge(color))})" if kind == "party" else f"--c:{color}"
    return f'<span class="orb {({"party": "badge", "study": "grape"}.get(kind, ""))} {cls}" style="{look};{style}">{number}</span>'


def bunch(count):
    """포도송이에서 포도알이 놓이는 자리와 크기. 위가 넓고 아래로 갈수록 좁다"""
    rows = 1
    while rows * (rows + 1) // 2 < count:
        rows += 1
    size = min(58, 236 // rows)
    spots, short = [], rows * (rows + 1) // 2 - count           # 모자라는 만큼 맨 윗줄에서 뺀다
    for k in range(rows):
        n = rows - k - (short if k == 0 else 0)
        spots += [(430 + (i - (n - 1) / 2) * size * .94 - size / 2, 84 + k * size * .82) for i in range(n)]
    return spots, size


def stage(kind, people, shown, fresh, skin, colors, palette, ready):
    """무대. fresh가 1이면 하나가 튀어나오고, 여럿이면 섞은 뒤 한꺼번에 공개한다"""
    game, now = GAMES[kind], shown[-1] if fresh == 1 else None
    taken = {who for who, _ in shown[:len(shown) - fresh]}
    parts = [f'<img alt="" width="760" height="380" src="{scenes.src(scenes.scene(kind, False, skin))}">']
    if kind == "study":
        spots, size = bunch(len(people))
        top = scenes.src(scenes.art.svg(140, 60, '<path d="M70 58 q-3 -30 14 -48" stroke="#7A5230" stroke-width="9" fill="none" stroke-linecap="round"/>' + scenes.art.leaf(72, 40, 62, -14, "#52B788") + scenes.art.leaf(68, 40, 58, 196, "#6CC79B")))
        parts.append(f'<img alt="" width="140" height="60" style="left:360px;top:30px" src="{top}">')
        for i, (x, y) in enumerate(spots):                      # 뽑힌 순서대로 포도알이 채워진다
            style = f"--w:{size}px;left:{x:.0f}px;top:{y:.0f}px;font-size:{size * .36:.0f}px"
            if i >= len(shown):
                parts.append(orb(kind, "", GRAPE, style, "wait"))
            elif i >= len(shown) - fresh:
                parts.append(orb(kind, shown[i][0] + 1, GRAPE, style + f";--at:{END if fresh == 1 else MIX + (i - len(shown) + fresh) * .08:.2f}s", "fill"))
            else:
                parts.append(orb(kind, shown[i][0] + 1, GRAPE, style))
    elif kind == "celebrate":
        left = [i for i in range(len(people)) if i not in taken][:28]
        for k, i in enumerate(left):
            x, y = 331 + k % 5 * 19 + k // 5 % 2 * 5, 227 - k // 5 * 17
            style = f"--w:21px;left:{x}px;top:{y}px;border-width:1.5px"
            if fresh:
                style += "".join(f";--x{n}:{random.randint(329, 410) - x}px;--y{n}:{random.randint(146, 226) - y}px" for n in (1, 2, 3)) + f";animation:toss {MIX / 2:.2f}s linear 2"
            if not (fresh and i in {w for w, _ in shown[len(shown) - fresh:]} and fresh > 1):
                parts.append(orb(kind, "", palette[i % len(palette)], style))
    else:
        parts.append(f'<img class="wheel{" go" if fresh else ""}" alt="" src="{scenes.src(scenes.wheel([colors[x] for x in colors]))}"><i class="arrow"></i>')
    if now:
        who, label = now
        color = GRAPE if kind == "study" else colors[label]
        x0, y0 = {"celebrate": (0, 240), "party": (0, 130), "study": (-70, 170)}[kind]
        parts.append(orb(kind, who + 1, color, f"--w:84px;left:338px;top:22px;font-size:32px;--x0:{x0}px;--y0:{y0}px", "out stay"))
        parts.append(f'<div class="said" style="top:112px"><b>{html.escape(people[who])} · {html.escape(label)}</b></div>')
    hint = (f"{len(shown)}번째 뽑는 중…" if now else "모두 뽑는 중…") if fresh else "모두 뽑았어요! 수고했어요 🎉" if len(shown) == len(people) else ready if not shown else f"다음은 {len(shown) + 1}번째!"
    head = {"celebrate": "행운의 뽑기 기계", "party": "포춘쿠키 룰렛", "study": "오늘의 갓생 추첨!"}[kind]
    return f'<div class="board"><h2 class="highlight">{head}</h2><p>{hint}</p><div class="play">{"".join(parts)}</div></div>'


def page(kind, picker):
    h, ss, game = here(), st.session_state, GAMES[kind]
    st.html(STYLE)
    st.title(game["title"], anchor=False)
    picker()
    a, b = st.columns([3, 1], vertical_alignment="center")
    a.caption(game["sub"])
    sound = b.toggle("🔊 효과음", value=True, key="lotto_sound", persist_state="session")
    with st.expander(f"멤버와 {game['what']} 바꾸기", icon="✏️"):
        names = st.text_input("뽑을 사람 (쉼표로 나누기)", ", ".join(h.s["members"]), max_chars=2000, key=f"draw_names_{kind}_{h.row['version']}", persist_state="session")
        labels = st.text_input(f"{game['what']} (쉼표로 나누기)", game["labels"], max_chars=300, key=f"draw_labels_{kind}", persist_state="session")
        st.caption("미션은 고루 나눠 줍니다." if kind == "study" else "앞에서부터 한 명씩 주고, 맨 마지막 것은 남은 사람 모두가 받습니다.")
    people = sorted(dict.fromkeys(split(names, 20)), key=name_key)[:36]
    labels = list(dict.fromkeys(split(labels, 24)))[:8]
    if len(people) < 2 or not labels:
        st.warning(f"사람은 두 명 이상, {game['what']}은 하나 이상 적어 주세요.")
        return
    setup, key = (tuple(people), tuple(labels)), f"draw_{kind}"

    def new():
        ss[key] = {"setup": setup, "deal": deal(kind, len(people), labels), "count": 0, "fresh": 0}

    def draw(n):
        g = ss[key]
        g["fresh"] = min(n, len(g["deal"]) - g["count"])
        g["count"] += g["fresh"]

    if ss.get(key, {}).get("setup") != setup:
        new()
    g = ss[key]
    fresh, g["fresh"] = g["fresh"], 0                          # 막 뽑은 것만 움직이고, 다시 그릴 때는 멈춘 그림
    shown, done = g["deal"][:g["count"]], g["count"] == len(people)
    colors = {label: COLORS[i] for i, label in enumerate(labels)}
    st.html(stage(kind, people, shown, fresh, ss.get("study_skin", "grape"), colors, COLORS, game["ready"]))
    if kind != "study":
        st.html('<div class="tags">' + "".join(f'<span><i style="--c:{c}"></i>{html.escape(label)}</span>' for label, c in colors.items()) + "</div>")
    with st.container(horizontal=True, horizontal_alignment="center"):
        st.button(game["again"], key="new_game", icon=":material/restart_alt:", on_click=new, disabled=not shown)
        st.button(game["one"], key="draw_one", type="primary", icon=":material/casino:", on_click=draw, args=(1,), disabled=done)
        st.button(game["all"], key="draw_all", icon=":material/bolt:", on_click=draw, args=(len(people),), disabled=done)

    first = len(shown) - fresh
    at = lambda i: "" if i < first else f"--at:{END if fresh == 1 else MIX + (i - first) * .08:.2f}s"
    cells, rows = [], []
    for i in range(len(people)):
        if i >= len(shown):
            cells.append('<span class="cell">?</span>')
            continue
        who, label = shown[i]
        color, late = GRAPE if kind == "study" else colors[label], at(i)
        leaf = '<i class="leaf"></i>' if kind == "study" else ""
        cells.append(f'<span class="cell"><span class="{"pop" if late else ""}" style="{late}">{orb(kind, who + 1, color, "inset:-2px")}{leaf}</span></span>')
        rows.append(f'<div class="{"pop" if late else ""}" style="--c:{color};{late}"><i></i>{f"{i + 1}. " if kind == "study" else ""}{html.escape(people[who])}<span>{html.escape(label)}</span></div>')
    st.html(f'<div class="rack">{"".join(cells)}</div>' + (f'<div class="won">{"".join(rows)}</div>' if rows else ""))
    if done:
        if fresh:
            st.html(confetti_html(END if fresh == 1 else MIX + .3))
        topic, label = game["card"]
        lines = [f"{i + 1}. {people[w]} · {x}" if kind == "study" else f"{x} · {people[w]}" for i, (w, x) in enumerate(shown)]
        if kind == "celebrate" and len(lines) > 8:
            lines = [x for x, (_, y) in zip(lines, shown) if y != labels[-1]] or lines       # 카드에는 앞의 상품부터
        words = "\n".join(lines[:8]) + ("\n…" if len(lines) > 8 else "")
        with st.container(horizontal=True, horizontal_alignment="center"):
            if st.button(label, key="to_card", icon=":material/style:"):
                ss["card_preset"] = {"n": random.random(), "topic": topic, "head": game["head"], "words": words}
                st.switch_page(ss["_pages"]["cards"])
    if fresh and sound:
        st.iframe(sound_html(len(shown), done, True, MIX, REVEAL if fresh == 1 else MIX), height=1)
