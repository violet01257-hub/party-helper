"""역할 정하기: 사다리를 타거나 공을 뽑는다. 누구나 해 볼 수 있고, 결과를 모임에 저장하는 것은 스태프부터다
그림과 움직임은 router_app.py, 사다리 규칙은 d2_2_router+.py에서 옮겨 왔다"""
import base64
import html
import random
import re
import uuid

import streamlit as st

from ui import here, md

LADDER = "사다리·추첨으로 정하기"
MODES = ["🪜 사다리 타기", "🎰 추첨하기"]
HELPER, JOIN = "도우미", " + "       # 사람이 더 많으면 남는 사람은 도우미, 역할이 더 많으면 한 사람이 둘을 맡는다

COLORS = ["#F87171", "#FBBF24", "#60A5FA", "#F5F5F4", "#A3E635", "#5EEAD4",
          "#C084FC", "#FB923C", "#F472B6", "#94A3B8"]                     # 공 색 (번호 순서대로)
FIXED_COLOR = "#C9A227"                                                  # 고정 역할 공의 색
MIX, RISE = 2.4, 0.7         # 추첨: 통을 흔드는 시간, 뽑힌 공이 통 위로 나오는 시간 (초)
SHOW, FLIP = 1.0, 0.6        # 추첨: 번호 없이 공 색만 보여 주는 시간, 공을 뒤집는 시간 (초)
HOLD, LEAVE = 1.3, 0.5       # 추첨: 뒤집어 나온 번호를 보여 주는 시간, 공이 떠나는 시간 (초)
FLIP_AT = MIX + RISE + SHOW            # 추첨: 뒤집기 시작하는 시각
LEAVE_AT = FLIP_AT + FLIP + HOLD       # 추첨: 공이 떠나기 시작하는 시각
REVEAL = LEAVE_AT + LEAVE              # 추첨: 이름과 역할이 뜨는 시각
WALK = 3.0                   # 사다리: 한 사람이 위에서 아래까지 내려가는 시간 (초)
LAPS = 3                     # 추첨: 흔드는 동안 공이 통 안을 몇 바퀴 돌아다니는가
TRAIL, TRAIL_GAP = 4, 0.035  # 추첨: 공 뒤에 남는 잔상 개수, 잔상끼리 늦게 따라가는 간격 (초)
ROOM = [(30, 112), (70, 70), (120, 48), (172, 52), (222, 80), (240, 128), (202, 166),
        (140, 172), (80, 166), (40, 150), (110, 118), (172, 116)]  # 공이 돌아다닐 수 있는 통 안 자리 (왼쪽, 위)
SPOTS = [(60, 150), (112, 160), (164, 152), (214, 158), (86, 108), (140, 104),
         (192, 110), (114, 60), (166, 64), (36, 104)]                    # 통 안에서 공이 놓이는 자리 (왼쪽, 위)

