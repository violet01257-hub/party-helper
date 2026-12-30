"""가상 로또 추첨기: 45개 공에서 6개와 보너스 1개를 뽑는다. AI를 쓰지 않고, 결과도 저장하지 않는다
lottery_app.py에서 옮겨 왔다"""
import base64
import json
import math
import random
import uuid
from urllib.parse import quote

import streamlit as st

import draws
import ui

TOTAL, PICKS = 45, 6                     # 공 45개 중 6개를 뽑고, 보너스 1개를 더 뽑는다
BANDS = [(10, "1~10", "#F4A261"), (20, "11~20", "#5B8DB8"), (30, "21~30", "#E76F51"),
         (40, "31~40", "#6B705C"), (45, "41~45", "#52B788")]              # (끝 번호, 이름, 공 색)

# 공 하나를 뽑는 단계별 시간 (초). 느리게 하거나 빠르게 하려면 여기만 고친다
MIX = 1.6      # 통을 섞는다
RISE = 0.6     # 뽑힌 공이 통 위로 나온다
KINDS = {"santa": "🎅 산타 로또", "real": "🎱 실제 로또", "celebrate": "🎁 축하 복불복", "party": "☕ 번개 뽑기", "study": "🍇 포도알"}
if ui.yearend():                                         # 연말 파티판에는 두 로또만 둔다
    KINDS = {kind: KINDS[kind] for kind in ("santa", "real")}
if st.session_state.get("lotto_mode") not in KINDS:      # 화면 모드에 맞는 추첨기로 시작한다
    st.session_state["lotto_mode"] = {"xmas": "santa"}.get(st.session_state["theme"], st.session_state["theme"])
PARTY = st.session_state["lotto_mode"] == "santa"


def picker():
    st.pills("추첨기", list(KINDS), key="lotto_mode", required=True, format_func=KINDS.get, label_visibility="collapsed", persist_state="session")


if st.session_state["lotto_mode"] in draws.GAMES:        # 로또가 아닌 뽑기는 draws.py가 그린다
    with st.container(key="card"):
        ui.skin_toggle()
        draws.page(st.session_state["lotto_mode"], picker)
    st.stop()

SHOW = 2.0 if PARTY else 0     # 번호 없이 공 색만 보여 준다 (산타가 공을 내려놓는 시간까지). 실제 추첨기의 공은 번호가 늘 보인다
FLIP = 0.6 if PARTY else 0     # 공을 뒤집는다
HOLD = 1.1 if PARTY else 1.6   # 번호를 보여 준다
if not PARTY:
    RISE = 1.1                 # 뚜껑을 지나 관을 타고 올라온다
LEAD = 1.4     # 실제 추첨기: 첫 추첨 전에 진열대가 내려가 공을 쏟는 시간
LEAVE = 0.4    # 공이 떠나고 아래 칸에 놓인다
CYCLE = MIX + RISE + SHOW + FLIP + HOLD + LEAVE

BALL = 32 if PARTY else 28                                # 통 안의 공 지름 (px)
DOME_W, DOME_H = 460, 380                # 통 크기 (px)

STYLE = """
<style>
[data-testid="stElementContainer"]:has(iframe) { position: absolute; width: 1px; height: 1px; overflow: hidden; opacity: 0; pointer-events: none; }  /* 효과음 칸은 숨긴다 */
.st-key-tree [data-testid="stElementContainer"]:has(iframe) { position: static; width: 100%; height: auto; overflow: visible; opacity: 1; pointer-events: auto; }    /* 트리는 보여 준다 */
.st-key-card [data-testid="stCaptionContainer"] { padding-left: 19px; }      /* 설명과 효과음은 추첨 화면의 둥근 모서리가 끝나는 곳에 맞춘다 */
.st-key-lotto_sound { width: 100% !important; padding-inline: 19px; box-sizing: border-box; }
@media (min-width: 641px) { .st-key-lotto_sound .stCheckbox { width: fit-content; margin-left: auto; } }
.st-key-card > [data-testid="stElementContainer"] [data-testid="stCaptionContainer"] { padding-left: 9px; }
.st-key-lotto_song { padding-left: 19px; max-width: 420px; }
[data-testid="stElementContainer"]:has(.lotto-song) { display: none; }
.st-key-lotto_sound { position: relative; }
[data-sound="wait"] .st-key-lotto_sound:has(input:checked)::after { content: "화면을 한 번 누르면 소리가 나요"; position: absolute; top: 100%; right: 19px; white-space: nowrap; font-size: .85rem; color: #A61C28; animation: reveal .2s .8s both; }
.st-key-tree_again { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }

/* 추첨 통 */
.stage { background: linear-gradient(#DCEBFA, #B9D3EE); border-radius: 16px; padding: 1rem 1rem 1.3rem; text-align: center; color: #1E293B; }
.hint { font-size: 1.25rem; font-weight: 700; }
.dome { position: relative; width: __W__px; height: __H__px; margin: 5.2rem auto 0; box-sizing: content-box;
        border-radius: 230px 230px 60px 60px / 210px 210px 46px 46px;
        background: linear-gradient(90deg, rgba(255,255,255,.2), rgba(255,255,255,.65) 14%, rgba(255,255,255,.15) 34%,
                    rgba(255,255,255,.08) 70%, rgba(255,255,255,.55) 88%, rgba(255,255,255,.2));
        border: 2px solid rgba(255,255,255,.95); box-shadow: inset 0 -18px 30px rgba(70,110,160,.3), 0 12px 0 -4px #4A6FA5; }
.dome .hole { position: absolute; left: 50%; top: 8px; width: 110px; height: 20px; margin-left: -55px; border-radius: 50%;
              background: rgba(90,130,180,.45); border: 2px solid rgba(255,255,255,.95); box-sizing: border-box; }
.lotto { border-radius: 50%; display: flex; align-items: center; justify-content: center; color: #fff; font-weight: 700;
         text-shadow: 0 1px 2px rgba(0,0,0,.35); box-sizing: border-box;
         background: radial-gradient(circle at 32% 26%, rgba(255,255,255,.85) 0 7%, rgba(255,255,255,0) 32%),
                     radial-gradient(circle at 50% 55%, var(--c) 45%, color-mix(in srgb, var(--c) 72%, #000) 100%);
         box-shadow: 0 2px 4px rgba(0,0,0,.25); }
.mini { position: absolute; width: __B__px; height: __B__px; font-size: 15px; }
.mini.out { z-index: 2; }
.mini .num { opacity: 0; color: #fff; }
@keyframes roam {    /* 통 안의 네 자리를 거쳐 날아다니다 제자리로 돌아온다 (자리는 공마다 다르다) */
    20% { transform: translate(var(--x1), var(--y1)) rotate(140deg); }
    40% { transform: translate(var(--x2), var(--y2)) rotate(290deg); }
    60% { transform: translate(var(--x3), var(--y3)) rotate(430deg); }
    80% { transform: translate(var(--x4), var(--y4)) rotate(580deg); }
    100% { transform: translate(0, 0) rotate(720deg); }
}
/* 뽑힌 공: 위로 나와 커지고(rise), 옆으로 돌아 얇아졌다가(flip1) 번호가 있는 면으로 돌아온 뒤(flip2), 떠난다(leave) */
@keyframes rise { to { transform: translate(var(--tx), var(--ty)) perspective(300px) rotateY(0deg) scale(3); } }
@keyframes flip1 { from { transform: translate(var(--tx), var(--ty)) perspective(300px) rotateY(0deg) scale(3); }
                   to { transform: translate(var(--tx), var(--ty)) perspective(300px) rotateY(90deg) scale(3); } }
@keyframes flip2 { from { transform: translate(var(--tx), var(--ty)) perspective(300px) rotateY(-90deg) scale(3); }
                   to { transform: translate(var(--tx), var(--ty)) perspective(300px) rotateY(0deg) scale(3); } }
@keyframes leave { from { opacity: 1; transform: translate(var(--tx), var(--ty)) scale(3); }
                   to { opacity: 0; transform: translate(var(--tx), calc(var(--ty) - 30px)) scale(3.2); } }
@keyframes appear { to { opacity: 1; } }
@keyframes reveal { from { opacity: 0; visibility: hidden; } to { opacity: 1; visibility: visible; } }
.legend { display: flex; flex-wrap: wrap; justify-content: center; gap: .3rem 1rem; margin-top: 1.5rem; font-size: .95rem; }
.legend i { display: inline-block; width: .85em; height: .85em; border-radius: 50%; margin-right: .3em; vertical-align: -.08em; background: var(--c); }

/* 뽑힌 공이 놓이는 칸 */
.row { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: .55rem; }
.slot { width: 56px; height: 56px; border-radius: 50%; border: 2px dashed #B6C2D4; box-sizing: border-box; position: relative; }
.slot .lotto { position: absolute; inset: -2px; font-size: 1.45rem; }
.plus { font-size: 1.8rem; color: #64748B; line-height: 1; }
.pending { opacity: 0; animation: drop .6s cubic-bezier(.2,.8,.3,1.2) forwards; }
@keyframes drop { 0% { opacity: 0; transform: translateY(-90px) rotate(-360deg) scale(.6); }
                  60% { opacity: 1; transform: translateY(8px) rotate(10deg) scale(1.08); }
                  100% { opacity: 1; transform: none; } }
.final { border-top: 1px solid #E2E8F0; margin-top: 1.2rem; padding-top: 1.1rem; text-align: center; color: #1E293B; }
.final h3 { margin: 0 0 .8rem; padding: 0; font-size: 1.3rem; color: #1E293B; }
.final .lotto { width: 56px; height: 56px; font-size: 1.45rem; }
.final.late { opacity: 0; animation: appear .5s linear forwards; }

@media (max-width: 640px) { .dome { zoom: .52; } .slot, .final .lotto { zoom: .8; } }   /* 좁은 화면에서는 통째로 줄인다 */
.confetti { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 999; }
.confetti i { position: absolute; top: -24px; width: 10px; height: 16px; opacity: 0; animation-name: fall; animation-timing-function: linear; animation-fill-mode: forwards; }
@keyframes fall { 0% { opacity: 1; transform: none; } 100% { opacity: 1; transform: translate(var(--sway), 110vh) rotate(var(--spin)); } }
@media (prefers-reduced-motion: reduce) {
    .mini { animation: none !important; }
    .mini.out, .confetti { display: none; }
    .pending, .final.late { animation: none !important; opacity: 1 !important; }
}
</style>
""".replace("__W__", str(DOME_W)).replace("__H__", str(DOME_H)).replace("__B__", str(BALL))


def svg_url(width, height, body):
    """그림을 CSS 배경으로 쓸 수 있는 주소로 바꾼다 (st.html은 SVG를 지우므로 배경으로 넣는다)"""
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">{body}</svg>'
    return f'url("data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}")'


def fur(start, end):
    """자루 입구(타원)를 따라 두른 하얀 털. 각도 start~end도"""
    return "".join(f'<circle cx="{230 + 120 * math.cos(math.radians(a)):.0f}" cy="{112 + 28 * math.sin(math.radians(a)):.0f}" '
                   f'r="13" fill="#FFFDF7"/>' for a in range(start, end + 1, 9))


# 자루에 수놓은 루돌프
RUDOLPH = """<defs><radialGradient id="n" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#FF9A8F"/><stop offset=".4" stop-color="#F0283A"/><stop offset="1" stop-color="#A80F1E"/></radialGradient>
<radialGradient id="g"><stop offset=".3" stop-color="#FF5A5A" stop-opacity=".6"/><stop offset="1" stop-color="#FF5A5A" stop-opacity="0"/></radialGradient></defs>
<g fill="none" stroke="#E8C48E" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"><path d="M210 226 C204 206 194 196 178 188 M197 203 C197 192 199 186 204 179 M187 194 C178 197 171 197 164 194"/>
<path d="M250 226 C256 206 266 196 282 188 M263 203 C263 192 261 186 256 179 M273 194 C282 197 289 197 296 194"/></g>
<g fill="#8A5630"><path d="M194 238 C176 224 160 226 154 236 C162 252 180 256 196 252Z"/><path d="M266 238 C284 224 300 226 306 236 C298 252 280 256 264 252Z"/></g>
<g fill="#D9A878"><path d="M190 241 C178 232 168 232 163 237 C170 246 180 248 190 247Z"/><path d="M270 241 C282 232 292 232 297 237 C290 246 280 248 270 247Z"/></g>
<path d="M230 218 C262 218 274 240 270 264 C267 296 252 322 230 322 C208 322 193 296 190 264 C186 240 198 218 230 218Z" fill="#A66A3C"/>
<ellipse cx="230" cy="296" rx="31" ry="25" fill="#E3BC8F"/><path d="M216 309 Q230 320 244 309" fill="none" stroke="#6B3F20" stroke-width="3.5" stroke-linecap="round"/>
<g fill="#2B1B12"><ellipse cx="212" cy="255" rx="6.5" ry="8.5"/><ellipse cx="248" cy="255" rx="6.5" ry="8.5"/></g><g fill="#fff"><circle cx="214" cy="252" r="2.4"/><circle cx="250" cy="252" r="2.4"/></g>
<circle cx="230" cy="284" r="27" fill="url(#g)"/><circle cx="230" cy="284" r="14" fill="url(#n)"/><ellipse cx="225" cy="278" rx="4.5" ry="3" fill="#fff" opacity=".85"/>
"""
# 트리 오너먼트: 공 위의 금색 고리와 끈
CAP = svg_url(44, 50, """<defs><linearGradient id="c" x1="0" x2="1"><stop offset="0" stop-color="#C98A1E"/><stop offset=".35" stop-color="#FFE08A"/><stop offset=".65" stop-color="#EDB53C"/><stop offset="1" stop-color="#B87716"/></linearGradient></defs>
<path d="M22 13 C20 8 20 5 19 1 M22 13 C24 8 27 5 30 2" fill="none" stroke="#A9793A" stroke-width="1.8" stroke-linecap="round"/>
<circle cx="22" cy="18" r="6" fill="none" stroke="#8A5A14" stroke-width="5"/><circle cx="22" cy="18" r="6" fill="none" stroke="#F0BE4A" stroke-width="2.4"/>
<path d="M9 28 Q22 22 35 28 L38 45 Q34 49 30 46 Q26 50 22 47 Q18 50 14 46 Q10 49 6 45Z" fill="url(#c)" stroke="#8A5A14" stroke-width="2" stroke-linejoin="round"/>""")


def flake(x, y, r):
    """눈송이 무늬"""
    arm = f'<path d="M0 0 V{-r} M0 {-r * .6:.1f} L{-r * .3:.1f} {-r * .9:.1f} M0 {-r * .6:.1f} L{r * .3:.1f} {-r * .9:.1f}"/>'
    return f'<g transform="translate({x} {y})" stroke-width="{max(1.3, r * .16):.1f}">' + "".join(f'<g transform="rotate({a})">{arm}</g>' for a in range(0, 360, 60)) + "</g>"


def spark(x, y, r):
    """네 갈래로 반짝이는 무늬"""
    return f'<path class="f" transform="translate({x} {y}) scale({r / 10})" d="M0 -10 Q1.5 -1.5 10 0 Q1.5 1.5 0 10 Q-1.5 1.5 -10 0 Q-1.5 -1.5 0 -10Z"/>'


def star(x, y, r):
    points = " ".join(f"{x + (r if k % 2 == 0 else r * .45) * math.sin(k * math.pi / 5):.1f},{y - (r if k % 2 == 0 else r * .45) * math.cos(k * math.pi / 5):.1f}" for k in range(10))
    return f'<polygon class="f" points="{points}"/>'


def tree(x, y, r):
    return f'<path class="f" transform="translate({x} {y}) scale({r / 10})" d="M0 -11 L5 -4 H2.5 L7 2 H3.5 L8.5 8 H1.6 V11 H-1.6 V8 H-8.5 L-3.5 2 H-7 L-2.5 -4 H-5Z"/>'


SNOWY = flake(9, 50, 10) + flake(91, 50, 10) + spark(24, 31, 6) + flake(77, 30, 6) + flake(23, 71, 6) + spark(77, 71, 6) + flake(50, 51, 19)


def deer(x, y, r, flip=1):
    """서 있는 사슴의 옆모습. flip이 -1이면 왼쪽을 본다"""
    return (f'<g transform="translate({x} {y}) scale({flip * r / 10} {r / 10})"><path class="f" d="M-7 .2 C-5.6 -1.3 -.4 -.5 2.2 -1.5 C3.6 -2.5 4 -4.4 4.5 -5.9 L3 -7 L5 -7.1 C5.8 -7.6 6.6 -7.3 7.2 -6.6 L9 -5.3 C9.2 -4.7 8.7 -4.3 7.9 -4.4 L6.9 -4.3 C6.7 -2.2 6.1 .2 5 1.8 '
            'L5.4 4.6 L5 10 H4 L3.9 5 L3.3 3.4 L2.9 5.2 L2.2 10 H1.2 L1.5 5 L1.3 3 C-.6 3.4 -2.4 3.2 -3.5 2.9 L-3.9 5 L-3.1 10 H-4.1 L-5.2 5.4 L-5.4 3.8 L-6.3 5.6 L-6 10 H-7 L-7.6 5.4 L-6.9 2.7 C-7.4 1.9 -7.5 1 -7.3 .7 L-8.4 1.6 C-8.6 .6 -8 -.2 -7 .2Z"/>'
            '<path d="M5.2 -7 C4.6 -9 2.6 -9.4 2.2 -12.2 M4.4 -8.8 C3 -8.8 1.4 -9.2 .6 -10.4 M5.9 -7.1 C5.9 -9 7.6 -9.8 7.4 -12.4 M6.3 -8.9 C7.6 -9 8.8 -9.6 9.4 -10.8" stroke-width="1" stroke-linecap="round"/></g>')