# 사다리와 추첨 무대의 꾸미기. 바탕은 ui.py가 맡는다
STYLE = """
<style>
.info { display: grid; grid-template-columns: max-content 1fr; gap: .6rem; margin-bottom: .3rem; font-size: 1.4rem; line-height: 1.4; word-break: keep-all; }
.ladder img { width: 100%; height: auto; display: block; }
[data-testid="stElementContainer"]:has(iframe) { position: absolute; width: 1px; height: 1px; overflow: hidden; opacity: 0; pointer-events: none; }  /* 효과음 칸은 숨긴다 */
.mode-ladder { background: var(--bg); border: 2px solid var(--ink); border-radius: 18px; padding: 1rem; text-align: center; }

/* 추첨 무대: 유리 통 안에서 번호 공이 통통 튄다 */
.stage { background: var(--board-bg); border: 3px solid var(--board-border); border-radius: 18px; padding: 1rem 1rem 1.2rem; text-align: center; }
.hint { font-size: 1.25rem; font-weight: 800; color: var(--ink); } .stage .hint { color: var(--board-ink); }
.hint b { color: var(--ink); background: var(--badge); padding: 0 .3em; border-radius: 8px; }
.dome { position: relative; width: 300px; height: 250px; margin: 4rem auto 0;
        border-radius: 150px 150px 46px 46px / 140px 140px 34px 34px;
        background: linear-gradient(90deg, rgba(255,255,255,.15), rgba(255,255,255,.6) 16%, rgba(255,255,255,.12) 36%,
                    rgba(255,255,255,.06) 70%, rgba(255,255,255,.5) 88%, rgba(255,255,255,.15));
        border: 2px solid rgba(255,255,255,.9); box-shadow: inset 0 -18px 30px rgba(110,160,160,.35), 0 12px 0 -4px var(--accent-sub); outline: 2.5px solid var(--ink); }
.dome .hole { position: absolute; left: 100px; top: 10px; width: 100px; height: 22px; border-radius: 50%;
              background: rgba(150,195,195,.55); border: 2px solid rgba(255,255,255,.9); }
.dome .floor { position: absolute; left: 6px; right: 6px; bottom: 4px; height: 56px; border-radius: 50%;
               background: rgba(255,255,255,.3); border: 2px solid rgba(255,255,255,.8); }
@keyframes shake { 0%, 100% { transform: rotate(-2deg); } 50% { transform: rotate(2deg); } }
.mini { position: absolute; width: 48px; height: 48px; border-radius: 50%; z-index: 1;
        display: flex; align-items: center; justify-content: center;
        font-weight: 800; font-size: 22px; color: rgba(30,41,59,.7);
        background: radial-gradient(circle at 32% 28%, rgba(255,255,255,.95) 0 9%, rgba(255,255,255,0) 34%),
                    radial-gradient(circle at 50% 60%, var(--c), color-mix(in srgb, var(--c) 72%, #000) 100%);
        box-shadow: inset 0 -4px 6px rgba(0,0,0,.15), 0 3px 4px rgba(0,0,0,.15);
        animation: bob 1.6s ease-in-out var(--d) infinite alternate; }
@keyframes bob { from { transform: translateY(0); } to { transform: translateY(-8px) rotate(10deg); } }
.mini.ghost { z-index: 0; color: transparent; box-shadow: none; filter: blur(1.5px); }   /* 굴러간 자리에 남는 잔상 */
@keyframes vanish { to { opacity: 0; } }
.dome.mixing .mini.out { z-index: 2; }   /* 흔드는 시간과 구르는 횟수는 stage_html()이 MIX에 맞춰 넣는다 */
@keyframes roam {    /* 통 안의 세 자리를 거쳐 굴러다니다 제자리로 돌아온다 (자리는 공마다 다르다) */
    0% { transform: translate(0, 0) rotate(0); }
    25% { transform: translate(var(--x1), var(--y1)) rotate(160deg); }
    50% { transform: translate(var(--x2), var(--y2)) rotate(320deg); }
    75% { transform: translate(var(--x3), var(--y3)) rotate(480deg); }
    100% { transform: translate(0, 0) rotate(640deg); }
}
/* 뽑힌 공: 통 위로 나와 커지고(rise), 옆으로 돌아 얇아졌다가(flip1) 번호가 있는 면으로 돌아온 뒤(flip2), 떠난다(leave) */
@keyframes rise { to { transform: translate(var(--tx), var(--ty)) perspective(300px) rotateY(0deg) scale(1.8); } }
@keyframes flip1 { from { transform: translate(var(--tx), var(--ty)) perspective(300px) rotateY(0deg) scale(1.8); }
                   to { transform: translate(var(--tx), var(--ty)) perspective(300px) rotateY(90deg) scale(1.8); } }
@keyframes flip2 { from { transform: translate(var(--tx), var(--ty)) perspective(300px) rotateY(-90deg) scale(1.8); }
                   to { transform: translate(var(--tx), var(--ty)) perspective(300px) rotateY(0deg) scale(1.8); } }
@keyframes leave { from { opacity: 1; transform: translate(var(--tx), var(--ty)) scale(1.8); }
                   to { opacity: 0; transform: translate(var(--tx), calc(var(--ty) - 40px)) scale(2); } }
@keyframes appear { to { opacity: 1; } }
.legend { display: flex; flex-wrap: wrap; justify-content: center; gap: .2rem .9rem; margin-top: .9rem; font-size: 1.05rem; font-weight: 700; color: var(--board-ink); }
.legend .dot { display: inline-block; width: .8em; height: .8em; border-radius: 50%; margin-right: .25em; vertical-align: -.05em; background: #CBD5E1; }
.legend .done { opacity: .4; text-decoration: line-through; }
.legend .done .dot { background: var(--c); }
.legend .now { animation: strike .01s linear var(--at) forwards; }
.legend .now .dot { animation: paint .01s linear var(--at) forwards; }
@keyframes strike { to { opacity: .4; text-decoration: line-through; } }
@keyframes paint { to { background: var(--c); } }
.mini .num { opacity: 0; animation: appear .01s linear forwards; }   /* 뽑힌 공의 번호 */
.announce { font-size: 1.5rem; font-weight: 800; color: var(--ink); margin-top: .6rem; min-height: 2.6rem; }

/* 결과 칸: 뽑힌 공이 떨어져 통통 튄다 */
.balls { display: flex; flex-wrap: wrap; gap: .8rem; justify-content: center; margin: .8rem 0 .4rem; }
.ball { width: 104px; height: 104px; border-radius: 50%; display: flex; flex-direction: column; align-items: center; justify-content: center;
        color: #1E293B; font-size: 1.15rem; line-height: 1.15; text-align: center; word-break: keep-all;
        background: radial-gradient(circle at 32% 26%, rgba(255,255,255,.9) 0 10%, rgba(255,255,255,0) 34%),
                    radial-gradient(circle at 50% 60%, var(--c), color-mix(in srgb, var(--c) 72%, #000) 100%);
        border: 2px solid var(--ink); box-shadow: 0 3px 0 var(--ink); }
.ball b { font-size: 1.35rem; }
@keyframes pop { 0% { opacity: 0; transform: scale(.2); } 70% { opacity: 1; transform: scale(1.25); } 100% { opacity: 1; transform: scale(1); } }
@keyframes drop {
    0% { opacity: 0; transform: translateY(-160px) rotate(-540deg) scale(.5); }
    55% { opacity: 1; transform: translateY(12px) rotate(15deg) scale(1.12); }
    75% { transform: translateY(-10px) rotate(-6deg) scale(.97); }
    100% { opacity: 1; transform: none; }
}
@keyframes glow { 0%, 60% { filter: brightness(1.3) drop-shadow(0 0 14px #FFD740); } 100% { filter: none; } }
.pending { opacity: 0; animation: pop .5s ease-out forwards; }
.ball.pending { animation: drop .65s cubic-bezier(.2,.8,.3,1.2) forwards, glow 1s ease-out forwards; }

/* 다 뽑으면 꽃가루가 쏟아진다 */
.confetti { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 999; }
.confetti i { position: absolute; top: -24px; width: 10px; height: 16px; opacity: 0; animation-name: fall; animation-timing-function: linear; animation-fill-mode: forwards; }
@keyframes fall { 0% { opacity: 1; transform: translate(0, 0) rotate(0); } 100% { opacity: 1; transform: translate(var(--sway), 110vh) rotate(var(--spin)); } }
@media (prefers-reduced-motion: reduce) {
    .mini, .dome.mixing, .dome.mixing .mini { animation: none !important; }
    .dome.mixing .mini.out, .mini.ghost { display: none; }
    .pending { animation: none !important; opacity: 1 !important; filter: none !important; }
    .confetti { display: none; }
}
</style>
"""

# 효과음: 소리 파일 없이 브라우저(Web Audio)로 직접 만든다. st.html은 스크립트를 막아서 st.iframe으로 넣는다
SOUND = """<script>
(function () {
  // 버튼을 누른 화면(부모 창)에서 소리를 내야 브라우저가 자동 재생을 막지 않는다. 한 번 만든 것은 계속 쓴다
  const W = window.parent;
  let ctx = W.__lottoAudio;
  if (!ctx) { const AC = W.AudioContext || W.webkitAudioContext; ctx = W.__lottoAudio = new AC(); }
  ctx.resume();
  const t0 = ctx.currentTime + 0.05, MIX = __MIX__, REVEAL = __REVEAL__, K = __K__, LAST = __LAST__, DRUM = __DRUM__;

  function tone(freq, at, dur, type, vol, glideTo) {          // 삑, 딩 같은 음 하나
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, t0 + at);
    if (glideTo) o.frequency.exponentialRampToValueAtTime(glideTo, t0 + at + dur);
    g.gain.setValueAtTime(0.0001, t0 + at);
    g.gain.exponentialRampToValueAtTime(vol, t0 + at + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + at + dur);
    o.connect(g).connect(ctx.destination); o.start(t0 + at); o.stop(t0 + at + dur + 0.05);
  }
  function drum(at, vol) {                                    // 두구두구: 낮게 거른 잡음 한 번
    const len = Math.floor(ctx.sampleRate * 0.06), buf = ctx.createBuffer(1, len, ctx.sampleRate), d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len);
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = buf; f.type = "bandpass"; f.frequency.value = 170; g.gain.value = vol;
    s.connect(f).connect(g).connect(ctx.destination); s.start(t0 + at);
  }

  if (DRUM) {                                                                     // 추첨: 통을 흔든다
    for (let t = 0; t < MIX; t += 0.045) drum(t, 0.6 + 0.9 * t / MIX);            // 점점 커지는 드럼롤
    for (let t = 0; t < MIX; t += 0.05)                                           // 통 안에서 공 부딪치는 소리
      tone(1800 + Math.random() * 1600, t + Math.random() * 0.03, 0.03, "triangle", 0.08);
    tone(320, MIX, 0.3, "sine", 0.2, 900);                                        // 공이 통에서 빠져나온다: 슝
  } else {                                                                        // 사다리: 내려가는 동안 또각또각
    for (let t = 0.05; t < REVEAL - 0.1; t += 0.13) tone(t % 0.26 < 0.13 ? 1100 : 1400, t, 0.05, "triangle", 0.12);
  }
  const notes = [523, 587, 659, 784, 880, 1047, 1175, 1319, 1397, 1568];          // 뽑을수록 음이 올라간다
  const f = notes[(K - 1) % notes.length];
  tone(f, REVEAL, 0.6, "sine", 0.35); tone(f * 2, REVEAL, 0.4, "sine", 0.12);    // 도착: 딩
  if (LAST) [523, 659, 784, 1047].forEach((n, k) =>                              // 마지막이면 빠밤!
    tone(n, REVEAL + 0.35 + k * 0.11, k === 3 ? 0.9 : 0.22, "square", 0.1));
})();
</script>"""