def sock(x, y, r, tilt=0):
    """크리스마스 양말"""
    return (f'<g transform="translate({x} {y}) rotate({tilt}) scale({r / 10})" stroke="none"><path d="M-4.4 -6 H3 V2 C3 3.4 4 3.8 5.6 4.2 C9 5 9 9.6 5.4 9.6 H-1 C-3.6 9.6 -4.4 8 -4.4 6Z" fill="#F1F3F6"/>'
            '<path d="M-4.4 -2.6 H3 V-.2 H-4.4Z" fill="#B9C0CA"/><path d="M4.4 3.9 L5.6 4.2 C9 5 9 9.6 5.4 9.6 H3.4 C5.2 8 5.4 5.6 4.4 3.9Z M-4.4 5.2 C-2.4 5.6 -1.4 7.4 -1.8 9.5 C-3.7 9.2 -4.4 7.8 -4.4 6Z" fill="#B9C0CA"/>'
            '<rect x="-5.6" y="-10" width="9.8" height="4.6" rx="2.2" fill="#fff"/></g>')


REINDEER = deer(12, 52, 8.5) + deer(88, 52, 8.5, -1) + flake(24, 27, 6) + flake(76, 27, 6) + spark(24, 74, 6) + spark(76, 74, 6) + deer(49, 53, 19)
SOCKS = sock(11, 50, 9, 6) + sock(88, 50, 9, 6) + flake(24, 26, 6) + flake(76, 26, 6) + spark(23, 74, 6) + spark(77, 74, 6) + sock(49, 51, 19, 6)
WOODS = tree(10, 51, 11) + tree(90, 51, 11) + star(24, 30, 5) + star(76, 30, 5) + star(24, 72, 5) + star(76, 72, 5) + tree(50, 51, 19)
DOTS = "".join(f'<circle class="f" cx="{x}" cy="{y}" r="1.3"/>' for x, y in ((38, 12), (50, 13), (62, 12), (38, 89), (50, 90), (62, 89), (38, 28), (62, 28), (38, 75), (62, 75)))
# 번호대마다 (공 색, 밝은 색, 어두운 색, 무늬 색, 번호 색, 무늬)
ORNAMENTS = [("#EFB02E", "#FFE08C", "#B06F12", "#A4611A", "#A8701A", REINDEER), ("#2A72C4", "#7DB8F0", "#123F7C", "#E3F1FF", "#1F58A0", SNOWY),
             ("#CF2B32", "#F58078", "#7E1219", "#F1F3F6", "#B3202A", SOCKS + DOTS), ("#A4ABB8", "#E2E6EE", "#666E7E", "#FFFFFF", "#6A7180", SNOWY),
             ("#8E4EC6", "#CFA6F4", "#4A1F7A", "#FFE08A", "#6B32A8", WOODS + DOTS)]          # 41~45는 보라. 초록은 트리에 묻힌다


def ornament(main, light, dark, line, _, pattern):
    """공 하나의 그림. 가운데 무늬는 뽑혀서 뒤집히면 번호판에 가려진다"""
    return svg_url(100, 100, f"""<defs><radialGradient id="b" cx=".36" cy=".28" r=".8"><stop offset="0" stop-color="{light}"/><stop offset=".42" stop-color="{main}"/><stop offset=".78" stop-color="{main}"/><stop offset="1" stop-color="{dark}"/></radialGradient>
<radialGradient id="h"><stop offset="0" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<radialGradient id="s" cx=".38" cy=".34" r=".7"><stop offset=".55" stop-color="{dark}" stop-opacity="0"/><stop offset=".85" stop-color="{dark}" stop-opacity=".55"/><stop offset="1" stop-color="{dark}" stop-opacity=".95"/></radialGradient>
<clipPath id="k"><circle cx="50" cy="50" r="48"/></clipPath><style>.f{{fill:{line};stroke:none}}</style></defs>
<circle cx="50" cy="50" r="48" fill="url(#b)"/><g clip-path="url(#k)">
<g fill="none" stroke="{line}" stroke-linecap="round"><path d="M8 17 Q50 27 92 17 M6 84 Q50 74 94 84" stroke-width="2.2"/><g opacity=".92">{pattern}</g></g>
<circle cx="50" cy="50" r="48" fill="url(#s)"/><path d="M57 94 A45 45 0 0 0 94 57 A50 50 0 0 1 57 94Z" fill="{light}" opacity=".75"/>
<ellipse cx="33" cy="24" rx="25" ry="15" fill="url(#h)" transform="rotate(-36 33 24)"/><path d="M15 38 Q19 19 38 13 Q43 14 39 19 Q27 25 22 38 Q17 43 15 38Z" fill="#fff" opacity=".88"/><circle cx="18" cy="49" r="2.6" fill="#fff" opacity=".8"/></g>
<circle cx="50" cy="50" r="48" fill="none" stroke="{dark}" stroke-width="2.4"/>""")


# 보너스 공 둘레의 반짝임
TWINKLE = svg_url(100, 100, '<style>.f{fill:#F2B632}</style>' + spark(12, 24, 6) + spark(90, 20, 7) + spark(8, 76, 7) + spark(88, 82, 6)
                  + '<g fill="#F0707A"><circle cx="24" cy="10" r="1.8"/><circle cx="95" cy="52" r="1.8"/><circle cx="20" cy="92" r="1.8"/></g>')


# 자루는 뒷면(입구 안쪽)과 앞면으로 나눠 그리고, 그 사이에 공을 넣는다
SMALL = '<g transform="translate(46 75) scale(.8)">'            # 산타가 안을 수 있는 크기로 줄인다
SACK_BACK = svg_url(460, 380, SMALL + fur(180, 360) + '<ellipse cx="230" cy="112" rx="116" ry="26" fill="#3A0910"/></g>')
SACK_FRONT = svg_url(460, 380, SMALL + """
<defs><linearGradient id="r" x1="0" x2="1"><stop offset="0" stop-color="#7E1420"/><stop offset=".35" stop-color="#B82636"/><stop offset="1" stop-color="#690E19"/></linearGradient></defs>
<path d="M110 112 C118 150 342 150 350 112 C352 170 412 220 412 300 C412 362 380 374 230 374 C80 374 48 362 48 300 C48 220 108 170 110 112Z" fill="url(#r)"/>
<g fill="none" stroke="#4F0912" stroke-width="4" stroke-linecap="round" opacity=".55"><path d="M150 158 C140 200 104 230 92 280"/><path d="M310 158 C320 200 356 230 368 280"/><path d="M196 164 C194 184 186 198 178 210"/><path d="M264 164 C266 184 274 198 282 210"/></g>
""" + RUDOLPH + fur(0, 180) + "</g>")
SANTA = svg_url(200, 330, """
<defs><radialGradient id="coat" cx=".4" cy=".2" r=".85"><stop offset="0" stop-color="#EE5A64"/><stop offset=".45" stop-color="#D23443"/><stop offset="1" stop-color="#8C1424"/></radialGradient>
<radialGradient id="skin" cx=".42" cy=".42" r=".62"><stop offset="0" stop-color="#FFE4D0"/><stop offset=".6" stop-color="#F8CBAA"/><stop offset="1" stop-color="#D8926E"/></radialGradient>
<radialGradient id="cheek"><stop offset="0" stop-color="#F0705F" stop-opacity=".65"/><stop offset="1" stop-color="#F0705F" stop-opacity="0"/></radialGradient>
<radialGradient id="nose" cx=".38" cy=".3" r=".8"><stop offset="0" stop-color="#FFC4B0"/><stop offset=".5" stop-color="#EE8F7C"/><stop offset="1" stop-color="#C45F50"/></radialGradient>
<radialGradient id="beard" cx=".42" cy=".2" r=".9"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".55" stop-color="#F5F4F0"/><stop offset="1" stop-color="#BFC6D4"/></radialGradient>
<linearGradient id="lip" x1="0" x2="0" y1="0" y2="1"><stop offset=".2" stop-color="#FFFFFF"/><stop offset="1" stop-color="#D5D9E2"/></linearGradient>
<radialGradient id="hat" cx=".45" cy=".3" r=".8"><stop offset="0" stop-color="#F2606A"/><stop offset=".5" stop-color="#CE2C3B"/><stop offset="1" stop-color="#84101F"/></radialGradient>
<linearGradient id="fur" x1="0" x2="0" y1="0" y2="1"><stop offset=".1" stop-color="#FFFFFF"/><stop offset=".6" stop-color="#F6F3EC"/><stop offset="1" stop-color="#C9CCD6"/></linearGradient>
<radialGradient id="ball" cx=".38" cy=".32" r=".75"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".6" stop-color="#F3F1EC"/><stop offset="1" stop-color="#BCC2CF"/></radialGradient>
<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"/></filter></defs>
<ellipse cx="70" cy="316" rx="30" ry="12" fill="#1E1E24"/><ellipse cx="122" cy="316" rx="30" ry="12" fill="#1E1E24"/>
<path d="M96 136 C134 136 170 146 178 178 C184 222 176 262 170 304 L22 304 C16 262 8 222 14 178 C22 146 58 136 96 136Z" fill="url(#coat)"/>
<path d="M50 118 C40 156 54 190 96 206 C138 190 152 156 142 118Z" fill="#5A0A16" opacity=".5" filter="url(#soft)"/>
<circle cx="96" cy="98" r="45" fill="url(#skin)"/><circle cx="65" cy="110" r="14" fill="url(#cheek)"/><circle cx="127" cy="110" r="14" fill="url(#cheek)"/>
<path d="M52 82 Q96 96 140 82 L140 74 H52Z" fill="#8A3E2A" opacity=".35" filter="url(#soft)"/>
<path d="M49 96 C42 116 38 134 45 150 C44 162 54 170 60 174 C64 184 76 186 80 191 C88 201 104 201 112 191 C116 186 128 184 132 174 C138 170 148 162 147 150 C154 134 150 116 143 96 C138 114 122 120 96 120 C70 120 54 114 49 96Z" fill="url(#beard)"/>
<g fill="none" stroke="#A9B1C2" stroke-width="1.8" stroke-linecap="round" opacity=".6"><path d="M56 128 C54 144 62 154 68 162"/><path d="M72 140 C70 156 80 168 84 178"/><path d="M96 146 C92 160 100 172 96 188"/><path d="M120 140 C122 156 112 168 108 178"/><path d="M136 128 C138 144 130 154 124 162"/></g>
<path d="M84 128 Q96 148 108 128 Q96 134 84 128Z" fill="#8E1F2B"/><path d="M89 135 Q96 143 103 135 Q96 138 89 135Z" fill="#E8737A"/>
<path d="M96 119 C86 109 72 108 62 118 C57 124 50 124 46 119 C48 135 64 141 79 136 C89 133 94 128 96 123 C98 128 103 133 113 136 C128 141 144 135 146 119 C142 124 135 124 130 118 C120 108 106 109 96 119Z" fill="#7D8597" opacity=".45" transform="translate(0 3)" filter="url(#soft)"/>
<path d="M96 116 C86 106 72 105 62 115 C57 121 50 121 46 116 C48 132 64 138 79 133 C89 130 94 125 96 120 C98 125 103 130 113 133 C128 138 144 132 146 116 C142 121 135 121 130 115 C120 105 106 106 96 116Z" fill="url(#lip)"/>
<g fill="none" stroke="#B4BAC8" stroke-width="1.5" stroke-linecap="round" opacity=".7"><path d="M90 119 C80 126 68 128 58 124"/><path d="M102 119 C112 126 124 128 134 124"/></g>
<ellipse cx="96" cy="108" rx="10" ry="9" fill="url(#nose)"/><ellipse cx="92.500" cy="104.500" rx="3" ry="2.200" fill="#fff" opacity=".8"/>
<g fill="#2A1D1A"><ellipse cx="77" cy="96" rx="5" ry="6"/><ellipse cx="115" cy="96" rx="5" ry="6"/></g><g fill="#fff"><circle cx="75.200" cy="93.500" r="1.900"/><circle cx="113.200" cy="93.500" r="1.900"/></g>
<g fill="none" stroke-linecap="round"><path d="M67 87 Q76 80 87 85M105 85 Q116 80 125 87" stroke="#C4C9D4" stroke-width="6.500"/><path d="M67 86 Q76 79 87 84M105 84 Q116 79 125 86" stroke="#fff" stroke-width="5.500"/></g>
<g transform="translate(192 -4) scale(-1 1)"><path d="M50 76 C52 30 90 6 128 18 C158 27 168 48 173 68 C158 56 148 56 142 76Z" fill="url(#hat)"/>
<g fill="none" stroke="#6F0C19" stroke-width="3" stroke-linecap="round" opacity=".4"><path d="M136 62 C134 46 126 36 112 30"/><path d="M150 52 C146 40 138 32 128 28"/></g><path d="M66 52 C74 34 90 24 108 22" fill="none" stroke="#FFB3B3" stroke-width="5" stroke-linecap="round" opacity=".45" filter="url(#soft)"/>
<circle cx="172" cy="72" r="14" fill="url(#ball)"/></g>
<g fill="url(#fur)"><rect x="42" y="58" width="108" height="23" rx="11.500"/><circle cx="52" cy="62" r="7"/><circle cx="63" cy="64" r="7"/><circle cx="74" cy="62" r="7"/><circle cx="85" cy="64" r="7"/><circle cx="96" cy="62" r="7"/><circle cx="107" cy="64" r="7"/><circle cx="118" cy="62" r="7"/><circle cx="129" cy="64" r="7"/><circle cx="140" cy="62" r="7"/><circle cx="50" cy="75" r="7"/><circle cx="62" cy="77" r="7"/><circle cx="74" cy="75" r="7"/><circle cx="86" cy="77" r="7"/><circle cx="98" cy="75" r="7"/><circle cx="110" cy="77" r="7"/><circle cx="122" cy="75" r="7"/><circle cx="134" cy="77" r="7"/><circle cx="146" cy="75" r="7"/></g>
""")

# 눈밭: 뒤 언덕, 앞 언덕, 움푹한 그늘, 눈 알갱이
SNOW = svg_url(1260, 570, """
<defs><linearGradient id="b" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#E3EEF7"/><stop offset=".16" stop-color="#B4CDE1"/></linearGradient>
<linearGradient id="f" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".12" stop-color="#F3F8FC"/><stop offset=".3" stop-color="#DCE9F3"/></linearGradient>
<filter id="s" x="-30%" y="-100%" width="160%" height="300%"><feGaussianBlur stdDeviation="7"/></filter></defs>
<path d="M0 36 C150 2 300 0 440 20 S740 46 880 18 S1130 0 1260 30 V570 H0Z" fill="url(#b)"/>
<path d="M0 74 C140 34 290 36 420 58 S700 86 850 52 S1110 34 1260 70 V570 H0Z" fill="url(#f)"/>
<g fill="#9FBDD6" filter="url(#s)"><ellipse cx="630" cy="114" rx="172" ry="15" opacity=".95"/><ellipse cx="350" cy="96" rx="62" ry="7" opacity=".5"/>
<ellipse cx="945" cy="140" rx="60" ry="7" opacity=".5"/><ellipse cx="420" cy="150" rx="80" ry="7" opacity=".45"/></g>
<g fill="#FFFFFF" filter="url(#s)"><ellipse cx="350" cy="82" rx="66" ry="8"/><ellipse cx="945" cy="126" rx="62" ry="8"/><ellipse cx="420" cy="137" rx="84" ry="8"/></g>
<g fill="#A9C5DB">""" + "".join(f'<circle cx="{(i * 137) % 1260}" cy="{66 + (i * 53) % 150}" r="{1 + i % 3 * .5}" opacity=".7"/>' for i in range(90)) + "</g>")
# 자루 밑동(BANK)과 내려놓은 공(DRIFT)을 앞에서 덮는 눈더미. 아래쪽은 눈밭에 스며들듯 옅어진다
HEAP = """<defs><linearGradient id="h" x1="0" x2="0" y1="0" y2="1"><stop offset=".2" stop-color="#FFFFFF"/><stop offset=".65" stop-color="#EDF4FA"/><stop offset="1" stop-color="#DCE9F3" stop-opacity="0"/></linearGradient>
<linearGradient id="k" x1="0" x2="0" y1="0" y2="1"><stop offset=".3" stop-color="#B4CDE1"/><stop offset=".7" stop-color="#B4CDE1" stop-opacity="0"/></linearGradient></defs>
<path d="%s" fill="url(#h)" stroke="url(#k)" stroke-width="%s"/>"""
BANK = svg_url(400, 76, HEAP % ("M2 56 C18 46 30 30 54 33 C68 16 98 18 112 31 C132 21 154 27 170 35 C194 27 216 29 238 36 C260 25 284 30 298 29 C318 12 346 20 354 33 C376 32 388 46 398 56 "
                                "C370 74 300 76 200 76 C100 76 30 74 2 56Z", 1.2))
DRIFT = svg_url(200, 60, HEAP % ("M0 46 C24 42 38 24 64 21 C82 19 92 27 108 26 C126 24 136 14 154 22 C174 30 180 42 200 46 C170 58 130 60 100 60 C66 60 30 58 0 46Z", 1.2))
DENT = svg_url(150, 50, '<defs><filter id="s" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="4"/></filter></defs>'
               '<ellipse cx="75" cy="24" rx="56" ry="13" fill="#A9C5DB" filter="url(#s)"/><path d="M20 30 Q75 52 130 30" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" filter="url(#s)"/>')

# 추첨이 끝나면 산타가 드는 나무 팻말. 글씨는 그 위에 겹친 진짜 버튼(make_tree)이 쓴다
SIGN = svg_url(320, 104, """<defs><linearGradient id="w" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#D79A5B"/><stop offset=".5" stop-color="#BE7D42"/><stop offset="1" stop-color="#8E5526"/></linearGradient></defs>
<rect x="6" y="14" width="308" height="86" rx="13" fill="#5B3314"/><rect x="6" y="10" width="308" height="84" rx="13" fill="url(#w)"/><rect x="13" y="17" width="294" height="70" rx="9" fill="none" stroke="#F3C68C" stroke-opacity=".55" stroke-width="2"/>
<g fill="none" stroke="#7A4720" stroke-width="1.6" stroke-linecap="round" opacity=".45"><path d="M22 34 C80 28 130 40 200 33 S280 30 298 35"/><path d="M20 53 C70 58 120 48 180 54 S270 58 300 52"/><path d="M24 73 C90 67 150 79 210 72 S280 74 296 70"/></g>
<path d="M4 17 C10 5 30 3 46 7 C64 0 92 2 108 7 C130 1 160 4 176 7 C200 0 232 2 250 7 C270 2 306 2 316 17 C310 25 300 18 290 20 C276 28 262 18 244 19 C226 25 214 18 194 19 C172 27 158 17 138 19 C118 25 102 17 84 19 C64 27 50 18 32 20 C20 25 10 24 4 17Z" fill="#fff" stroke="#BCD0E2" stroke-width="1"/>
<defs><radialGradient id="m" cx=".4" cy=".28" r=".8"><stop offset="0" stop-color="#55AE79"/><stop offset=".5" stop-color="#2F7D4F"/><stop offset="1" stop-color="#174A2C"/></radialGradient></defs>
<g id="grip"><path d="M320 40 C304 34 284 38 280 52 C277 60 280 66 286 68 C278 74 281 88 294 91 C304 94 314 92 320 88Z" fill="url(#m)" stroke="#123D24" stroke-width="1"/><path d="M286 68 C294 70 302 69 308 66" fill="none" stroke="#123D24" stroke-width="2" stroke-linecap="round" opacity=".6"/></g>
<use href="#grip" transform="translate(320 0) scale(-1 1)"/>""")
# 팔과 소매를 통통하게: 윗면은 밝게, 아랫면은 어둡게, 둘레에는 옅은 그림자
ROUND = 'url("data:image/svg+xml,' + quote("""<svg xmlns="http://www.w3.org/2000/svg"><filter id="r" x="-10%" y="-10%" width="120%" height="125%" color-interpolation-filters="sRGB">
<feGaussianBlur in="SourceAlpha" stdDeviation="7" result="b"/><feOffset in="b" dy="-11" result="up"/><feComposite in="SourceAlpha" in2="up" operator="out" result="low"/><feFlood flood-color="#2E0510" flood-opacity=".42"/><feComposite in2="low" operator="in" result="shade"/>
<feOffset in="b" dy="12" result="down"/><feComposite in="SourceAlpha" in2="down" operator="out" result="top"/><feFlood flood-color="#FFE3DF" flood-opacity=".32"/><feComposite in2="top" operator="in" result="light"/>
<feGaussianBlur in="SourceAlpha" stdDeviation="4"/><feOffset dy="5" result="far"/><feFlood flood-color="#000" flood-opacity=".5"/><feComposite in2="far" operator="in" result="drop"/>
<feMerge><feMergeNode in="drop"/><feMergeNode in="SourceGraphic"/><feMergeNode in="shade"/><feMergeNode in="light"/></feMerge></filter></svg>""") + '#r")'

# 산타의 팔: 어깨에서 손까지 부드러운 곡선(베지에)을 긋고, 그 위에 둥근 소매 조각을 촘촘히 놓는다.
# 자세는 곡선의 점 네 개 (어깨, 휘는 점 둘, 손). 좌표는 자루 그림과 같다. 왼팔은 오른팔을 뒤집은 것이다
MITTEN = svg_url(76, 60, '<defs><radialGradient id="m" cx=".4" cy=".3" r=".8"><stop offset="0" stop-color="#55AE79"/><stop offset=".5" stop-color="#2F7D4F"/><stop offset="1" stop-color="#174A2C"/></radialGradient></defs>'
                 '<path d="M30 36 C26 60 48 62 50 42Z" fill="#256640"/><ellipse cx="42" cy="28" rx="28" ry="21" fill="url(#m)"/>'
                 '<rect x="2" y="1" width="20" height="58" rx="10" fill="#FFFDF7"/>')
ARM_SHAPE, SLEEVE = 26, 48                                                      # 소매 조각 수, 소매 굵기
PLACE = 1.6                                  # 공을 꺼내 눈밭에 내려놓을 때까지 (초). RISE + SHOW보다 짧아야 한다
S = (320, 142)                               # 오른쪽 어깨
HUG = [S, (384, 146), (396, 226), (324, 243)]                                   # 자루를 안은 자세
OVER = [S, (412, 120), (366, 56), (262, 112)]                                   # 손을 자루 입구 위로 든 자세
LIFT = [S, (404, 134), (404, 84), (346, 62)]                                    # 공을 꺼내 든 자세
CARRY = [S, (384, 96), (456, 104), (462, 186)]                                  # 공을 쥐고 옮기는 자세
SET = [S, (398, 118), (460, 186), (474, 264)]                                   # 눈밭에 내려놓은 자세
RAISE = [S, (404, 138), (462, 200), (416, 182)]                                 # 팻말을 든 자세. 손은 팻말 뒤로 가고, 앞에서 쥔 장갑은 SIGN에 그려 둔다
PAT = [S, (398, 110), (462, 162), (472, 236)]                                   # 다독이려고 손을 살짝 든 자세


def dip(x, y):
    return [S, (412, 124), (366, 62), (x, y)]                                    # 손을 자루에 넣은 자세


SIGN_AT, SIGN_HINT = 1.2, "팻말을 눌러 트리를 꾸며 보세요!"      # 추첨이 끝나고 팻말을 들 때까지 (초)
HOME = 2.95                                  # 공을 꺼내기 시작해 다시 자루를 안을 때까지 (초)
# (시각, 자세). 이 사이는 부드럽게 이어진다
MOVES = [(0, HUG), (.42, OVER), (.66, dip(246, 156)), (.86, dip(222, 146)), (1.04, dip(258, 160)), (1.22, dip(226, 148)),
         (1.38, dip(246, 156)), (MIX - .06, dip(236, 188)), (MIX, dip(236, 188)), (MIX + .42, LIFT), (MIX + .95, CARRY),
         (MIX + PLACE, SET), (MIX + 1.7, SET), (MIX + 1.86, PAT), (MIX + 2.02, SET), (MIX + 2.18, PAT), (MIX + 2.34, SET),     # 내려놓고 톡톡
         (MIX + HOME, HUG), (CYCLE, HUG)]


def pose_at(time):
    for (t0, a), (t1, b) in zip(MOVES, MOVES[1:]):
        if time <= t1:
            x = (time - t0) / (t1 - t0)
            x = x * x * (3 - 2 * x)
            return [(p[0] + (q[0] - p[0]) * x, p[1] + (q[1] - p[1]) * x) for p, q in zip(a, b)]
    return HUG