def color(i):
    return COLORS[i % len(COLORS)]


def stage_html(free_members, drawn_order, now, hint):
    """추첨 무대: 유리 통과 그 안의 번호 공. now는 이번에 막 뽑힌 멤버 (없으면 None).
    drawn_order는 이미 뽑힌 멤버 목록 (now 포함)"""
    balls = []
    for i, member in enumerate(free_members):
        if member in drawn_order and member != now:
            continue                                   # 앞서 뽑혀 나간 공은 통에 없다
        left, top = SPOTS[i % len(SPOTS)]
        style = (f"left:{left}px;top:{top}px;--c:{color(i)};--d:-{i * 0.37 % 1.6:.2f}s;"
                 f"--tx:{150 - 24 - left}px;--ty:{-30 - top}px")       # 통 위 구멍까지 가는 거리
        cls = "mini out" if member == now else "mini"
        if now:          # 흔드는 동안 통 안 여기저기를 굴러다니다 제자리로 오고, 뽑힌 공은 구멍으로 나간다
            for k, (px, py) in enumerate(random.sample(ROOM, 3), 1):
                style += f";--x{k}:{px - left}px;--y{k}:{py - top}px"
            out = member == now
            lap = f"roam {MIX / LAPS:.2f}s ease-in-out"
            # 궤적: 같은 길을 조금씩 늦게 따라가는 흐린 공(잔상)을 공 뒤에 깐다. 다 돌면 사라진다
            for k in range(1, TRAIL + 1):
                lag = k * TRAIL_GAP
                balls.append(f'<span class="mini ghost" style="{style};opacity:{0.5 - k * 0.1:.2f};'
                             f'animation:{lap} {lag:.2f}s {LAPS}, vanish .25s linear {MIX + lag:.2f}s forwards"></span>')
            after = (f"rise {RISE}s ease-out {MIX}s forwards, "
                     f"flip1 {FLIP / 2:.2f}s ease-in {FLIP_AT:.2f}s forwards, "
                     f"flip2 {FLIP / 2:.2f}s ease-out {FLIP_AT + FLIP / 2:.2f}s forwards, "
                     f"leave {LEAVE}s ease-in {LEAVE_AT:.2f}s forwards" if out
                     else f"bob 1.6s ease-in-out {MIX}s infinite alternate")
            style += f";animation:{lap} {LAPS}, {after}"
        # 번호는 숨겨 두고, 뽑힌 공이 반쯤 뒤집힌 순간(옆면이라 안 보일 때)에 켠다
        number = f'<b class="num" style="animation-delay:{FLIP_AT + FLIP / 2:.2f}s">{i + 1}</b>' if member == now else ""
        balls.append(f'<span class="{cls}" style="{style}">{number}</span>')
    # 명단의 색 점도 뽑힌 뒤에 칠한다 (공 색으로 누구인지 미리 알 수 없게). 막 뽑힌 사람은 REVEAL초에 바뀐다
    legend = "".join(
        f'<span class="{"now" if m == now else "done" if m in drawn_order else ""}" style="--c:{color(i)};--at:{REVEAL}s">'
        f'<span class="dot"></span>{i + 1} {html.escape(m)}</span>' for i, m in enumerate(free_members))
    dome = (f'class="dome mixing" style="animation:shake .125s linear {round(MIX / 0.125)}"'   # MIX초 동안 흔든다
            if now else 'class="dome"')
    return (f'<div class="stage"><div class="hint">{hint}</div>'
            f'<div {dome}><div class="hole"></div><div class="floor"></div>{"".join(balls)}</div>'
            f'<div class="legend">{legend}</div></div>')


def result_html(drawn, shown, fresh, at):
    """결과 칸: 고정 역할 공과 지금까지 정해진 (멤버, 역할). 막 정해진 공은 at초에 떨어진다"""
    balls = []
    for role, member in drawn["fixed"].items():
        balls.append(f'<div class="ball" style="--c:{FIXED_COLOR}"><b>{html.escape(member)}</b>'
                     f'<span>📌 {html.escape(role)}</span></div>')
    for k, (member, role) in enumerate(shown):
        i = drawn["free_members"].index(member)
        new = fresh and k == len(shown) - 1
        cls, delay = ("ball pending", f";animation-delay:{at}s") if new else ("ball", "")
        balls.append(f'<div class="{cls}" style="--c:{color(i)}{delay}"><b>{i + 1}. {html.escape(member)}</b>'
                     f'<span>{html.escape(role)}</span></div>')
    return f'<div class="balls">{"".join(balls)}</div>'


def dark(i):
    """밝은 공 색은 크림색 바탕에서 안 보이므로 사다리 선과 글자는 조금 어둡게 쓴다"""
    return f"color-mix(in srgb, {color(i)} 70%, #000)"


# 사다리 그림 안에서만 쓰는 스타일. 그림은 <img>로 넣으므로(st.html은 SVG를 지운다) 스타일도 그림 안에 넣는다
LADDER_STYLE = """<style>
text { font-family: "Malgun Gothic", "Apple SD Gothic Neo", sans-serif; font-size: 18px; font-weight: 700; }
@keyframes walk { to { stroke-dashoffset: 0; } }
@keyframes pop { 0% { opacity: 0; transform: scale(.2); } 70% { opacity: 1; transform: scale(1.3); } 100% { opacity: 1; transform: scale(1); } }
.pending { opacity: 0; transform-box: fill-box; transform-origin: center; animation: pop .5s ease-out forwards; }
@media (prefers-reduced-motion: reduce) { path, .pending { animation: none !important; stroke-dashoffset: 0 !important; opacity: 1 !important; } }
</style>"""


def ladder_svg(members, roles, rungs, walked, animate, added=None):
    """사다리 그림: 위에 멤버, 아래에 역할. 앞에서부터 walked명까지 내려간 길을 색으로 칠한다.
    animate면 마지막 사람의 공이 위에서부터 사다리를 따라 내려가 역할에 도착한다.
    아직 아무도 도착하지 않은 역할은 '?'로 가린다. added는 사람이 직접 추가한 가로줄 (빨간색)"""
    gap, top, row_h = 110, 50, 34
    width = gap * len(members)
    bottom = top + row_h * len(rungs)
    x = [gap / 2 + i * gap for i in range(len(members))]
    parts = [f'<svg viewBox="0 0 {width} {bottom + 50}" width="{width}" height="{bottom + 50}" '
             f'xmlns="http://www.w3.org/2000/svg">{LADDER_STYLE}']
    for xi in x:
        parts.append(f'<line x1="{xi}" y1="{top}" x2="{xi}" y2="{bottom}" stroke="#14532D" stroke-width="4"/>')
    for r, row in enumerate(rungs):
        y = top + row_h * (r + 0.5)
        for i in row:
            mine = added is not None and i in added[r]
            parts.append(f'<line x1="{x[i]}" y1="{y}" x2="{x[i + 1]}" y2="{y}" '
                         f'stroke="{"#E11D48" if mine else "#C8BC9E"}" stroke-width="{5 if mine else 4}"/>')   # 기본 줄은 흐리게: 지나간 길이 잘 보이게

    reached_by = {}                       # 아래 칸 -> 그 칸에 도착한 멤버 번호
    for i, member in enumerate(members):
        pos, points = i, [(x[i], top)]
        for r, row in enumerate(rungs):   # descend()와 같은 규칙으로 내려간다
            y = top + row_h * (r + 0.5)
            step = 1 if pos in row else -1 if pos - 1 in row else 0
            if step:
                points += [(x[pos], y), (x[pos + step], y)]
                pos += step
        points.append((x[pos], bottom))
        reached_by[pos] = i
        current = animate and i == walked - 1
        if i < walked:
            length = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(points, points[1:]))
            d = "M" + " L".join(f"{px:.0f} {py:.0f}" for px, py in points)
            style = f"stroke:{dark(i)}"
            if current:
                style += f";stroke-dasharray:{length:.0f};stroke-dashoffset:{length:.0f};animation:walk {WALK}s linear forwards"
            parts.append(f'<path d="{d}" fill="none" stroke-width="8" stroke-linecap="round" '
                         f'stroke-linejoin="round" opacity=".9" style="{style}"/>')
            if current:                   # 길 끝에서 공이 굴러 내려간다
                parts.append(f'<circle r="13" fill="{color(i)}" stroke="#1E293B" stroke-width="2">'
                             f'<animateMotion dur="{WALK}s" fill="freeze" calcMode="linear" path="{d}"/></circle>')
        name_style = f"fill:{dark(i)}" if i < walked else "fill:#1E293B"
        if current:
            name_style += ";text-decoration:underline"
        parts.append(f'<text x="{x[i]}" y="{top - 14}" text-anchor="middle" style="{name_style}">'
                     f'{i + 1}. {html.escape(member)}</text>')

    for j, role in enumerate(roles):
        i = reached_by[j]
        if i >= walked:                   # 아직 아무도 안 온 칸은 가린다
            parts.append(f'<text x="{x[j]}" y="{bottom + 34}" text-anchor="middle" fill="#94A3B8">?</text>')
            continue
        cls, delay = ("pending", f";animation-delay:{WALK}s") if animate and i == walked - 1 else ("", "")
        parts.append(f'<text class="{cls}" x="{x[j]}" y="{bottom + 34}" text-anchor="middle" '
                     f'style="fill:{dark(i)}{delay}">{html.escape(role)}</text>')
    parts.append("</svg>")
    data = base64.b64encode("".join(parts).encode("utf-8")).decode("ascii")
    return f'<div class="ladder"><img alt="사다리" src="data:image/svg+xml;base64,{data}"></div>'