def on_curve(pose, u):
    w = (1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3
    return tuple(sum(k * q[axis] for k, q in zip(w, pose)) for axis in (0, 1))


def hand_angle(pose, near=90):
    """손이 향하는 각도. near에 가까운 쪽으로 골라 손이 한 바퀴 돌지 않게 한다"""
    (x0, y0), (x1, y1) = on_curve(pose, .86), pose[3]
    angle = math.degrees(math.atan2(y1 - y0, x1 - x0))
    return angle + 360 * round((near - angle) / 360)


def held(pose, scale=1):
    """손에 쥔 공의 가운데. 공이 커지면 그만큼 손에서 멀어진다"""
    a, far = math.radians(hand_angle(pose)), 8 + 16 * scale
    return pose[3][0] + far * math.cos(a), pose[3][1] + far * math.sin(a)


def place(k, pose):
    """k번째 소매 조각(마지막은 손)의 transform"""
    x, y = on_curve(pose, k / ARM_SHAPE)
    turn = f" rotate({hand_angle(pose):.1f}deg)" if k == ARM_SHAPE else ""
    return f"transform: translate({x:.1f}px, {y:.1f}px){turn}"


LANDED = tuple(v - BALL / 2 for v in held(SET, 3))                              # 공을 내려놓는 자리: 자루 오른쪽 눈밭 (왼쪽, 위)
GRAB = tuple(v - BALL / 2 for v in held(pose_at(MIX)))                          # 뽑힐 공이 자루 속에서 기다리는 자리 (왼쪽, 위)


def snow_css():
    """공은 늘 있는 눈더미(drift) 뒤로 내려앉는다. 닿을 때 눈가루가 튀고(puff), 그림자(dent)는 공과 함께 나타났다 사라진다"""
    at = lambda sec: f"{sec / CYCLE * 100:.2f}%"
    hit, gone = MIX + PLACE - .2, MIX + RISE + SHOW + FLIP + HOLD         # 천천히 내려놓으므로 멈추기 조금 전에 눈에 닿는다
    x, y = LANDED[0] + BALL / 2, LANDED[1] + BALL * 2          # 공이 눈에 닿는 곳 (가운데, 맨 아래)
    return f"""
.drift, .dent {{ position: absolute; pointer-events: none; }}
.drift {{ left: {x - 100:.0f}px; top: {y - 38:.0f}px; width: 200px; height: 60px; z-index: 3; background: {DRIFT} center / 100% 100%; }}
.dent {{ left: {x - 75:.0f}px; top: {y - 32:.0f}px; width: 150px; height: 50px; opacity: 0; background: {DENT} center / 100% 100%; }}
.puff {{ position: absolute; left: {x:.0f}px; top: {y - 8:.0f}px; z-index: 5; pointer-events: none; }}
@keyframes dent {{ 0%, {at(hit - .45)} {{ opacity: 0; transform: scale(.6); }} {at(hit + .1)}, {at(gone)} {{ opacity: 1; transform: none; }} {at(gone + LEAVE * .6)}, 100% {{ opacity: 0; transform: scale(.7); }} }}
@keyframes puff {{ 0%, {at(hit - .06)} {{ opacity: 0; transform: scale(.3); }} {at(hit)} {{ opacity: 1; transform: scale(.5); animation-timing-function: ease-out; }}
                  {at(hit + .28)} {{ opacity: 1; transform: translate(var(--dx), var(--dy)); animation-timing-function: ease-in; }}
                  {at(hit + .75)}, 100% {{ opacity: 0; transform: translate(calc(var(--dx) * 1.35), 8px) scale(.7); }} }}"""


def puff_html(cls, spread, high, animation):
    """사방으로 튀는 눈가루. spread는 옆으로, high는 위로 튀는 거리"""
    flakes = []
    for i in range(16):
        side = (i - 7.5) / 7.5                                  # -1(왼쪽) ~ 1(오른쪽)
        flakes.append(f'<i style="--dx:{side * spread:.0f}px;--dy:{-high * (.45 + .55 * ((i * 7) % 5) / 4) * (1.15 - abs(side) * .6):.0f}px;'
                      f'--s:{5 + (i * 5) % 7}px;animation:{animation}"></i>')
    return f'<div class="puff {cls}">{"".join(flakes)}</div>'


def arm_css():
    """팔 조각(arm0~)과 손에 쥔 공(lift)의 움직임. 공은 내려놓을 때까지 손에 붙어 있다"""
    times = [k * .06 for k in range(round((MIX + HOME) / .06) + 1)] + [CYCLE]
    css = []
    for k in range(ARM_SHAPE + 1):
        frames = " ".join(f"{at / CYCLE * 100:.2f}% {{ {place(k, pose_at(at))} }}" for at in times)
        css.append(f".arm i:nth-child({k + 1}) {{ {place(k, HUG)}; }}\n@keyframes arm{k} {{ {frames} }}\n@keyframes raise{k} {{ from {{ {place(k, HUG)} }} to {{ {place(k, RAISE)} }} }}")
    # 안을 때는 자루 앞에, 손을 넣고 꺼낼 때는 자루 앞면 뒤에 그린다
    a, b = .42 / CYCLE * 100, (MIX + .5) / CYCLE * 100
    css.append(f"@keyframes layer {{ 0%, {a:.2f}% {{ z-index: 4; }} {a + .01:.2f}%, {b:.2f}% {{ z-index: 1; }} {b + .01:.2f}%, 100% {{ z-index: 4; }} }}")

    ball = []
    for k in range(31):
        u = k / 30
        scale = 1 + 2 * u * u * (3 - 2 * u)              # 가까이 가져오듯 천천히 커진다
        x, y = held(pose_at(MIX + PLACE * u), scale)
        ball.append(f"{u * 100:.1f}% {{ transform: translate({x - BALL / 2 - GRAB[0]:.1f}px, {y - BALL / 2 - GRAB[1]:.1f}px) "
                    f"perspective(300px) rotateY(0deg) scale({scale:.2f}); }}")
    css.append(f"@keyframes lift {{ {' '.join(ball)} }}")
    return "\n".join(css)


def arm_html(side, count=0, sign=None):
    """팔 하나. count번 공을 꺼내 내려놓는다 (0이면 자루를 안고 있다). sign초에 팻말을 든다 (0이면 이미 들고 있다)"""
    parts = ""
    for k in range(ARM_SHAPE + 1):
        moves = [f"arm{k} {CYCLE:.2f}s linear {count}"] if count else []
        if sign is not None:
            moves.append(f"raise{k} {.6 if sign else .01}s ease-in-out {sign:.2f}s forwards")
        parts += f'<i class="{"hand" if k == ARM_SHAPE else "sleeve"}"' + (f' style="animation:{", ".join(moves)}"' if moves else "") + "></i>"
    layers = [f"layer {CYCLE:.2f}s linear {count}"] if count else []
    if sign is not None:
        layers.append(f"behind .01s linear {sign:.2f}s forwards")
    layer = f' style="animation:{", ".join(layers)}"' if layers else ""
    return f'<div class="arm {side}"{layer}>{parts}</div>'


# PARTY일 때 덧입히는 크리스마스 분위기: 눈 오는 배경, 크림색 카드, 산타와 선물 자루
PARTY_STYLE = """
<style>
.stage { position: relative; animation: flakes 9s linear infinite;                                       /* 밤하늘에 눈이 내린다 */
         background: radial-gradient(circle, #fff 0 2.5px, transparent 3.5px) 0 0 / 150px 150px, radial-gradient(circle, rgba(255,255,255,.65) 0 1.5px, transparent 2.5px) 40px 30px / 90px 90px, linear-gradient(#17324F, #1F5C4A); border: 2.5px solid var(--ink); border-radius: 20px; color: #FFF8E1; padding-top: 2.6rem; }
.stage::before { content: ""; position: absolute; left: 12px; right: 12px; top: 10px; height: 16px;      /* 꼬마전구 */
                 background: radial-gradient(circle at 14px 8px, #FF6B6B 0 5px, transparent 6px), radial-gradient(circle at 42px 8px, #FFD740 0 5px, transparent 6px),
                             radial-gradient(circle at 70px 8px, #7CE38B 0 5px, transparent 6px), radial-gradient(circle at 98px 8px, #7CC4FF 0 5px, transparent 6px);
                 background-size: 112px 16px; animation: twinkle 1.6s ease-in-out infinite alternate; }
@keyframes flakes { to { background-position: 0 150px, 40px 210px, 0 0; } }
@keyframes twinkle { from { opacity: .55; } to { opacity: 1; filter: drop-shadow(0 0 5px #FFE9A8); } }
.stage { --hint: 1.6rem; } .hint { font-size: var(--hint); line-height: 1.5; display: grid; } .hint > span { grid-area: 1 / 1; }
.sign { position: absolute; left: 70px; top: 92px; width: 320px; height: 104px; z-index: 3; background: __SIGN__ center / 100% 100% no-repeat; filter: drop-shadow(0 5px 5px rgba(0,0,0,.4)); }
@keyframes behind { to { z-index: 2; } }      /* 팔은 팻말 뒤로 간다 */
@keyframes sign { from { opacity: 0; transform: translateY(80px) scale(.6); } 60% { opacity: 1; transform: translateY(-8px) scale(1.04); } to { opacity: 1; transform: none; } }
/* 진짜 버튼은 팻말 위에 투명하게 겹친다. 위에서부터: 무대 여백 + 안내 글 한 줄 + 팻말 자리 */
.st-key-stagebox { position: relative; }
.st-key-stagebox .st-key-make_tree { --z: 1; --hint: 1.6rem; position: absolute; z-index: 5; width: calc(308px * var(--z)) !important; height: calc(84px * var(--z)); left: calc(50% - 154px * var(--z));
    top: calc(3px + 2.6rem + var(--hint) * 1.5 + (7.6rem + 102px) * var(--z)); }
.st-key-stagebox .st-key-make_tree :is(.stButton, .stTooltipIcon, button) { width: 100%; height: 100%; min-height: 0; }
.stApp .st-key-stagebox .st-key-make_tree button, .stApp .st-key-stagebox .st-key-make_tree button:is(:hover, :active, :focus) { background: none; border: 0; box-shadow: none; padding: 0; border-radius: 13px; }
.stApp .st-key-stagebox .st-key-make_tree button:focus-visible { outline: 3px solid #FFE08A; }
.stApp .st-key-stagebox .st-key-make_tree button p { font-size: calc(1.95rem * var(--z)) !important; color: #FFF6DF !important; text-shadow: 0 2px 0 #5B3314, 0 0 5px rgba(60,30,8,.7); transition: transform .15s; white-space: nowrap; }
.stApp .st-key-stagebox .st-key-make_tree button:hover p { transform: scale(1.08); }
.stage { overflow: hidden; }
.dome { background: none; border: 0; box-shadow: none; margin-top: 7.6rem; }      /* 유리 통 대신 산타와 자루를 놓는다 */
.dome::before { content: ""; position: absolute; left: -400px; right: -400px; bottom: -450px; height: 570px;   /* 눈밭: 무대 바닥까지 덮는다 */
                background: __SNOW__ 50% 0 / 1260px 570px no-repeat; }
.santa { position: absolute; left: 96px; top: -110px; width: 280px; height: 462px; background: __SANTA__ center / contain no-repeat; }
.land, .sack { position: absolute; inset: 0; transform-origin: 50% 100%; }
.arm { position: absolute; inset: 0; z-index: 4; filter: __ROUND__; pointer-events: none; }
.arm.left { transform: scaleX(-1); }
.arm i { position: absolute; left: 0; top: 0; width: 0; height: 0; }
.arm .sleeve::before { content: ""; position: absolute; width: __SLEEVE__px; height: __SLEEVE__px; left: calc(__SLEEVE__px / -2); top: calc(__SLEEVE__px / -2); border-radius: 50%; background: #D83A48; }
.arm .hand::before { content: ""; position: absolute; left: -8px; top: -30px; width: 76px; height: 60px; background: __HAND__ center / contain no-repeat; }
@keyframes leave { 0% { opacity: 1; z-index: 2; transform: translate(var(--tx), var(--ty)) scale(3); }           /* 눈더미에서 들려 나와 번호 칸이 있는 아래로 내려간다 */
                   40% { opacity: 1; z-index: 2; transform: translate(calc(var(--tx) - 15px), calc(var(--ty) - 34px)) scale(2.9); } 41% { z-index: 6; }
                   100% { opacity: 0; z-index: 6; transform: translate(calc(var(--tx) - 60px), calc(var(--ty) + 60px)) scale(2.2); } }
__ARM__
__TOUCH__
.puff i { position: absolute; left: calc(var(--s) / -2); top: calc(var(--s) / -2); width: var(--s); height: var(--s); border-radius: 50%; opacity: 0; background: #fff; box-shadow: 0 0 0 1px rgba(143,180,212,.55); }
.bank { position: absolute; left: 30px; top: 334px; width: 400px; height: 76px; z-index: 3; transform-origin: 50% 100%; background: __BANK__ center / 100% 100%; }      /* 자루 밑동이 눈에 파묻힌다 */
.bank.new { animation: bank .35s ease-out .46s both; }
@keyframes bank { from { opacity: 0; transform: scaleY(.1); } 60% { opacity: 1; transform: scaleY(1.35); } to { transform: none; } }
.puff.drop { left: 230px; top: 366px; }
@keyframes burst { 0% { opacity: 1; transform: scale(.5); animation-timing-function: ease-out; } 40% { opacity: 1; transform: translate(var(--dx), var(--dy)) scale(1.6); animation-timing-function: ease-in; }
                   100% { opacity: 0; transform: translate(calc(var(--dx) * 1.2), 10px); } }
.sack.back { background: __BACK__ center / 100% 100% no-repeat; }
.sack.front { background: __FRONT__ center / 100% 100% no-repeat; z-index: 3; }
.nose { position: absolute; left: 175px; top: 247px; width: 110px; height: 110px; border-radius: 50%; mix-blend-mode: screen; pointer-events: none;      /* 루돌프 코: 꼬마전구처럼 빛난다 */
        background: radial-gradient(circle, rgba(255,190,170,.95) 0 5%, rgba(255,70,60,.8) 13%, rgba(255,50,45,.35) 30%, rgba(255,50,45,.1) 50%, transparent 68%); animation: nose 1.6s ease-in-out infinite alternate; }
@keyframes nose { from { opacity: .15; transform: scale(.8); } to { opacity: 1; transform: scale(1.08); } }
.land { animation: land .9s ease-in both; }               /* 산타가 자루를 털썩 내려놓는다 */
@keyframes land { 0% { transform: translateY(-420px) rotate(-8deg); animation-timing-function: ease-in; }
                  55% { transform: scale(1.1, .86); animation-timing-function: ease-out; }
                  75% { transform: translateY(-16px) scale(.97, 1.04); } 100% { transform: none; } }
@keyframes wobble { 25% { transform: rotate(-1.8deg) scale(1.02, .98); } 75% { transform: rotate(1.8deg) scale(.98, 1.02); } }
.legend { position: relative; margin-top: 1rem; font-size: 1.15rem; color: #1E293B; }
.legend span:nth-child(4) i { background: #565D6B; }                     /* 31~40: 은색은 눈밭에서 흐려 보여 표시만 진회색으로 */
.slot { border-color: #C9A227; background: #FFF3C9; }
.plus { color: #A61C28; }
.stApp { __ARTS__ }
.lotto { text-shadow: none; background: var(--art) center / 100% 100% no-repeat; box-shadow: 0 2px 4px rgba(0,0,0,.35); }      /* 트리 오너먼트 */
.lotto::before { content: ""; position: absolute; left: 32%; top: -33%; width: 36%; height: 41%; background: __CAP__ center / contain no-repeat; }
.lotto.lotto b { position: absolute; inset: 20%; border-radius: 50%; display: flex; align-items: center; justify-content: center; line-height: 1;                       /* 번호판 */
           color: var(--num); background: radial-gradient(circle at 40% 35%, #fff, #FFF8E6 70%, #F3E7CB); box-shadow: 0 0 0 .07em var(--c), 0 0 0 .16em #FFF8E6; }
.bonus { box-shadow: 0 0 12px 5px rgba(255,214,90,.85); }
.bonus::after { content: ""; position: absolute; inset: -38%; background: __TWINKLE__ center / contain no-repeat; animation: twinkle 1.1s ease-in-out infinite alternate; pointer-events: none; }
.final .lotto { position: relative; margin-top: 1.1rem; }
.slot { margin-top: 1.1rem; }
.slot .lotto, .final .lotto { font-size: 1.5rem; }
.mini { font-size: 13px; }
.final { border-top: 2px dashed #C9A227; }
.final h3 { color: #14532D; font-size: 1.7rem; }
@media (max-width: 640px) { .dome { zoom: .46; } .stage, .st-key-stagebox .st-key-make_tree { --hint: 1.2rem; } .st-key-stagebox .st-key-make_tree { --z: .46; } .st-key-stagebox .st-key-make_tree button p { font-size: .95rem !important; } }
@media (prefers-reduced-motion: reduce) { .stApp, .stage::before, .land, .arm, .arm i, .stage, .bank, .puff i, .nose { animation: none !important; }
    .sack { animation: none !important; } }
</style>
""".replace("__SANTA__", SANTA).replace("__ROUND__", ROUND).replace("__SIGN__", SIGN).replace("__BACK__", SACK_BACK).replace("__FRONT__", SACK_FRONT).replace("__ARM__", arm_css()).replace("__HAND__", MITTEN).replace("__SLEEVE__", str(SLEEVE)).replace("__SNOW__", SNOW).replace("__CAP__", CAP).replace("__TWINKLE__", TWINKLE).replace("__ARTS__", " ".join(f"--art{k}: {ornament(*o)};" for k, o in enumerate(ORNAMENTS))).replace("__BANK__", BANK).replace("__TOUCH__", snow_css())

# 입체 공: 왼쪽 위에서 빛을 받는다. 앞에서부터 반짝이는 점, 바닥에서 되비친 빛, 밝은 면에서 그늘로 넘어가는 공 색
SPHERE = ("radial-gradient(ellipse 17% 11% at 33% 17%, rgba(255,255,255,.95), rgba(255,255,255,.55) 55%, transparent), "
          "radial-gradient(circle at 60% 104%, rgba(255,255,255,.38), transparent 30%), "
          "radial-gradient(circle at 36% 28%, color-mix(in srgb, var(--flat) 58%, #fff), var(--flat) 42%, color-mix(in srgb, var(--flat) 62%, #000) 82%, color-mix(in srgb, var(--flat) 42%, #000))")
# 공에 붙은 흰 번호판. 공의 둥근 면을 따라 아래쪽이 살짝 어둡다
PLATE = ("display: flex; align-items: center; justify-content: center; width: 62%; height: 62%; border-radius: 50%; line-height: 1; color: #1B262C; "
         "background: radial-gradient(circle at 40% 30%, #fff 45%, #E3E1DA); box-shadow: 0 0 0 .5px rgba(0,0,0,.18);")

# 실제 추첨기 버전: 투명한 둥근 통. 진열대가 내려가 공을 쏟고, 아래에서 바람이 불고, 맨 위 뚜껑으로 공이 나온다
REAL_STYLE = """
<style>
.stage { background: var(--board-bg); color: var(--board-ink); border: 3px solid var(--board-border); border-radius: 20px; }
.dome { width: 460px; height: 546px; margin: .4rem auto 0; background: none; border: 0; border-radius: 0; box-shadow: none; }
.globe { position: absolute; left: 60px; top: 150px; width: 340px; height: 340px; box-sizing: border-box; border: 3px solid var(--ink); border-radius: 50%; z-index: 1; background: radial-gradient(circle at 50% 40%, #fff 0 35%, color-mix(in srgb, var(--badge) 28%, #fff) 100%); }
.glass { position: absolute; left: 60px; top: 150px; width: 340px; height: 340px; border-radius: 50%; z-index: 3; pointer-events: none;
         background: radial-gradient(ellipse 34px 74px at 20% 34%, rgba(255,255,255,.75), transparent 75%), radial-gradient(circle at 50% 50%, transparent 78%, rgba(27,38,44,.12) 100%); }
.pipe { position: absolute; left: 210px; top: 92px; width: 40px; height: 62px; box-sizing: border-box; border: solid var(--ink); border-width: 0 3px; background: rgba(255,255,255,.7); z-index: 1; }
.pipe::before { content: ""; position: absolute; left: -11px; right: -11px; top: -5px; height: 9px; border: 2.5px solid var(--ink); border-radius: 6px; background: var(--badge); box-sizing: border-box; }
.lid { position: absolute; left: 206px; top: 147px; width: 48px; height: 9px; box-sizing: border-box; border: 2.5px solid var(--ink); border-radius: 6px; background: var(--accent); z-index: 3; transform-origin: 0 50%; }
@keyframes lid { 0%, __OPEN__% { transform: none; } __WIDE__%, __SHUT__% { transform: rotate(-78deg); } __DONE__%, 100% { transform: none; } }
.base { position: absolute; left: 118px; top: 470px; width: 224px; height: 70px; box-sizing: border-box; border: 3px solid var(--ink); border-radius: 18px 18px 14px 14px; background: var(--accent-sub); box-shadow: 0 5px 0 var(--ink); }
.base::after { content: ""; position: absolute; left: 50%; bottom: 10px; width: 120px; height: 18px; margin-left: -60px; border: 2.5px solid var(--ink); border-radius: 9px; box-sizing: border-box; background: repeating-linear-gradient(90deg, var(--ink) 0 3px, #fff 3px 11px); }
.tray { position: absolute; left: 95px; top: 241px; width: 270px; height: 154px; box-sizing: border-box; z-index: 1; border: 2.5px solid var(--ink); border-radius: 12px; background: repeating-linear-gradient(#fff 0 26px, color-mix(in srgb, var(--ink) 25%, transparent) 26px 28px, #fff 28px 29px) 0 3px; }
.tray.gone { animation: lower __LEAD__s ease-in both; }
@keyframes lower { 45% { opacity: 1; transform: translateY(46px); } 80%, 100% { opacity: 0; transform: translateY(120px) scaleY(.4); } }
@keyframes pour { from { transform: translate(var(--rx), var(--ry)); } 45% { transform: translate(var(--rx), calc(var(--ry) + 46px)); } to { transform: none; } }
.wind i { position: absolute; bottom: 74px; width: 5px; height: 60px; border-radius: 3px; background: color-mix(in srgb, var(--ink) 22%, transparent); opacity: 0; z-index: 1; animation: wind .55s linear infinite; }
@keyframes wind { 0% { opacity: 0; transform: scaleY(.3); } 30% { opacity: 1; } 100% { opacity: 0; transform: translateY(-170px); } }
.wind { animation: appear .01s linear reverse both; }
.lotto.mini { background: __SPHERE__; border: 0; box-shadow: 0 2px 3px rgba(0,0,0,.38); text-shadow: none; z-index: 2; }
.mini.out { z-index: 4; } .lotto.mini b { __PLATE__ width: 53%; height: 53%; font-weight: 800; font-size: 10.5px; letter-spacing: -.05em; }
@keyframes exit { 30% { transform: translate(var(--tx), var(--ly)); } 62% { transform: translate(var(--tx), var(--uy)); } to { transform: translate(var(--tx), var(--ty)) scale(3); } }
@media (max-width: 640px) { .dome { zoom: .58; } }
@media (prefers-reduced-motion: reduce) { .tray.gone, .wind { display: none; } .lid { animation: none !important; } }
</style>
""".replace("__LEAD__", str(LEAD)).replace("__SPHERE__", SPHERE).replace("__PLATE__", PLATE)
for _name, _at in (("__OPEN__", MIX - .15), ("__WIDE__", MIX), ("__SHUT__", MIX + RISE * .6), ("__DONE__", MIX + RISE * .8)):
    REAL_STYLE = REAL_STYLE.replace(_name, f"{_at / CYCLE * 100:.1f}")

# 두 버전이 함께 쓰는 결과 랙: 점선 칸과 번호 구간별 색
RACK_STYLE = """
<style>
.hint { font-weight: 800; } .stApp .hint { font-size: 1.15rem; }
.row { gap: 12px; padding: 16px; background: var(--bg); border: 2px solid var(--ink); border-radius: 18px; }
.slot, .final .lotto { width: 52px; height: 52px; margin: 0; }
.slot { border: 2px dashed color-mix(in srgb, var(--ink) 35%, transparent); background: rgba(255,255,255,.6); display: flex; align-items: center; justify-content: center; font-weight: 800; color: color-mix(in srgb, var(--ink) 60%, transparent); }
.stApp :is(.slot, .final) .lotto { background: __SPHERE__; border: 0; box-shadow: 0 5px 7px -1px rgba(0,0,0,.42); text-shadow: none; font-size: 1.15rem; }
.stApp :is(.slot, .final) .lotto::before, .stApp :is(.slot, .final) .lotto::after { content: none; }
.stApp :is(.slot, .final) .lotto b { position: static; __PLATE__ font-weight: 800; }
.slot:has(.lotto) { color: transparent; }
.stApp .legend i { background: __SPHERE__; border: 0; width: 1em; height: 1em; }
.plus { color: var(--ink); font-weight: 800; }
.final { border-top: 2px dashed var(--muted); } .stApp .final h3 { color: var(--ink); font-size: 1.15rem; font-weight: 800; }
.pending { animation: popIn .25s cubic-bezier(.34, 1.56, .64, 1) forwards; }
@keyframes popIn { 0% { transform: scale(.5); opacity: 0; } 100% { transform: scale(1); opacity: 1; } }
.st-key-tree { background: var(--bg); border: 2.5px solid var(--ink); border-radius: 20px; padding: 14px; }
@media (max-width: 640px) { .row { gap: 6px; padding: 12px 6px; } .slot, .final .lotto { zoom: .74; } }
</style>
""".replace("__SPHERE__", SPHERE).replace("__PLATE__", PLATE)

# 효과음: 소리 파일 없이 브라우저(Web Audio)로 직접 만든다. st.html은 스크립트를 막아서 st.iframe으로 넣는다.
# SYNTH는 추첨(SOUND)과 트리(TREE)가 함께 쓰는 악기 모음이다. 잔향은 넣지 않고, 낮은 소리는 깎는다
SYNTH = """
  // 버튼을 누른 화면(부모 창)에서 소리를 내야 브라우저가 자동 재생을 막지 않는다
  const W = window.parent, LIMIT = 20;                                      // 한꺼번에 울리는 소리 수
  if (!W.__lotto645) { const AC = W.AudioContext || W.webkitAudioContext; W.__lotto645 = { ctx: new AC() }; }
  const shared = W.__lotto645, ctx = shared.ctx, voices = [];
  const hush = node => { node.gain.setTargetAtTime(0, ctx.currentTime, .012); W.setTimeout(() => node.disconnect(), 90); };      // 뚝 끊지 않고 재빨리 줄인다
  if (shared.out) hush(shared.out);                                         // 앞 화면의 소리는 멈춘다
  const out = shared.out = ctx.createGain(), thin = ctx.createBiquadFilter(), guard = ctx.createDynamicsCompressor();
  thin.type = "highpass"; thin.frequency.value = 130;                       // 웅웅거리는 저음을 깎는다
  guard.threshold.value = -12; guard.ratio.value = 10; guard.attack.value = .003; guard.release.value = .12;                     // 겹쳐도 찢어지지 않게 누른다
  out.connect(thin).connect(guard).connect(ctx.destination); ctx.resume();
  const wake = () => { if (ctx.state !== "running") ctx.resume(); }, KINDS = ["pointerdown", "pointerup", "click", "keydown"];
  KINDS.forEach(kind => W.document.addEventListener(kind, wake, true));     // 브라우저는 한 번 누르기 전까지 소리를 막는다. 도중에 막혀도 누르면 다시 켜진다
  window.addEventListener("pagehide", () => KINDS.forEach(kind => W.document.removeEventListener(kind, wake, true)));
  const tell = () => { W.document.documentElement.dataset.sound = ctx.state === "running" ? "on" : "wait"; };      // 막혀 있으면 화면에 안내가 뜬다 (STYLE)
  const soundOn = () => { const box = W.document.querySelector(".st-key-lotto_sound input"); return !!box && box.checked; };
  let open = soundOn(); out.gain.value = open ? 1 : 0;
  tell(); setInterval(() => { tell(); if (soundOn() !== open) { open = !open; out.gain.setTargetAtTime(open ? 1 : 0, ctx.currentTime, .012); } }, 60);      // 울리는 중에 꺼도 바로 조용해진다
  window.addEventListener("pagehide", () => hush(out));                     // 다른 탭으로 옮기면 멈춘다
  if (!shared.hiss) {                                                       // 1초짜리 잡음. 잘라서 쓴다
    shared.hiss = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const data = shared.hiss.getChannelData(0); for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  }
  const between = (a, b) => a + Math.random() * (b - a);

  // 소리 하나의 자리. 부드럽게 커졌다 작아져야 '틱' 하는 잡음이 없다. 자리가 없으면 작은 소리는 거르고, 중요한 소리(keep)는 가장 오래된 소리를 밀어낸다
  function voice(at, length, volume, attack, keep, into = out) {
    const busy = voices.filter(v => v.start < at + length && v.end > at);
    if (busy.length >= LIMIT) {
      if (!keep) return null;
      const old = busy.reduce((a, b) => a.start < b.start ? a : b), when = Math.max(at, old.start);
      old.fade.gain.setTargetAtTime(0, when, .008); old.end = when;
    }
    const g = ctx.createGain(), fade = ctx.createGain();
    g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(volume, at + attack);
    g.gain.exponentialRampToValueAtTime(volume * .001, at + length); g.gain.linearRampToValueAtTime(0, at + length + .01);
    g.connect(fade).connect(into); voices.push({ start: at, end: at + length, fade });
    return g;
  }
  function tone(freq, at, length, volume, { to = freq, type = "sine", attack = .004, keep = false } = {}) {
    const g = voice(at, length, volume, attack, keep); if (!g) return;
    const o = ctx.createOscillator(); o.type = type; o.frequency.setValueAtTime(freq, at); o.frequency.exponentialRampToValueAtTime(to, at + length);
    o.connect(g); o.start(at); o.stop(at + length + .02);
  }
  function hiss(freq, at, length, volume, { to = freq, q = 1.2, attack = .004 } = {}) {
    const g = voice(at, length, volume, attack, false); if (!g) return;
    const n = ctx.createBufferSource(), f = ctx.createBiquadFilter(); n.buffer = shared.hiss; n.loop = true;
    f.type = "bandpass"; f.Q.value = q; f.frequency.setValueAtTime(freq, at); f.frequency.exponentialRampToValueAtTime(to, at + length);
    n.connect(f).connect(g); n.start(at, Math.random()); n.stop(at + length + .02);
  }
  // 오르골 한 음: 쇠빗을 퉁긴 소리를 물리 모형으로 만든다. 음마다 한 번 만들어 두고 다시 쓴다
  shared.box = shared.box || {};
  function comb(freq) {
    if (shared.box[freq]) return shared.box[freq];
    const R = ctx.sampleRate, length = 2.4, buffer = ctx.createBuffer(1, R * length, R), d = buffer.getChannelData(0), ring = 1.5 * Math.pow(523 / freq, .45);
    // [배음, 세기, 사라지는 시간]. 기본음 둘은 아주 살짝 어긋나 은은하게 일렁이고, 높은 배음은 퉁기는 순간에만 난다
    const modes = [[1, .62, ring * .75], [1.0011, .38, ring], [2.003, .13, ring * .3], [3.01, .05, ring * .16], [6.27, .06, .05], [9.1, .02, .022]];
    for (const [ratio, level, fall] of modes) {
      const w = 2 * Math.PI * freq * ratio / R, phase = Math.random() * .6, end = Math.min(d.length, fall * 7 * R);
      if (freq * ratio > 9000) continue;
      for (let i = 0; i < end; i++) d[i] += level * Math.exp(-i / (fall * R)) * Math.sin(w * i + phase);
    }
    let knock = 0;
    for (let i = 0; i < R * .03; i++) { knock += ((Math.random() * 2 - 1) - knock) * .16; d[i] += knock * .22 * Math.exp(-i / (R * .005)); }      // 핀이 쇠빗을 놓는 '톡'
    for (let i = 0; i < R * .0025; i++) d[i] *= i / (R * .0025);
    for (let i = 0; i < R * .2; i++) d[d.length - 1 - i] *= i / (R * .2);
    return shared.box[freq] = buffer;
  }
  // 나무 상자 안에서 울리는 듯한 아주 짧은 울림 (오르골 음색에만)
  const dry = ctx.createGain(), room = ctx.createConvolver(), wet = ctx.createGain(), air = ctx.createBuffer(1, ctx.sampleRate * .55, ctx.sampleRate);
  { const d = air.getChannelData(0); let low = 0; for (let i = 0; i < d.length; i++) { low += ((Math.random() * 2 - 1) - low) * .3; d[i] = low * Math.exp(-i / (ctx.sampleRate * .11)); } }
  room.buffer = air; wet.gain.value = .22; dry.connect(out); dry.connect(room).connect(wet).connect(out);
  function pluck(freq, at, volume, bright, damp = 0) {
    const g = voice(at, 2.3, volume, .001, true, dry), n = ctx.createBufferSource(), f = ctx.createBiquadFilter();
    g.gain.cancelScheduledValues(at); g.gain.setValueAtTime(volume, at);    // 사라지는 모양은 소리 안에 이미 들어 있다
    f.type = "lowpass"; f.frequency.value = 2200 + 3800 * bright;           // 여리게 퉁기면 소리도 둥글다
    if (damp) g.gain.setTargetAtTime(0, at + .02, damp);                      // 여운을 줄인다. 숫자가 작을수록 짧다 (초)
    n.buffer = comb(freq); n.connect(f).connect(g); n.start(at);
  }
  const bell = (freq, at, volume) => pluck(freq, at, volume, 1.1, 2.6);     // 오너먼트와 별의 종소리도 오르골 음색이다. 잇따라 울리므로 여운은 조금 짧게
  // 눈 밟는 소리: 음이 있는 소리는 하나도 쓰지 않는다. 작은 얼음 알갱이 수백 개가 불규칙하게 부서지고, 그 밑에서 눈이 폭신하게 눌린다
  function snowStep(length) {
    const R = ctx.sampleRate, buffer = ctx.createBuffer(1, Math.ceil(R * length), R), d = buffer.getChannelData(0);
    const hump = (x, center, width) => Math.exp(-(((x - center) / width) ** 2));
    const ease = x => { const u = Math.min(1, x / .3); return u * u * (3 - 2 * u); };                 // 닿는 순간이 튀지 않게 천천히 커진다
    const press = x => ease(x) * (hump(x, .34, .24) + .3 * hump(x, .66, .2));                         // 한 번에 포옥 눌리고 스르르 가라앉는다
    for (let at = 0; at < length;) {                                        // 알갱이: 저마다 높이와 길이와 세기가 다르다
      const freq = 260 * Math.pow(4, Math.random()), fall = between(.004, .012) * R, power = press(at / length) * Math.pow(Math.random(), 2.2);
      const r = Math.exp(-Math.PI * freq * .9 / R), c = 2 * r * Math.cos(2 * Math.PI * freq / R), start = Math.floor(at * R);
      for (let k = 0, y1 = 0, y2 = 0; k < fall * 5 && start + k < d.length; k++) {
        const y = (Math.random() * 2 - 1) * Math.exp(-k / fall) + c * y1 - r * r * y2; y2 = y1; y1 = y;
        d[start + k] += y * power * (1 - r);
      }
      at += between(.0006, .0042);
    }
    let soft = 0, body = 0, grit = 0, aim = 0, warm = 0, warmer = 0;
    for (let i = 0; i < d.length; i++) {                                    // 눌리는 눈: 고르지 않게 바스락거리는 바탕
      if (i % 220 === 0) aim = Math.random();
      const x = i / d.length, noise = Math.random() * 2 - 1; grit += (aim - grit) * .012;
      soft += (noise - soft) * .075; body += (noise - body) * .04;
      d[i] = d[i] * .3 + soft * press(x) * (.7 + grit * .6) * .5 + body * hump(x, .32, .22) * ease(x) * 1.1;
      warm += (d[i] - warm) * .25; warmer += (warm - warmer) * .25; d[i] = warmer;               // 사각거리는 높은 소리를 두 번 거른다
      d[i] *= Math.min(1, (d.length - i) / (R * .16));
    }
    const top = d.reduce((m, v) => Math.max(m, Math.abs(v)), 0); for (let i = 0; i < d.length; i++) d[i] /= top;
    return buffer;
  }
  function crunch(at, volume, length = .62) {                               // 폭신한 뽀드득. 부를 때마다 새로 만들어 똑같은 소리가 없다
    const g = voice(at, length + .05, volume, .003, true), n = ctx.createBufferSource();
    g.gain.cancelScheduledValues(at); g.gain.setValueAtTime(volume, at);    // 크기 변화는 소리 안에 이미 들어 있다
    n.buffer = snowStep(length); n.connect(g); n.start(at);
  }
  function sparkle(at, count = 3) {                                         // 별가루: 아주 작고 높은 반짝임
    for (let i = 0; i < count; i++) tone(between(2900, 4300), at + i * between(.05, .085), .1, .022);
  }
  const chimes = (freqs, at, volume) => freqs.forEach((f, k) => bell(f, at + k * .09, volume));      // 올라가는 차임
"""
# 오르골로 연주하는 캐럴. 저작권이 끝난 옛 노래만 음표로 적었다: 음이름*길이(박), 길이가 없으면 1박
# chords는 한 마디에 하나, G/C는 마디 가운데서 바뀐다. key는 반음 몇 개를 올려 연주할지
CAROLS = [
    {"name": "징글벨 (Jingle Bells)", "beats": 4, "beat": .42, "pickup": 0,        # 1857년
     "tune": "G4 E5 D5 C5 G4*3 G4*.5 G4*.5 G4 E5 D5 C5 A4*4 A4 F5 E5 D5 B4*4 G5 G5 F5 D5 E5*4 G4 E5 D5 C5 G4*4 G4 E5 D5 C5 A4*3 A4 A4 F5 E5 D5 G5 G5 G5 G5 A5 G5 F5 D5 C5*2 G5*2 "
             "E5 E5 E5*2 E5 E5 E5*2 E5 G5 C5*1.5 D5*.5 E5*4 F5 F5 F5*1.5 F5*.5 F5 E5 E5 E5*.5 E5*.5 E5 D5 D5 E5 D5*2 G5*2 "
             "E5 E5 E5*2 E5 E5 E5*2 E5 G5 C5*1.5 D5*.5 E5*4 F5 F5 F5*1.5 F5*.5 F5 E5 E5 E5*.5 E5*.5 G5 G5 F5 D5 C5*4",
     "chords": "C C C F F G G C C C C F F G G C C C C C F C G G C C C C F C G C"},
    {"name": "We Wish You a Merry Christmas", "beats": 3, "beat": .46, "pickup": 1,  # 영국 민요
     "tune": "G4 C5 C5*.5 D5*.5 C5*.5 B4*.5 A4 A4 A4 D5 D5*.5 E5*.5 D5*.5 C5*.5 B4 G4 G4 E5 E5*.5 F5*.5 E5*.5 D5*.5 C5 A4 G4*.5 G4*.5 A4 D5 B4 C5*2 "
             "G4 C5 C5 C5 B4*2 B4 C5 B4 A4 G4*2 D5 E5 D5 C5 G5 G4 G4*.5 G4*.5 A4 D5 B4 C5*2",
     "chords": "C F D G C F G C C G F G C C G C"},
    {"name": "고요한 밤 거룩한 밤 (Silent Night)", "beats": 3, "beat": .6, "pickup": 0, "key": 5,      # 1818년
     "tune": "G4*1.5 A4*.5 G4 E4*3 G4*1.5 A4*.5 G4 E4*3 D5*2 D5 B4*3 C5*2 C5 G4*3 A4*2 A4 C5*1.5 B4*.5 A4 G4*1.5 A4*.5 G4 E4*3 "
             "A4*2 A4 C5*1.5 B4*.5 A4 G4*1.5 A4*.5 G4 E4*3 D5*2 D5 F5*1.5 D5*.5 B4 C5*3 E5*3 C5*1.5 G4*.5 E4 G4*1.5 F4*.5 D4 C4*6",
     "chords": "C C C C G G C C F F C C F F C C G G C C C G C C"},
    {"name": "기쁘다 구주 오셨네 (Joy to the World)", "beats": 2, "beat": .58, "pickup": 0, "key": 5,  # 1839년
     "tune": "C5 B4*.75 A4*.25 G4*1.5 F4*.5 E4 D4 C4*1.5 G4*.5 A4*1.5 A4*.5 B4*1.5 B4*.5 C5*1.5 C5*.5 C5*.5 B4*.5 A4*.5 G4*.5 G4*.75 F4*.25 E4*.5 C5*.5 "
             "C5*.5 B4*.5 A4*.5 G4*.5 G4*.75 F4*.25 E4*.5 E4*.5 E4*.5 E4*.5 E4*.5 E4*.25 F4*.25 G4*1.5 F4*.25 E4*.25 D4*.5 D4*.5 D4*.5 D4*.25 E4*.25 F4*1.5 E4*.25 D4*.25 "
             "C4*.5 C5 A4*.5 G4*.75 F4*.25 E4*.5 F4*.5 E4 D4 C4*2",
     "chords": "C C C/G C F G C C C C C C C G G C C C/G C"},
    {"name": "Deck the Halls", "beats": 4, "beat": .38, "pickup": 0,                       # 웨일스 민요
     "tune": "G5*1.5 F5*.5 E5 D5 C5 D5 E5 C5 D5*.5 E5*.5 F5*.5 D5*.5 E5*1.5 D5*.5 C5 B4 C5*2 G5*1.5 F5*.5 E5 D5 C5 D5 E5 C5 D5*.5 E5*.5 F5*.5 D5*.5 E5*1.5 D5*.5 C5 B4 C5*2 "
             "D5*1.5 E5*.5 F5 D5 E5*1.5 F5*.5 G5 D5 E5*.5 F#5*.5 G5 A5*.5 B5*.5 C6 B5 A5 G5*2 G5*1.5 F5*.5 E5 D5 C5 D5 E5 C5 A5*.5 A5*.5 A5*.5 A5*.5 G5*1.5 F5*.5 E5 D5 C5*2",
     "chords": "C C G/C G/C C C G/C G/C G C/G C/G G C C F/C G/C"},
    {"name": "소나무야 (O Christmas Tree)", "beats": 3, "beat": .56, "pickup": .5,                    # 독일 민요
     "tune": "G4*.5 C5*.75 C5*.25 C5*1.5 D5*.5 E5*.75 E5*.25 E5*1.5 E5*.5 D5*.5 E5*.5 F5 B4 D5 C5*1.5 G4*.5 C5*.75 C5*.25 C5*1.5 D5*.5 E5*.75 E5*.25 E5*1.5 E5*.5 D5*.5 E5*.5 F5 B4 D5 C5*1.5 G5*.5 "
             "G5*.75 E5*.25 A5*1.5 G5*.5 G5*.75 F5*.25 F5*1.5 F5*.5 F5*.75 D5*.25 G5*1.5 F5*.5 F5*.75 E5*.25 E5*1.5 G4*.5 C5*.75 C5*.25 C5*1.5 D5*.5 E5*.75 E5*.25 E5*1.5 E5*.5 D5*.5 E5*.5 F5 B4 D5 C5*2",
     "chords": "C C G G/C C C G G/C C D G C C C G G/C"},
]
MEDLEY, NO_MUSIC = "🎶 메들리 (전곡 이어듣기)", "🔕 음악 없음 (효과음만)"


def carol_notes(song):
    """[시각(초), 세기, 주파수, 계이름(도=0)]을 시간 순서로 늘어놓는다. 사람이 태엽을 감은 오르골처럼 박자와 세기가 조금씩 다르고, 노래 끝은 느려진다"""
    half = lambda name: 12 * (int(name[-1]) + 1) + "C D EF G A B".index(name[0]) + ("#" in name)
    triads = {"C": ("C4", "G4", "E4", "G4"), "D": ("D4", "A4", "F4", "A4"), "F": ("C4", "A4", "F4", "A4"), "G": ("D4", "B4", "G4", "B4")}     # 반주는 한 음씩 펼친다
    r, notes = random.Random(3), []
    tune = [(name, float(long or 1)) for name, _, long in (token.partition("*") for token in song["tune"].split())]
    beats, total, key = song["beats"], sum(long for _, long in tune), song.get("key", 0)

    def when(b):
        slow = max(0, b - (total - 6))                                        # 마지막 여섯 박은 태엽이 풀리듯 느려진다
        return song["beat"] * (b + .05 * slow ** 2 + .12 * math.sin(b * math.pi / 8))

    def add(b, power, name, up):
        notes.append([round(max(0, when(b) + r.uniform(-.009, .009)), 3), round(power * r.uniform(.86, 1.1), 3),
                      round(440 * 2 ** ((half(name) + up - 69) / 12), 2), "CDEFGAB".index(name[0])])

    at = 0
    for name, long in tune:
        spot = (at - song["pickup"]) % beats
        swell = .9 + .16 * math.sin(math.pi * (at % (beats * 4)) / (beats * 4))                                        # 네 마디마다 부풀었다 가라앉는다
        add(at, swell * (1 if spot == 0 else .88 if spot == int(spot) else .74), name, key)
        at += long
    for k, chord in enumerate(song["chords"].split()):
        for b in range(beats):
            if song["pickup"] + k * beats + b < total:
                now = chord.split("/")[0 if b < beats // 2 else -1]
                add(song["pickup"] + k * beats + b + .015, .42 if b == 0 else .27, triads[now][b], key - 12 if key else 0)      # 올려 연주하는 노래는 반주를 한 옥타브 내려 가락과 떼어 놓는다
    return sorted(notes), round(when(total) + 2.2, 3)                         # 노래 사이에 쉰다


# 추첨 화면(SOUND)과 완성한 트리(TREE)가 함께 쓴다
CAROL = """  // ---- 배경 음악: 공을 뽑거나 트리에 다는 동안에는 쉬고, 끝나면 멈춘 곳부터 잇는다
  const SONGS = __SONG__;                                                   // [{ name, notes, total }]
  let onNote = null;                                                        // 음을 예약할 때마다 부른다. 트리의 꼬마전구가 쓴다
  const chosen = () => W.document.querySelector(".lotto-song")?.textContent || "";                    // 화면에서 고른 노래. 트리를 다시 그리지 않고 바꾸려고 직접 읽는다
  function wait() {
    let base = null, spot = shared.song || {};
    setInterval(() => {
      const pick = chosen(), now = ctx.currentTime;
      if (spot.pick !== pick) {                                             // 노래를 바꾸면 처음부터. 앞 노래의 여운이 가라앉을 때까지 잠깐 쉰다
        spot = shared.song = { pick, k: Math.max(0, SONGS.findIndex(s => s.name === pick)), i: 0, from: spot.pick ? now + 1.6 : 0 }; base = null;
      }
      if (!open || W.document.hidden || ctx.state !== "running" || pick === "__NONE__" || now < spot.from) { base = null; return; }      // 효과음을 껐거나 다른 창을 보고 있다
      if (base === null) base = now + .2 - SONGS[spot.k].notes[spot.i][0];
      while (SONGS[spot.k].notes[spot.i][0] + base < now + 1.3) {           // 1.3초 앞까지만 미리 예약한다
        const { notes, total } = SONGS[spot.k], [at, power, freq, step] = notes[spot.i], when = Math.max(at + base, now + .01);
        pluck(freq, when, .036 * power, power); if (onNote) onNote(when, power, step);
        if (++spot.i === notes.length) { spot.i = 0; base += total; if (pick === "__ALL__") spot.k = (spot.k + 1) % SONGS.length; }      // 메들리는 다음 곡으로, 고른 곡은 되풀이
      }
    }, 250);
  }""".replace("__NONE__", NO_MUSIC).replace("__ALL__", MEDLEY)
SOUND = """<script>
(function () {
__SYNTH__
  const BALLS = __BALLS__, T = __TIMES__, LAST = __LAST__, WAIT = __WAIT__, t0 = ctx.currentTime + .05 + T.lead;
__CAROL__
  if (WAIT) setTimeout(wait, BALLS.length ? (BALLS.length * T.cycle + 2) * 1000 : 0);
  if (!BALLS.length) return;
  function roll(at, length) {                                               // 또로록·차르륵: 고르지 않은 간격. 끝으로 갈수록 뜸해지고 낮아진다
    hiss(2100, at, length, .07, { to: 1300, q: .7, attack: .08 });
    for (let t = 0; t < length - .03;) {
      const slow = Math.max(0, (t / length - .55) / .45), pitch = 1 - .3 * slow, level = between(.5, 1) * (1 - .3 * slow);
      hiss(between(2300, 4800) * pitch, at + t, between(.022, .04), .75 * level, { q: 4, attack: .002 });
      if (Math.random() < .7) tone(between(1500, 2900) * pitch, at + t, between(.018, .032), .09 * level, { type: "triangle", attack: .002 });
      t += between(.024, .07) * (1 + 3 * slow * slow);
    }
  }
  const NOTES = [523.25, 587.33, 659.25, 783.99, 880, 1046.5, 1174.66];     // 뽑을수록 음이 올라간다
  if (T.lead) roll(t0 - T.lead * .6, T.lead * .6);                          // 진열대에서 공이 쏟아진다
  BALLS.forEach((k, n) => {
    const s = t0 + n * T.cycle;
    roll(s, T.mix);
    hiss(900, s + T.mix, .2, .16, { to: 1900, q: .8, attack: .06 });        // 공을 꺼낸다: 자루에 스치는 소리
    if (T.land) {
      crunch(s + T.land, .5);                                               // 눈밭에 내려놓는다: 뽀드득
      T.pats.forEach(at => crunch(s + at, .12, .24));                       // 산타가 눈을 톡톡 다독인다
    }
    tone(NOTES[k], s + T.number, .1, .13, { to: NOTES[k] * 1.12, keep: true });      // 번호가 보인다: 톡
  });
  if (LAST) chimes([523.25, 659.25, 783.99, 1046.5], t0 + BALLS.length * T.cycle + .3, .14);
})();
</script>""".replace("__SYNTH__", SYNTH).replace("__CAROL__", CAROL)


def party():
    """파티 모습으로 꾸미는가"""
    return PARTY


def paint(n):
    """번호대에 맞는 공의 색과 그림 (CSS 변수)"""
    k = next(k for k, band in enumerate(BANDS) if n <= band[0])
    flat = f"--flat:{BANDS[k][2]};"
    if party():
        return flat + f"--c:{ORNAMENTS[k][0]};--num:{ORNAMENTS[k][4]};--art:var(--art{k})"
    return flat + f"--c:{BANDS[k][2]}"


def homes():
    """섞지 않을 때 공이 쌓이는 자리 (왼쪽, 위). 맨 아랫줄부터 채운다"""
    spots = []
    for row, count in enumerate([11, 12, 11, 12]):
        left = (DOME_W - count * BALL) / 2
        spots += [(left + i * BALL, DOME_H - BALL - 6 - row * 28) for i in range(count)]
    return spots


def somewhere():
    """섞는 동안 공이 지나갈 통 안의 아무 자리"""
    angle, r = random.uniform(0, 2 * math.pi), math.sqrt(random.random())
    half_w, half_h = (DOME_W - BALL) / 2, (DOME_H - BALL) / 2
    return half_w + (half_w - 24) * r * math.cos(angle), half_h + 14 + (half_h - 26) * r * math.sin(angle)


def sack_homes():
    """자루 안에서 공이 놓이는 자리. 입구에 수북이 보이는 자리부터 채우고, 나머지는 자루 속에 숨는다"""
    return [(230 - count * 15 + i * 30 - 1, top) for top, count in
            [(108, 3), (123, 4), (139, 5), (155, 6), (225, 7), (250, 7), (275, 7), (300, 6)] for i in range(count)]


def hop():
    """섞는 동안 공이 지나갈 자리: 자루 속에 있거나, 입구 위로 톡 튀어 오른다"""
    if random.random() < .45:
        return random.uniform(145, 283), random.uniform(70, 135)          # 산타 얼굴을 가리지 않는 높이까지만
    return random.uniform(135, 293), random.uniform(215, 310)


def globe_homes():
    """실제 추첨기: 둥근 통 바닥에 공이 쌓이는 자리"""
    spots, row = [], 0
    while len(spots) < TOTAL:
        down = 148 - row * 24
        half = math.sqrt(152 ** 2 - down ** 2) - BALL / 2 + 6
        count = max(1, int(2 * half / BALL) + (row % 2))
        spots += [(230 + (i - (count - 1) / 2) * BALL - BALL / 2, 320 + down - BALL / 2) for i in range(count)]
        row += 1
    return spots


def machine_html(pile, fresh, hint, lead):
    """실제 추첨기. lead가 있으면 진열대가 먼저 내려간다. 아직 아무것도 뽑지 않았으면 공이 진열대에 번호순으로 놓여 있다"""
    last_out = lead + (len(fresh) - 1) * CYCLE + MIX
    waiting = len(pile) == TOTAL and not fresh
    shelf = {n: (100 + (n - 1) % 9 * 29, 246 + (n - 1) // 9 * 29) for n in range(1, TOTAL + 1)}
    balls = []
    for n, (left, top) in zip(pile, globe_homes()):
        style, cls, moves = f"left:{left:.0f}px;top:{top:.0f}px;{paint(n)}", "lotto mini", []
        if waiting or lead:
            style += f";--rx:{shelf[n][0] - left:.0f}px;--ry:{shelf[n][1] - top:.0f}px"
        if waiting:
            style += ";transform:translate(var(--rx),var(--ry))"
        if lead:
            moves.append(f"pour {lead}s ease-in both")
        if fresh:
            for k in range(1, 5):
                angle, r = random.uniform(0, 2 * math.pi), 138 * math.sqrt(random.random())
                style += f";--x{k}:{216 + r * math.cos(angle) - left:.0f}px;--y{k}:{306 + r * math.sin(angle) - top:.0f}px"
            start = lead + fresh.index(n) * CYCLE if n in fresh else None
            until = (last_out if start is None else start + MIX) - lead
            laps = max(1, round(until / 1.2))
            moves.append(f"roam {until / laps:.3f}s linear {lead}s {laps}")
            if start is not None:
                cls += " out"
                style += f";--tx:{216 - left:.1f}px;--ly:{150 - top:.1f}px;--uy:{88 - top:.1f}px;--ty:{32 - top:.1f}px"
                moves += [f"exit {RISE}s ease-in-out {start + MIX:.2f}s forwards", f"leave {LEAVE}s ease-in {start + MIX + RISE + HOLD:.2f}s forwards"]
            style += f";animation:{', '.join(moves)}"
        balls.append(f'<span class="{cls}" style="{style}"><b>{n}</b></span>')
    tray = '<div class="tray"></div>' if waiting else '<div class="tray gone"></div>' if lead else ""
    lid = f' style="animation:lid {CYCLE:.2f}s linear {lead}s {len(fresh)}"' if fresh else ""
    wind = "".join(f'<i style="left:{x}px;animation-delay:{d}s"></i>' for x, d in ((168, 0), (196, .2), (228, .1), (258, .3), (286, .15)))
    wind = f'<div class="wind" style="animation-duration:{last_out:.2f}s;animation-timing-function:steps(1, start)">{wind}</div>' if fresh else ""
    legend = "".join(f'<span><i style="{paint(end)}"></i>{name}</span>' for end, name, _ in BANDS)
    return (f'<div class="stage"><div class="hint">{hint}</div><div class="dome"><div class="base"></div><div class="pipe"></div><div class="globe"></div>{tray}{wind}'
            f'{"".join(balls)}<div class="glass"></div><div class="lid"{lid}></div></div><div class="legend">{legend}</div></div>')


def stage_html(pile, fresh, hint, lead):
    """추첨 통. pile은 통 안의 공, fresh는 그중 이번에 차례로 뽑혀 나올 공 (없으면 멈춘 그림)"""
    if not party():
        return machine_html(pile, fresh, hint, lead)
    last_out = (len(fresh) - 1) * CYCLE + MIX           # 마지막 공이 나올 때까지 계속 섞는다
    balls = []
    spots = dict(zip(pile, homes()))
    if party():                                         # 뽑힐 공은 산타의 손이 닿는 자리에서 기다리고, 입구는 남은 공으로 빈틈없이 채운다
        spots = dict(zip([n for n in pile if n not in fresh], sack_homes())) | {n: GRAB for n in fresh}
    for n in pile:
        left, top = spots[n]
        style, cls, number = f"left:{left:.0f}px;top:{top:.0f}px;{paint(n)}", "lotto mini", ""
        if fresh:
            for k in range(1, 5):
                x, y = hop() if party() else somewhere()
                style += f";--x{k}:{x - left:.0f}px;--y{k}:{y - top:.0f}px"
            start = fresh.index(n) * CYCLE if n in fresh else None
            until = last_out if start is None else start + MIX
            laps = max(1, round(until / 1.2))
            # 산타가 꺼낼 공은 튀지 않고 자루 속에서 기다린다 (먼저 나온 공의 번호를 가리지 않게)
            moves = [] if party() and start is not None else [f"roam {until / laps:.3f}s linear {laps}"]
            if start is not None:
                cls = "lotto mini out"
                flip = start + MIX + RISE + SHOW
                half = flip + FLIP / 2                  # 반쯤 뒤집혀 옆면만 보일 때 번호를 켠다
                rise = f"lift {PLACE}s linear" if party() else f"rise {RISE}s ease-out"
                moves += [f"{rise} {start + MIX:.2f}s forwards",
                          f"flip1 {FLIP / 2:.2f}s ease-in {flip:.2f}s forwards",
                          f"flip2 {FLIP / 2:.2f}s ease-out {half:.2f}s forwards",
                          f"leave {LEAVE}s ease-in {flip + FLIP + HOLD:.2f}s forwards"]
                x, y = LANDED if party() else ((DOME_W - BALL) / 2, -20 - BALL / 2)
                style += f";--tx:{x - left:.1f}px;--ty:{y - top:.1f}px"
                number = f'<b class="num" style="animation:appear .01s linear {half:.2f}s forwards">{n}</b>'
            style += f";animation:{', '.join(moves)}"
        balls.append(f'<span class="{cls}" style="{style}">{number}</span>')
    legend = "".join(f'<span><i style="{paint(end)}"></i>{name}</span>' for end, name, _ in BANDS)
    if party():
        shake = f' style="animation:wobble .32s linear {round(last_out / .32)}"' if fresh else ""     # 섞는 동안 들썩인다
        land = "land" if len(pile) == TOTAL and not fresh else ""                                      # 새 게임일 때만
        beat = f"{CYCLE:.2f}s linear {len(fresh)}"
        dent = f' style="animation:dent {beat}"' if fresh else ""
        snow = f'<div class="drift"></div><div class="bank{" new" if land else ""}"></div>' + (puff_html("drop", 215, 70, "burst .9s linear .48s") if land else "")
        if fresh:
            snow += puff_html("", 85, 46, f"puff {beat}")
        sign, board = None, ""
        if len(pile) - len(fresh) == TOTAL - PICKS - 1:                       # 다 뽑았으면 팻말을 든다
            sign = len(fresh) * CYCLE + SIGN_AT if fresh else 0
            board = '<div class="sign"' + (f' style="animation:sign .6s ease-out {sign:.2f}s both"' if sign else "") + "></div>"
            if sign:                                                          # 안내 글도 그때 바뀐다
                hint = f'<span style="animation:reveal .3s linear {sign:.2f}s reverse both">{hint}</span><span style="animation:reveal .4s linear {sign + .3:.2f}s both">{SIGN_HINT}</span>'
        arm = arm_html("left", sign=sign) + arm_html("right", len(fresh), sign)
        return (f'<div class="stage"><div class="hint">{hint}</div><div class="dome"><div class="santa"></div><div class="dent"{dent}></div>'
                f'<div class="{land}"><div class="sack back"{shake}></div>{"".join(balls)}</div>{arm}'
                f'<div class="{land}" style="z-index:3"><div class="sack front"{shake}><i class="nose"></i></div></div>{board}{snow}'
                f'</div><div class="legend">{legend}</div></div>')


def tray_html(shown, fresh, lead):
    """뽑힌 순서대로 놓는 칸. 이번에 뽑힌 공은 통에서 떠난 다음에 떨어진다"""
    slots = []
    for i in range(PICKS + 1):
        ball = ""
        if i < len(shown):
            n = shown[i]
            late = (f"pending\" style=\"animation-delay:{lead + (fresh.index(n) + 1) * CYCLE:.2f}s;" if n in fresh
                    else "\" style=\"")
            ball = f'<span class="lotto {"bonus " if i == PICKS else ""}{late}{paint(n)}"><b>{n}</b></span>'
        slots.append(('<span class="plus">+</span>' if i == PICKS else "") + f'<span class="slot">{ball or ("" if CLASSIC else "?")}</span>')
    return f'<div class="row">{"".join(slots)}</div>'


def final_html(order, at):
    """작은 번호부터 늘어놓은 결과. at초에 나타난다 (0이면 바로)"""
    balls = [f'<span class="lotto{" bonus" if i == PICKS else ""}" style="{paint(n)}"><b>{n}</b></span>' for i, n in enumerate(order)]
    row = "".join(b for _, b in sorted(zip(order[:PICKS], balls)))
    late = f' late" style="animation-delay:{at:.2f}s' if at else ""
    return (f'<div class="final{late}"><h3>{"🎁 산타가 뽑은 번호" if party() else "🎉 가상 당첨번호"}</h3>'
            f'<div class="row">{row}<span class="plus">+</span>{balls[PICKS]}</div></div>')


def confetti_html(at, count=70):
    """at초에 꽃가루를 화면 위에서 쏟는다"""
    pieces = [f'<i style="left:{random.uniform(0, 100):.1f}%;background:{random.choice(BANDS)[2]};'
              f'animation-delay:{at + random.uniform(0, .7):.2f}s;animation-duration:{random.uniform(1.8, 3):.2f}s;'
              f'--sway:{random.randint(-120, 120)}px;--spin:{random.randint(360, 1080)}deg"></i>' for _ in range(count)]
    return f'<div class="confetti">{"".join(pieces)}</div>'


def song_json():
    """캐럴 악보. 캐럴은 파티 화면에서만 나온다"""
    return json.dumps([dict(zip(("name", "notes", "total"), (song["name"], *carol_notes(song)))) for song in CAROLS] if party() else [], ensure_ascii=False)


def sound_html(indexes, last, lead):
    """indexes번째 공들이 차례로 뽑히는 소리. 비어 있으면 울리던 소리를 멈추기만 한다"""
    times = {"lead": lead, "mix": MIX, "cycle": CYCLE, "number": MIX + RISE + SHOW + FLIP / 2,
             "land": MIX + PLACE - .2 if party() else 0, "pats": [MIX + 1.98, MIX + 2.3]}          # 공이 눈에 닿는 때. 눈밭은 파티 화면에만 있다
    code = (SOUND.replace("__BALLS__", json.dumps(indexes)).replace("__TIMES__", json.dumps(times))
            .replace("__LAST__", json.dumps(last)).replace("__WAIT__", json.dumps(party())).replace("__SONG__", song_json()))
    return f"<!-- {uuid.uuid4()} -->" + code      # 매번 다른 표시를 넣어야 다시 울린다


def fir():
    """트리 그림 조각들. 물결 모양 층을 아래부터 겹치고, 한 층 걸러 눈을 얹는다. 눈 더미(heap)는 위로 자라도록 따로 그린다"""
    X = 455                                                                   # 트리 가운데. 910 x 1088 크기로 그린 다음 줄인다

    def wave(left, right, y, sag, count, deep, back=False):
        """가운데가 처진 물결. 둥근 자락 count개가 이어진다"""
        spots = [(left + (right - left) * k / count, y + sag * (1 - (2 * k / count - 1) ** 2)) for k in range(count + 1)]
        if back:
            spots.reverse()
        return "".join(f"C{a + (c - a) * .12:.0f} {b + deep:.0f} {a + (c - a) * .88:.0f} {d + deep:.0f} {c:.0f} {d:.0f}" for (a, b), (c, d) in zip(spots, spots[1:]))

    def layer(top, narrow, y, wide, sag, count, deep):
        """층 하나의 모양: 위는 좁고, 양 끝은 둥글고, 아래는 물결"""
        l, r = X - wide, X + wide
        return (f"M{X - narrow} {top}C{X - narrow - (wide - narrow) * .35:.0f} {top + (y - top) * .55:.0f} {l + 34} {y - 34} {l + 6} {y - 14}Q{l - 8} {y - 2} {l + 8} {y + 6}"
                + wave(l + 8, r - 8, y + 6, sag, count, deep)
                + f"Q{r + 8} {y - 2} {r - 6} {y - 14}C{r - 34} {y - 34} {X + narrow + (wide - narrow) * .35:.0f} {top + (y - top) * .55:.0f} {X + narrow} {top}Z")

    def ripple(left, right, y, sag, count, deep):
        """뾰족한 곳 없이 오르내리는 물결"""
        at = lambda u: (left + (right - left) * u, y + sag * (1 - (2 * u - 1) ** 2) + deep * (1 - math.cos(2 * math.pi * count * u)) / 2)
        return "L" + " ".join(f"{x:.0f} {v:.0f}" for x, v in (at(k / 72) for k in range(73)))

    def snow(y, wide, sag, count):
        """층에 얹힌 눈: 위는 완만하고 아래는 물결치며 흘러내린다"""
        l, r = X - wide, X + wide
        return (f"M{l + 46} {y - 50}C{l + 30} {y - 34} {l + 14} {y - 20} {l + 3} {y - 4}Q{l - 6} {y + 14} {l + 16} {y + 14}" + ripple(l + 16, r - 16, y + 10, sag, count, 27)
                + f"Q{r + 6} {y + 14} {r - 3} {y - 4}C{r - 14} {y - 20} {r - 30} {y - 34} {r - 46} {y - 50}Q{r - 74} {y - 54} {r - 96} {y - 14}Q{X} {y + sag * 1.6:.0f} {l + 96} {y - 14}Q{l + 74} {y - 54} {l + 46} {y - 50}Z")

    # (위 높이, 위 반너비, 아래 높이, 아래 반너비, 처짐, 자락 수, 자락 깊이, 밝은 색, 어두운 색, 눈: 높이·반너비·처짐·물결 수)
    LAYERS = [(760, 200, 905, 344, 34, 7, 36, "#3F8A55", "#276245", None), (660, 170, 832, 282, 30, 6, 34, "#44915A", "#2A6847", (806, 306, 36, 5)),
              (560, 130, 716, 272, 26, 6, 34, "#48965C", "#2D6E4A", None), (462, 104, 624, 210, 24, 5, 32, "#4F9D60", "#30744D", (600, 232, 30, 4)),
              (365, 78, 522, 196, 22, 5, 30, "#58A565", "#357B51", None), (270, 52, 424, 163, 20, 4, 30, "#68B06C", "#3C8455", (390, 153, 22, 3)),
              (150, 8, 302, 114, 14, 4, 26, "#7DBD74", "#46905B", None)]
    defs = body = ""
    parts = []                                                                # [(이름, 그림)]. 아래 것부터 겹친다
    picture = lambda name, inside: parts.append((name, svg_url(720, 860, f'<defs>{defs}<linearGradient id="t" x1="0" x2="1"><stop offset="0" stop-color="#91603C"/><stop offset=".62" stop-color="#80502F"/><stop offset=".63" stop-color="#6B4126"/><stop offset="1" stop-color="#5F3820"/></linearGradient></defs><g transform="scale(.791)">{inside}</g>')))
    body = """<ellipse cx="455" cy="1024" rx="238" ry="26" fill="#C2D5E6"/><path d="M408 920 H502 L512 1018 Q455 1030 398 1018Z" fill="url(#t)"/><path d="M405 948 Q455 990 505 948 V930 H405Z" fill="#3A2010" opacity=".4"/>
<path d="M357 1024 Q376 1012 402 1017 Q424 1008 446 1022 Q470 1016 490 1012 Q520 1016 555 1024 Q520 1034 455 1034 Q390 1034 357 1024Z" fill="#F6FAFD"/>"""
    for k, (*shape, light, dark, white) in enumerate(LAYERS):
        path = layer(*shape)
        defs += (f'<linearGradient id="g{k}" x1=".1" x2=".95" y1="0" y2=".5"><stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{dark}"/></linearGradient><clipPath id="c{k}"><path d="{path}"/></clipPath>')
        body += f'<path d="{path}" fill="url(#g{k})"/>'
        if k + 1 < len(LAYERS):                                               # 바로 위층이 드리우는 그늘
            body += f'<g clip-path="url(#c{k})"><path d="{layer(*LAYERS[k + 1][:7])}" transform="translate(0 {30 if LAYERS[k + 1][-1] else 24})" fill="#143F30" opacity=".42"/></g>'
        if white:                                                             # 눈: 아래 가장자리는 푸른 그늘
            path = snow(*white)
            defs += f'<clipPath id="w{k}"><path d="{path}"/></clipPath>'
            body += (f'<g clip-path="url(#c{k})"><path d="{path}" transform="translate(0 15)" fill="#143F30" opacity=".35"/></g><path d="{path}" fill="#BFD4E8"/>'
                     f'<g clip-path="url(#w{k})"><path d="{path}" transform="translate(-3 -11)" fill="#F3F8FC"/><path d="{path}" transform="translate(-12 -26)" fill="#fff" opacity=".7"/></g>')
            picture("fir", body)
            picture("heap", f'<g clip-path="url(#w{k})"><path d="{path}" transform="translate(-3 -11)" fill="#F3F8FC"/><path d="{path}" transform="translate(-12 -26)" fill="#fff" opacity=".7"/></g>')
            defs = body = ""
    cap = "M455 146C436 164 420 186 410 206Q408 216 420 213Q430 208 438 214Q448 226 458 217Q466 206 474 214Q484 224 492 214Q502 218 500 206C490 186 474 164 455 146Z"      # 꼭대기 눈
    marks = "".join(spark(x, y, r) for x, y, r in ((432, 230, 9), (379, 355, 10), (614, 566, 9), (349, 677, 13), (197, 861, 8), (599, 885, 13), (620, 796, 10)))
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="4.5"/>' for x, y in ((481, 225), (300, 565), (489, 481), (373, 791), (707, 861), (393, 903), (536, 590), (420, 455)))
    flakes = "".join(flake(x, y, 13) for x, y in ((530, 357), (557, 680), (285, 794), (298, 885)))
    picture("fir", f"""{body}<path d="M372 290 C380 262 398 240 420 232 C424 250 404 280 380 292Z" fill="#fff" opacity=".16"/><path d="{cap}" fill="#C9DAEA"/><path d="M455 146C438 164 424 184 415 202Q428 198 440 204Q450 214 460 205Q468 196 477 203Q484 206 484 196C478 178 468 160 455 146Z" fill="#fff"/>
<g fill="#FBE9A8" opacity=".9">{marks}</g><g fill="#DDEFE2" opacity=".75">{dots}</g><g fill="none" stroke="#DDEFE2" stroke-width="2" stroke-linecap="round" opacity=".85">{flakes}</g>""")
    return parts


# 뽑은 공으로 꾸미는 트리. 그림(SVG), 움직임, 소리, 저장이 모두 이 안에 있다
HANGERS = [(360, 232), (290, 348), (430, 348), (212, 496), (360, 452), (508, 496), (360, 590)]      # 공을 거는 자리(고리 끝). 마지막은 보너스
# 꼬마전구: (켜진 색, 가운데 밝은 색, 꺼진 색). 색깔 핸드벨처럼 도레미파솔라시 순서이고, 차례로 돌아가며 단다
BULBS = [("#FF4040", "#FFC0B8", "#A82430"), ("#FF8A2B", "#FFDDB8", "#B5581A"), ("#FFD91F", "#FFF6B0", "#B08A1E"), ("#37DB5F", "#CBFFD3", "#1B8A40"),
         ("#35D3FF", "#D2F6FF", "#1C7FA0"), ("#4A6CFF", "#CAD5FF", "#2A3FA6"), ("#BE5BFF", "#EBD0FF", "#6E2CA0")]
TREE = """<!DOCTYPE html><meta charset="utf-8">
<style>
html { overflow: hidden; } body { margin: 0; font-family: "Pretendard", "Noto Sans KR", "Malgun Gothic", sans-serif; position: relative; }
#scene { display: block; width: 100%; height: auto; border-radius: 16px; }
.buttons { position: absolute; top: 12px; right: 12px; display: flex; flex-direction: column; align-items: stretch; gap: 8px; }
button { font: inherit; font-weight: 800; font-size: 13.5px; min-height: 40px; padding: 0 13px; border-radius: 16px; border: 1.5px dashed #6C757D; background: rgba(255,255,255,.9); color: #1B262C; cursor: pointer; }
button:hover { background: #fff; } button:active { transform: translateY(2px); } button:focus-visible { outline: 3px solid #F4D35E; outline-offset: 2px; }
@media (max-width: 420px) { .buttons { top: 8px; right: 8px; } button { font-size: 12px; padding: 0 9px; } }
</style>
<svg id="scene" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 860" role="img" aria-label="뽑은 번호 오너먼트로 꾸민 크리스마스트리: __NUMBERS__">
<style>
.snow { animation: snow linear infinite; } @keyframes snow { from { transform: translateY(-860px); } to { transform: translateY(0); } }
.orn { opacity: 0; } .orn.on { opacity: 1; }
.orn.on .swing { transform-origin: 0 0; animation: swing 2.2s ease-out; }                     /* 고리 끝을 축으로 흔들리다 멈춘다 */
@keyframes swing { 0% { transform: rotate(20deg) scale(.5); } 12% { transform: rotate(-17deg) scale(1.06); } 28% { transform: rotate(13deg); } 45% { transform: rotate(-9deg); }
                   62% { transform: rotate(5deg); } 80% { transform: rotate(-2.5deg); } 100% { transform: none; } }
.burst { opacity: 0; } .orn.on .burst { transform-origin: 0 69px; animation: burst .9s ease-out; }
@keyframes burst { 0% { opacity: 0; transform: scale(.5); } 35% { opacity: 1; transform: scale(1); } 100% { opacity: 0; transform: scale(1.3); } }
.shine { opacity: 0; } .orn.on .shine { animation: shine 3s ease-in-out infinite; } @keyframes shine { 0%, 70%, 100% { opacity: 0; } 85% { opacity: 1; } }
.halo, .bulb { opacity: 0; } .dim { opacity: .5; transition: opacity .5s; }
.lit .halo { opacity: 1; animation: glow 1.8s ease-in-out infinite alternate; } .lit .dim { opacity: 0; } .lit .bulb { opacity: 1; animation: bulb 1.4s ease-in-out infinite alternate; }
.lit g:nth-child(odd) > .bulb { animation-delay: -1.4s; } @keyframes glow { from { opacity: .65; } to { opacity: 1; } } @keyframes bulb { from { opacity: .72; } to { opacity: 1; } }
#tree.dance .bulb { animation: none; opacity: var(--b); }                                         /* 캐럴이 나오면 음악에 맞춰 켜진다 */
@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
</style>
<defs>
<linearGradient id="sky" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#101F3D"/><stop offset=".65" stop-color="#1D3F63"/><stop offset="1" stop-color="#2C5C74"/></linearGradient>
<radialGradient id="halo"><stop offset="0" stop-color="#FFF3B0" stop-opacity=".95"/><stop offset=".35" stop-color="#FFD95E" stop-opacity=".45"/><stop offset="1" stop-color="#FFD95E" stop-opacity="0"/></radialGradient>
<radialGradient id="plate" cx=".38" cy=".3" r=".8"><stop offset="0" stop-color="#fff"/><stop offset=".65" stop-color="#FFF8E8"/><stop offset="1" stop-color="#E9D9B4"/></radialGradient>
<radialGradient id="shade"><stop offset=".55" stop-color="#143F30" stop-opacity=".45"/><stop offset="1" stop-color="#02140B" stop-opacity="0"/></radialGradient>
__GLASS__
</defs>
<rect width="720" height="860" fill="url(#sky)"/>
<g fill="#fff" opacity=".75">__SNOW__</g>
__SKY__
<path class="ground" data-rise="20" d="M0 772 C150 728 280 748 400 760 S620 742 720 766 V900 H0Z" fill="#C9DDEB"/><path class="ground" data-rise="13" d="M0 800 C170 764 300 786 430 794 S640 776 720 798 V900 H0Z" fill="#F6FAFD"/>
<g id="tree">
__FIR__
<g id="drift" transform="translate(360 818) scale(1 0)"><path d="M-172 4 C-140 2 -124 -13 -92 -14 C-66 -15 -52 -28 -22 -28 C2 -28 14 -21 36 -23 C64 -26 82 -12 104 -11 C132 -9 146 3 176 4 Q0 14 -172 4Z" fill="#DCE8F2"/><path d="M-172 5 C-136 2 -118 -9 -90 -10 C-66 -11 -50 -23 -22 -23 C2 -23 14 -16 36 -18 C62 -21 80 -8 102 -7 C128 -5 142 3 176 5 Q0 26 -172 5Z" fill="#fff"/></g>
<g id="powder" fill="#fff"></g>
<g fill="none" stroke-linecap="round"><g stroke="#15181C" stroke-width="3">__WIRES__</g><g stroke="#fff" stroke-width=".9" opacity=".28" transform="translate(0 -.8)">__WIRES__</g></g>
<g>__BULBS__</g>
<circle class="halo" cx="360" cy="86" r="124" fill="url(#halo)"/>
__STAR__
</g>
__BALLS__
</svg>
<div class="buttons"><button id="again">↻ 다시 추첨</button><button id="save">📸 캡처·공유</button></div>
<script>
(function () {
__SYNTH__
__CAROL__
  const scene = document.getElementById("scene"), balls = [...scene.querySelectorAll(".orn")];
  window.addEventListener("resize", () => { window.frameElement.style.height = Math.ceil(scene.getBoundingClientRect().bottom) + "px"; });      // 창 너비가 바뀌면 높이도 맞춘다
  const START = 0.6, GAP = 0.3;                                             // 첫 공을 걸 때까지, 공 사이 간격 (초)

  // ---- 소리: 울릴 때마다 위의 효과음 토글을 본다
  if (soundOn()) { crunch(ctx.currentTime + .02, .3, .3); bell(783.99, ctx.currentTime + .36, .12); }      // 눈을 밟고 들어와 종 하나
  const NOTES = [523.25, 587.33, 659.25, 783.99, 880, 1046.5, 1174.66];     // 도 레 미 솔 라 높은도, 보너스는 높은레

  [...NOTES, 1318.5, 1568].forEach((f, k) => setTimeout(() => comb(f), 40 + k * 50));                 // 음을 미리 만들어 두어 걸리는 순간에 늦지 않게 한다
  balls.forEach((ball, i) => setTimeout(() => {
    ball.classList.add("on");
    if (soundOn()) { bell(NOTES[i], ctx.currentTime + .005, .16); sparkle(ctx.currentTime + .1); }       // 딸랑 + 별가루가 퍼질 때 반짝
  }, (START + i * GAP) * 1000));
  setTimeout(() => {                                                        // 다 걸면 별과 전구를 켠다
    document.getElementById("tree").classList.add("lit");
    if (soundOn()) { chimes([523.25, 659.25, 783.99, 1046.5, 1318.5, 1568], ctx.currentTime + .005, .15); sparkle(ctx.currentTime + .55, 5); }
    if (SONGS.length) setTimeout(wait, 2600);                                // 차임이 잦아들면 캐럴을 이어 튼다
  }, (START + balls.length * GAP + .35) * 1000);

  // ---- 꼬마전구: 도레미마다 색이 정해져 있다. 음이 울리면 그 색이 켜졌다가 천천히 사그라든다
  const tree = document.getElementById("tree"), COLORS = __COLORS__, light = Array(COLORS).fill(1), aim = Array(COLORS).fill(0), notes = [];
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
    let last = -9, before = 0;
    onNote = (when, power, step) => notes.push([when, power > .55 ? 1 : 0, step % COLORS]);          // 가락에만 켠다. 반주까지 켜면 정신없다
    (function frame(ms) {
      const heard = ctx.currentTime - (ctx.outputLatency || 0), gone = Math.min(.1, (ms - before) / 1000 || 0); before = ms;     // 스피커로 나오는 때에 맞춘다
      while (notes.length && notes[0][0] <= heard) { const [when, level, c] = notes.shift(); last = when; aim[c] = Math.max(aim[c], level); }
      const playing = open && ctx.state === "running" && heard - last < 4.5;                           // 음악이 멈추면 평소처럼 은은하게 반짝인다
      tree.classList.toggle("dance", playing);
      for (let c = 0; c < COLORS; c++) {
        light[c] += (aim[c] - light[c]) * (1 - Math.exp(-gone / (aim[c] > light[c] ? .025 : .12))); aim[c] *= Math.exp(-gone / .75);
        if (playing) tree.style.setProperty("--b" + c, (.34 + .66 * light[c]).toFixed(3));        // 꺼진 전구도 조금 밝게 남긴다
      }
      requestAnimationFrame(frame);
    })(performance.now());
    // 바람결: 몇 초에 한 번, 오너먼트 하나가 아주 살짝 흔들리다 멈춘다
    let still = -1;
    (function breeze() {
      setTimeout(() => {
        let i; do i = Math.floor(Math.random() * balls.length); while (i === still); still = i;                 // 같은 공이 잇따라 흔들리지 않는다
        const tilt = between(1.4, 2.6) * (Math.random() < .5 ? -1 : 1);
        if (!W.document.hidden) balls[i].querySelector(".swing").animate([0, 1, -.72, .46, -.26, .1, 0].map(k => ({ transform: `rotate(${(tilt * k).toFixed(2)}deg)`, easing: "ease-in-out" })), 4200);
        breeze();
      }, between(6000, 12000));
    })();
  }

  // ---- 쌓이는 눈: 바닥은 천천히 높아지고, 가지의 눈은 두툼해지다가 무거워지면 스르르 떨어지고 다시 쌓인다
  const heaps = [...scene.querySelectorAll(".heap")].map((el, k) => ({ el, full: [105, 80, 62][k], level: 0, falls: false, y: [645, 482, 318][k], wide: [230, 170, 110][k] }));      // full: 가득 쌓일 때까지 (초)
  const grounds = [...scene.querySelectorAll(".ground")], drift = document.getElementById("drift"), powder = document.getElementById("powder"), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let depth = 0;
  function puff({ y, wide }) {                                              // 떨어지며 흩날리는 눈가루
    for (let i = 0; i < 22; i++) {
      const side = between(-1, 1), dot = document.createElementNS("http://www.w3.org/2000/svg", "circle"), x = 360 + side * wide, top = y + between(-14, 8) - Math.abs(side) * 6;
      dot.setAttribute("cx", x); dot.setAttribute("cy", top); dot.setAttribute("r", between(1.4, 4.2)); dot.setAttribute("opacity", 0); powder.append(dot);
      dot.animate([{ opacity: 0, transform: "none" }, { opacity: .95, transform: `translate(${between(-3, 3)}px, 10px)`, offset: .15 }, { opacity: 0, transform: `translate(${between(-16, 16)}px, ${between(60, 120)}px)` }],
                  { duration: between(1300, 2300), delay: between(0, 700), easing: "ease-in" }).onfinish = () => dot.remove();
    }
  }
  setInterval(() => {
    if (W.document.hidden) return;                                          // 다른 창을 보는 동안에는 멈춘다
    depth = Math.min(1, depth + .1 / 120);
    grounds.forEach(el => el.setAttribute("transform", `translate(0 ${(-el.dataset.rise * depth).toFixed(2)})`));
    drift.setAttribute("transform", `translate(360 818) scale(${(.72 + .28 * depth).toFixed(3)} ${Math.sqrt(depth).toFixed(3)})`);
    for (const heap of heaps) {
      if (heap.falls) { heap.level -= .1 / 1.4; if (heap.level <= .15) heap.falls = false; }
      else if ((heap.level += .1 / heap.full) >= 1) { heap.level = 1; if (!calm) { heap.falls = true; puff(heap); } }
      [...heap.el.children].forEach((el, k) => el.setAttribute("transform", `translate(0 ${(-13 * heap.level * (k + 1) / 4).toFixed(2)})`));      // 네 겹을 조금씩 어긋나게 올려 빈틈이 없다
    }
  }, 100);

  // ---- 버튼
  document.getElementById("again").onclick = () => W.document.querySelector(".st-key-tree_again button").click();
  document.getElementById("save").onclick = () => {                         // 지금 걸린 만큼 그대로 PNG로 저장한다
    const copy = scene.cloneNode(true), still = document.createElementNS("http://www.w3.org/2000/svg", "style");
    copy.querySelector("#tree").classList.remove("dance");                    // 그림에는 전구를 모두 켜 둔다
    still.textContent = "* { animation: none !important; }";
    copy.append(still); copy.setAttribute("width", 1440); copy.setAttribute("height", 1720);
    const url = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(copy)], { type: "image/svg+xml" })), image = new Image();
    image.onload = () => {
      const canvas = document.createElement("canvas"); canvas.width = 1440; canvas.height = 1720;
      canvas.getContext("2d").drawImage(image, 0, 0, 1440, 1720); URL.revokeObjectURL(url);
      canvas.toBlob(async blob => {
        const file = new W.File([blob], "party_tree.png", { type: "image/png" });
        if (W.matchMedia("(pointer: coarse)").matches && W.navigator.canShare && W.navigator.canShare({ files: [file] })) {      // 휴대폰: 공유 창을 연다
          try { return await W.navigator.share({ files: [file] }); } catch (e) { if (e.name === "AbortError") return; }
        }
        const link = document.createElement("a"); link.href = URL.createObjectURL(blob); link.download = "party_tree.png";
        document.body.append(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(link.href), 5000);
      }, "image/png");
    };
    image.src = url;
  };
})();
</script>""".replace("__SYNTH__", SYNTH).replace("__CAROL__", CAROL)


FIR = fir()


def tree_html(order):
    """뽑힌 순서대로 공을 거는 트리. 보너스 공은 마지막에 아래 가운데에 건다"""
    picture = lambda url: url[len('url("'):-len('")')]                       # CSS 배경 주소에서 그림 주소만 꺼낸다
    balls = []
    for i, (n, (x, y)) in enumerate(zip(order, HANGERS)):
        kind = ORNAMENTS[next(k for k, band in enumerate(BANDS) if n <= band[0])]
        glow = '<circle cy="69" r="74" fill="url(#halo)"/>' if i == PICKS else ""
        burst = "".join(spark(round(62 * math.cos(a)), round(69 + 62 * math.sin(a)), 9 + k % 2 * 4) for k, a in enumerate(math.pi * j / 4 for j in range(8)))
        balls.append(f'<g transform="translate({x} {y})"><g class="orn"><path d="M0 4V-17" stroke="#F0CB6E" stroke-width="2.2" stroke-linecap="round"/><g class="swing"><ellipse cx="5" cy="77" rx="50" ry="50" fill="url(#shade)"/>{glow}<image x="-42" y="27" width="84" height="84" href="{picture(ornament(*kind))}"/>'
                     f'<image x="-16" y="0" width="32" height="36.4" href="{picture(CAP)}"/>'
                     f'<circle cy="70.5" r="28" fill="{kind[2]}" opacity=".6"/><circle cy="69" r="26.5" fill="url(#plate)" stroke="{kind[2]}" stroke-width="1.4"/><path d="M-20 61 A22 22 0 0 1 8 47.5 A30 30 0 0 0 -20 61Z" fill="#fff"/>'
                     f'<text y="79" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="29" fill="{kind[4]}">{n}</text>'
                     f'<g class="shine" fill="#fff">{spark(-24, 45, 9)}</g></g><g class="burst" fill="#FFE58A">{burst}</g></g></g>')
    flakes = random.Random(12)                                               # 늘 같은 자리. 같은 그림을 위로 한 번 더 이어 끊기지 않게 내린다
    snow = ""
    for size, seconds in ((1.6, 34), (2.6, 24), (3.8, 17)):
        dots = [(flakes.randint(5, 715), flakes.randint(0, 860)) for _ in range(26)]
        snow += f'<g class="snow" style="animation-duration:{seconds}s">' + "".join(f'<circle cx="{x}" cy="{y + shift}" r="{size}"/>' for x, y in dots for shift in (0, 860)) + "</g>"
    sky = ('<g fill="none" stroke="#DCE8F5" stroke-width="2.2" stroke-linecap="round" opacity=".85">' + "".join(flake(*spot) for spot in ((78, 131, 21), (516, 109, 13), (614, 298, 16), (119, 365, 13), (651, 479, 13)))
           + '</g><g fill="#C9DAEE" opacity=".7">' + "".join(spark(*spot) for spot in ((127, 61, 7), (179, 140, 7), (652, 59, 10), (672, 188, 7), (67, 328, 7), (81, 600, 7))) + "</g>")
    curves = [((307, 192), (360, 226), (410, 188), 4), ((239, 372), (360, 446), (481, 372), 8), ((176, 526), (360, 616), (544, 526), 11), ((115, 684), (360, 786), (605, 684), 14)]
    wires, bulbs, hung = "", "", 0
    for a, b, c, count in curves:                                            # 전선(곡선)을 따라 꼬마전구를 단다
        wires += f'<path d="M{a[0]} {a[1]} Q{b[0]} {b[1]} {c[0]} {c[1]}"/>'
        for k in range(count):
            u = (k + .5) / count
            x, y = ((1 - u) ** 2 * a[j] + 2 * (1 - u) * u * b[j] + u * u * c[j] for j in (0, 1))
            bulbs += f'<g transform="translate({x:.0f} {y:.0f}) rotate({flakes.randint(-9, 9)})"><use href="#off{hung % len(BULBS)}"/><use class="bulb" style="--b:var(--b{hung % len(BULBS)})" href="#on{hung % len(BULBS)}"/></g>'
            hung += 1
    shape = "M0 5 C5 6 8 11 7.6 16.5 C7.2 21.5 4 25 0 25 C-4 25 -7.2 21.5 -7.6 16.5 C-8 11 -5 6 0 5Z"                                       # 불 꺼진 전구와 켜진 전구
    glass = "".join(f'<radialGradient id="cold{k}" cx=".38" cy=".4" r=".75"><stop offset="0" stop-color="{main}"/><stop offset="1" stop-color="{dark}"/></radialGradient>'
                    f'<radialGradient id="glow{k}"><stop offset="0" stop-color="{main}" stop-opacity=".85"/><stop offset=".4" stop-color="{main}" stop-opacity=".34"/><stop offset="1" stop-color="{main}" stop-opacity="0"/></radialGradient>'
                    f'<radialGradient id="warm{k}" cy=".6" r=".62"><stop offset="0" stop-color="#fff"/><stop offset=".3" stop-color="{light}"/><stop offset=".85" stop-color="{main}"/></radialGradient>'
                    f'<g id="off{k}"><path d="{shape}" fill="url(#cold{k})"/><rect x="-4" y="-1" width="8" height="7.5" rx="2" fill="#23272D"/></g>'
                    f'<g id="on{k}"><circle cy="15" r="27" fill="url(#glow{k})"/><path d="{shape}" fill="url(#warm{k})"/></g>' for k, (main, light, dark) in enumerate(BULBS))
    corner = lambda k, d: (360 + d * math.sin(math.pi * k / 5), 90 - d * math.cos(math.pi * k / 5))
    ring = [corner(k, 60 if k % 2 == 0 else 33) for k in range(10)]           # 별의 꼭짓점과 오목한 곳
    toward = lambda a, b, d: (a[0] + (b[0] - a[0]) * d, a[1] + (b[1] - a[1]) * d)
    outline = ""
    for k, tip in enumerate(ring):                                            # 모서리를 둥글린다. 꼭짓점은 더 둥글게
        (x1, y1), (x2, y2) = (toward(tip, ring[(k + step) % 10], .36 if k % 2 == 0 else .22) for step in (-1, 1))
        outline += f'{"L" if k else "M"}{x1:.1f} {y1:.1f}Q{tip[0]:.1f} {tip[1]:.1f} {x2:.1f} {y2:.1f}'
    outline += "Z"
    faces = ""
    for k in range(10):                                                       # 빛은 왼쪽 위에서 온다. 빛을 마주 보는 면일수록 밝다
        (ax, ay), (bx, by) = corner(k, 84 if k % 2 == 0 else 46), corner(k + 1, 46 if k % 2 == 0 else 84)
        facing = ((by - ay) * -.55 + (ax - bx) * -.83) / math.hypot(bx - ax, by - ay)
        low, high, u = ((236, 150, 44), (250, 194, 72), facing + 1) if facing < 0 else ((250, 194, 72), (255, 236, 160), facing)
        faces += f'<path d="M360 90L{ax:.1f} {ay:.1f}L{bx:.1f} {by:.1f}Z" fill="rgb({",".join(str(round(p + (q - p) * u)) for p, q in zip(low, high))})"/>'
    star = (f'<defs><clipPath id="starcut"><path d="{outline}"/></clipPath><filter id="melt" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3"/></filter>'
            '<radialGradient id="round" cx=".38" cy=".32" r=".72"><stop offset="0" stop-color="#FFF9DC" stop-opacity=".55"/><stop offset=".45" stop-color="#FFD873" stop-opacity="0"/><stop offset="1" stop-color="#C46A12" stop-opacity=".55"/></radialGradient></defs>'
            f'<path d="{outline}" fill="#F7BC4A"/><g clip-path="url(#starcut)"><g filter="url(#melt)">{faces}</g><path d="{outline}" fill="url(#round)"/>'      # 면의 경계를 녹이고, 가장자리로 갈수록 둥글게 어두워진다
            f'<path d="{outline}" fill="none" stroke="#FFF6CF" stroke-width="5" opacity=".5" transform="translate(1.5 2)" filter="url(#melt)"/>'
            '<ellipse cx="347" cy="66" rx="5" ry="13" transform="rotate(20 347 66)" fill="#fff" opacity=".7" filter="url(#melt)"/></g>'
            f'<path class="dim" d="{outline}" fill="#6B4A14"/><g class="halo" fill="#FFFDF0">{spark(338, 62, 8)}</g>')
    return (TREE.replace("__NUMBERS__", ", ".join(map(str, order))).replace("__SNOW__", snow).replace("__SKY__", sky).replace("__FIR__", "".join(f'<g class="{name}">' + f'<image width="720" height="860" href="{picture(part)}"/>' * (4 if name == "heap" else 1) + "</g>" for name, part in FIR)).replace("__WIRES__", wires)
            .replace("__GLASS__", glass).replace("__STAR__", star).replace("__BULBS__", bulbs).replace("__BALLS__", "".join(balls)).replace("__SONG__", song_json()).replace("__COLORS__", str(len(BULBS))))


def make_tree():
    st.session_state.lotto["tree"] = True


def new_game():
    """나올 번호를 미리 뽑아 두고, 화면에는 버튼을 누를 때 공개한다"""
    numbers = range(1, TOTAL + 1)
    st.session_state.lotto = {"order": random.sample(numbers, PICKS + 1),       # 마지막이 보너스
                              "pile": random.sample(numbers, TOTAL), "count": 0, "fresh": 0}


def draw(count):
    game = st.session_state.lotto
    count = min(count, PICKS + 1 - game["count"])
    game["count"] += count
    game["fresh"] = count


CLASSIC = ui.yearend() and party()                       # 원래 모습: 금색 칸에 오너먼트가 그대로 놓인다
st.html(STYLE + (PARTY_STYLE if party() else REAL_STYLE) + ("<style>.stage.stage { border: 3px solid #C9A227; border-radius: 16px; }</style>" if CLASSIC else RACK_STYLE))
if "lotto" not in st.session_state:
    new_game()
game = st.session_state.lotto

shown = game["order"][:game["count"]]
fresh = shown[len(shown) - game["fresh"]:]       # 막 뽑은 공만 움직이고, 다시 그릴 때는 멈춘 그림
game["fresh"] = 0
done = len(shown) == PICKS + 1
lead = LEAD if fresh and len(fresh) == len(shown) and not party() else 0      # 첫 추첨이면 진열대부터 내린다
end = lead + len(fresh) * CYCLE                         # 움직임이 다 끝나는 시각

with st.container(key="card"):
    ui.skin_toggle()
    st.title("🎅 산타의 로또 추첨기" if party() else "🎱 가상 로또 추첨기", anchor=False)
    picker()
    notice = "재미로 하는 가상 추첨입니다. 실제 로또 당첨번호와 관계없습니다."
    if party():
        st.caption(notice)
    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    if party():
        song = c1.selectbox("배경음악", [MEDLEY, *(song["name"] for song in CAROLS), NO_MUSIC], key="lotto_song", label_visibility="collapsed", persist_state="session")
        st.html(f'<span class="lotto-song" hidden>{song}</span>')              # 소리를 만드는 스크립트(CAROL)가 읽는다
    else:
        c1.caption(notice)
    sound = c2.toggle("🔊 효과음", value=True, key="lotto_sound", persist_state="session")    # 합친 화면(party_app.py)에서 탭을 옮겨도 남는다

    if game.get("tree") and party():
        with st.container(key="tree"):
            st.iframe(tree_html(game["order"]))
        st.button("다시 추첨하기", key="tree_again", on_click=new_game)      # 가려 둔 버튼. 트리 아래 버튼이 대신 눌러 준다
        st.stop()

    if len(fresh) > 1:
        hint = "남은 공을 차례로 추첨하는 중…"
    elif fresh:
        hint = "보너스 공을 추첨하는 중…" if done else f"{len(shown)}번째 공을 추첨하는 중…"
    elif done:
        hint = SIGN_HINT if party() else "추첨이 끝났습니다!"
    else:
        hint = "다음은 보너스 공입니다!" if len(shown) == PICKS else f"{len(shown) + 1}번째 공을 뽑을 차례입니다!"
    if party() and not shown:
        hint = "산타가 가방을 내려놨어요! 첫 번째 공을 뽑아 볼까요?"
    pile = [n for n in game["pile"] if n not in shown or n in fresh]
    tree_button = lambda: st.button("🎄 트리 만들기 🎄", key="make_tree", type="primary", on_click=make_tree)
    with st.container(key="stagebox"):
        st.html(stage_html(pile, fresh, hint, lead))
        if done and party():
            tree_button()                            # 산타가 든 팻말 위에 겹친다

    with st.container(horizontal=True, horizontal_alignment="center"):
        st.button("새 게임", key="new_game", icon=":material/restart_alt:", on_click=new_game, disabled=not shown)
        st.button("하나 뽑기", key="draw_one", icon=":material/casino:", type="primary",
                  on_click=draw, args=(1,), disabled=done)
        st.button("끝까지 자동 추첨", key="draw_all", icon=":material/fast_forward:",
                  on_click=draw, args=(PICKS + 1,), disabled=done)

    st.html(tray_html(shown, fresh, lead))
    if done:
        st.html(final_html(game["order"], end and end + 0.6))
        if fresh:
            st.html(confetti_html(end + 0.6))
            st.html(f"<style>.st-key-make_tree {{ animation: reveal .3s linear {end + SIGN_AT + .5:.2f}s both; }}</style>")    # 결과가 나온 다음에 보인다
    first = len(shown) - len(fresh)
    st.iframe(sound_html(list(range(first, len(shown))) if sound else [], done, lead), height=1)