def add_rung(col):
    """가로줄 하나를 col번과 col+1번 세로줄 사이에 긋는다. 출발 전에만 쓴다.
    같은 높이의 이웃 칸에 이미 줄이 있으면 다른 높이를 고르고, 자리가 없으면 새 높이를 끼워 넣는다"""
    drawn = st.session_state.ladder
    rungs, added = drawn["rungs"], drawn["added"]
    free_rows = [r for r, row in enumerate(rungs) if not {col - 1, col, col + 1} & row]
    if free_rows:
        r = random.choice(free_rows)
        rungs[r].add(col)
        added[r].add(col)
    else:
        r = random.randint(0, len(rungs))
        rungs.insert(r, {col})
        added.insert(r, {col})
    # 줄이 바뀌었으니 누가 어디에 도착하는지 다시 계산한다
    for i, member in enumerate(drawn["free_members"]):
        drawn["owners"][drawn["free_roles"][descend(rungs, i)]] = member


def confetti_html(at, count=60):
    """at초에 꽃가루를 화면 위에서 쏟는다"""
    pieces = []
    for _ in range(count):
        style = (f"left:{random.uniform(0, 100):.1f}%;background:{random.choice(COLORS + [FIXED_COLOR, '#DC2626', '#16A34A'])};"
                 f"animation-delay:{at + random.uniform(0, .7):.2f}s;animation-duration:{random.uniform(1.8, 3):.2f}s;"
                 f"--sway:{random.randint(-120, 120)}px;--spin:{random.randint(360, 1080)}deg;"
                 f"border-radius:{random.choice(['2px', '50%'])}")
        pieces.append(f'<i style="{style}"></i>')
    return f'<div class="confetti">{"".join(pieces)}</div>'


def sound_html(k, last, lottery, mix=MIX, reveal=None):
    """k번째로 정해질 때의 효과음. 추첨이면 드럼롤, 사다리면 또각또각.
    매번 다른 표시를 넣어야 같은 내용이어도 다시 울린다"""
    code = SOUND
    values = {"__MIX__": mix, "__REVEAL__": reveal or (REVEAL if lottery else WALK), "__K__": k,
              "__LAST__": str(last).lower(), "__DRUM__": str(lottery).lower()}
    for name, value in values.items():
        code = code.replace(name, str(value))
    return f"<!-- {uuid.uuid4()} -->" + code


def name_key(name):
    """멤버 이름 정렬 기준: 숫자는 숫자로 비교하고('멤버2'가 '멤버10'보다 먼저), 영어는 대소문자를 가리지 않는다.
    나눈 조각은 늘 글자, 숫자, 글자... 순서라 서로 같은 종류끼리만 비교된다"""
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r"(\d+)", name)]


def ladder(members, roles, rows=8):
    """사다리 타기 (AI가 필요 없다): 가로줄을 무작위로 긋고, 한 사람씩 위에서 아래로 내려간다.
    {역할: 멤버}와 가로줄 목록을 돌려준다"""
    assert len(members) == len(roles), f"멤버 {len(members)}명, 역할 {len(roles)}개: 수를 맞춰야 한다"
    rungs = []                            # 줄마다 가로줄이 놓인 칸. 칸 i는 세로줄 i와 i+1을 잇는다
    for _ in range(rows):
        row, col = set(), 0
        while col < len(members) - 1:
            if random.random() < 0.5:     # 반반 확률로 가로줄을 긋는다
                row.add(col)
                col += 2                  # 바로 옆 칸에는 긋지 않는다 (가로줄이 이어지면 안 된다)
            else:
                col += 1
        rungs.append(row)

    result = {roles[descend(rungs, start)]: member for start, member in enumerate(members)}
    return result, rungs


def descend(rungs, start):
    """start번 세로줄에서 위에서 아래로 내려가, 도착한 칸 번호를 돌려준다"""
    pos = start
    for row in rungs:                     # 가로줄을 만나면 옆으로 건너간다
        if pos in row:
            pos += 1
        elif pos - 1 in row:
            pos -= 1
    return pos


def assign(members, roles, fixed):
    """고정 역할을 먼저 넣고, 남은 사람과 남은 역할로만 사다리를 탄다.
    {역할: 멤버}, 가로줄, 사다리를 탄 멤버, 사다리를 탄 역할을 돌려준다"""
    assert all(r in roles for r in fixed), "없는 역할을 고정했다"
    assert all(m in members for m in fixed.values()), "없는 멤버를 고정했다"
    assert len(set(fixed.values())) == len(fixed), "한 사람에게 역할 두 개를 고정했다"
    free_members = [m for m in members if m not in fixed.values()]
    free_roles = [r for r in roles if r not in fixed]
    owners, rungs = ladder(free_members, free_roles) if free_members else ({}, [])
    return {**fixed, **owners}, rungs, free_members, free_roles


def new_game(members, fixed, setup):
    """사다리 타기(assign)로 역할을 미리 정해 둔다. 화면에는 아직 아무것도 공개하지 않는다"""
    owners, rungs, free_members, free_roles = assign(members, list(setup[3]), fixed)
    st.session_state.ladder = {"setup": setup, "owners": owners, "rungs": rungs, "fixed": fixed,
                               "free_members": free_members, "free_roles": free_roles, "revealed": 0,
                               "added": [set() for _ in rungs]}      # 사람이 직접 추가한 가로줄 (줄마다)


def reveal_next():
    """버튼을 누를 때마다 한 명씩 공개한다"""
    drawn = st.session_state.ladder
    if drawn["revealed"] < len(drawn["free_roles"]):
        drawn["revealed"] += 1
        drawn["fresh"] = True


def reveal_order(drawn, lottery):
    """공개하는 순서: 추첨은 역할 순서대로 공을 뽑고, 사다리는 멤버 순서대로 내려간다. (멤버, 역할) 목록"""
    if lottery:
        return [(drawn["owners"][r], r) for r in drawn["free_roles"]]
    role_of = {m: r for r, m in drawn["owners"].items()}
    return [(m, role_of[m]) for m in drawn["free_members"]]


def fit(roles, count):
    """역할 수를 사람 수에 맞춘다"""
    if len(roles) <= count:
        return roles + [f"{HELPER} {i}" for i in range(1, count - len(roles) + 1)]
    return [JOIN.join(roles[i::count]) for i in range(count)]


def page():
    h = here()
    st.html(STYLE)
    st.title("🎉 역할 정하기", anchor=False)
    names = st.text_input("멤버 이름 (쉼표로 나눠 쓰기)", ", ".join(h.s["members"]), max_chars=2000, key=f"names_{h.row['version']}", persist_state="session")
    members = sorted((n.strip()[:20] for n in names.split(",") if n.strip()), key=name_key)[:30]
    roles = fit(h.s["roles"], max(1, len(members)))
    if len(h.s["roles"]) != len(members):
        st.caption("사람이 더 많으면 남는 사람은 도우미가 되고, 역할이 더 많으면 한 사람이 여러 역할을 맡습니다.")
    fixed = {}
    with st.expander("이미 정해진 역할이 있으면 고르기"):
        cols = st.columns(3)
        for i, role in enumerate(r for r in roles if not r.startswith(HELPER + " ")):
            pick = cols[i % 3].selectbox(md(role), [LADDER] + members, key=f"fixed_{role}", persist_state="session")
            if pick in members:
                fixed[role] = pick
    twice = sorted({m for m in fixed.values() if list(fixed.values()).count(m) > 1})
    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    mode = c1.radio("정하는 방법", MODES, horizontal=True, key="mode", persist_state="session")
    sound = c2.toggle("🔊 효과음", value=True, key="sound", persist_state="session")
    lottery = mode == MODES[1]

    setup = (tuple(members), tuple(sorted(fixed.items())), mode, tuple(roles))   # 이름, 고정 역할, 방법이 바뀌면 새 게임
    ready = len(members) > 1 and len(set(members)) == len(members) and not twice
    drawn = st.session_state.get("ladder")
    if ready and (not drawn or drawn["setup"] != setup):
        new_game(members, fixed, setup)
        drawn = st.session_state.ladder

    if len(members) < 2 or len(set(members)) != len(members):
        drawn = None
        st.warning("서로 다른 이름을 두 명 이상 써 주세요.")
    elif twice:
        drawn = None
        st.warning(f"{md(', '.join(twice))}에게 역할이 두 개 고정되어 있습니다.  \n한 사람에게 하나만 고정하세요.")
    else:
        order = reveal_order(drawn, lottery)
        revealed = drawn["revealed"]
        fresh = drawn.pop("fresh", False)      # 막 공개했을 때만 움직이고, 다시 그릴 때는 멈춘 그림
        done = revealed == len(order)
        shown = order[:revealed]
        now = shown[-1] if fresh else None     # 이번에 막 정해진 (멤버, 역할)
        at = REVEAL if lottery else WALK       # 결과가 뜨는 시각
        free_members = drawn["free_members"]

        if not order:
            hint = "모든 역할이 이미 정해져 있어요."
        elif now:
            hint = (f"<b>{html.escape(now[1])}</b> 담당을 뽑는 중…" if lottery
                    else f"<b>{free_members.index(now[0]) + 1}. {html.escape(now[0])}</b> 내려가는 중…")
        elif done:
            hint = "다 정했어요! 모두 수고했어요 🎉"
        elif lottery:
            hint = f"'추첨하기'를 누르면 <b>{html.escape(order[revealed][1])}</b> 담당을 <b>하나씩 추첨</b>합니다!"
        else:
            hint = f"'출발'을 누르면 <b>{revealed + 1}. {html.escape(order[revealed][0])}</b>부터 <b>한 명씩</b> 내려갑니다!"

        if order and lottery:
            st.html(stage_html(free_members, [m for m, _ in shown], now and now[0], hint))
        elif order:
            st.html(f'<div class="mode-ladder"><div class="hint">{hint}</div>'
                    f'{ladder_svg(free_members, drawn["free_roles"], drawn["rungs"], revealed, bool(now), drawn["added"])}</div>')
            if revealed == 0 and len(free_members) > 1:     # 출발 전에만 가로줄을 더 그을 수 있다
                gaps = [f"{i + 1}번 ↔ {i + 2}번" for i in range(len(free_members) - 1)]
                with st.container(horizontal=True, horizontal_alignment="center", vertical_alignment="bottom"):
                    gap = st.selectbox("가로줄 추가할 곳", gaps, key="rung_gap", width=220)
                    st.button("가로줄 추가", key="add_rung", icon=":material/add:",
                              on_click=add_rung, args=(gaps.index(gap),))
                st.caption("빨간 줄이 직접 추가한 가로줄입니다. 첫 사람이 출발하면 더 그을 수 없어요.")
        if now:
            i = free_members.index(now[0])
            st.html(f'<div class="announce pending" style="text-align:center;animation-delay:{at}s">'
                    f'🎉 {i + 1}. {html.escape(now[0])} : {html.escape(now[1])} 담당!</div>')
            if done:
                st.html(confetti_html(at + 0.3))
            if sound:
                st.iframe(sound_html(revealed, done, lottery), height=1)    # 효과음은 화면에 보이지 않는다

        with st.container(horizontal=True, horizontal_alignment="center"):
            st.button("새 게임", key="new_game", icon=":material/restart_alt:", on_click=new_game,
                      args=(members, fixed, setup), disabled=revealed == 0)
            if done:
                label = "끝!"
            elif lottery:
                label = "추첨하기"
            else:
                label = f"{md(order[revealed][0])} 출발"
            st.button(label, key="draw_ladder", icon=":material/casino:" if lottery else ":material/south:",
                      type="primary", disabled=done, on_click=reveal_next)

        st.html(result_html(drawn, shown, fresh, at))
        if lottery and done and free_members:
            with st.expander("🪜 사다리로 보면 이렇게 정해졌어요"):
                st.html(ladder_svg(free_members, drawn["free_roles"], drawn["rungs"], len(free_members), False,
                                   drawn["added"]))

    if drawn and drawn["revealed"] == len(drawn["free_roles"]):
        result = {role: member for group, member in drawn["owners"].items() if not group.startswith(HELPER + " ") for role in group.split(JOIN)}
        if not h.who.is_staff:
            st.caption("연습 결과입니다. 실제 역할은 모임장이나 스태프가 확정합니다.")
        elif result == h.row["owners"]:
            st.success("이 결과로 확정되어 있습니다.")
        elif st.button("이 결과로 확정하기", type="primary", icon=":material/check:"):
            h.store.save_owners(h.id, result)
            st.session_state["_flash"] = ("역할을 확정했습니다. '모임' 탭에서 모두 볼 수 있습니다.", "✅")
            st.rerun()
