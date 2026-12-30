"""모드별 장면: 토끼와 소품을 SVG로 그린다. 첫 화면과 추첨기가 함께 쓴다
그림판은 760 x 380이고, 좁은 화면에서는 가운데 460만 보인다"""
import base64
import html
import math
import random

import art

LINE = "#2B2A33"
STROKE = f'stroke="{LINE}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"'
WIDTH, HEIGHT = 760, 380


def src(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def box(x, y, w, h, color, r=8):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}" {STROKE}/>'


def arm(x1, y1, x2, y2, bend=0):
    d = f"M{x1} {y1} Q{(x1 + x2) / 2 + bend} {(y1 + y2) / 2 + abs(bend) / 2} {x2} {y2}"
    return f'<path d="{d}" stroke="{LINE}" stroke-width="25" fill="none" stroke-linecap="round"/><path d="{d}" stroke="#fff" stroke-width="18" fill="none" stroke-linecap="round"/>'


def rabbit(x, y, wear="", arms=((-34, -52, -58, -18), (34, -52, 58, -18)), behind="", held="", flip=False):
    """토끼. (x, y)는 발밑 가운데. wear는 옷과 모자, behind는 몸 뒤, held는 손에 든 것"""
    ears = ""
    for side, tilt in ((-1, -9), (1, 10)):
        ears += (f'<g transform="rotate({tilt} {side * 24} -130)"><ellipse cx="{side * 24}" cy="-172" rx="18" ry="50" fill="#fff" {STROKE}/>'
                 f'<ellipse cx="{side * 24}" cy="-168" rx="8.5" ry="36" fill="#FFC2CC"/></g>')
    body = (f'<path d="M-37 -66 C-58 -30 -52 0 -30 0 H30 C52 0 58 -30 37 -66Z" fill="#fff" {STROKE}/><ellipse cx="0" cy="-26" rx="24" ry="21" fill="#FFF4EE"/>'
            f'<ellipse cx="-23" cy="-1" rx="19" ry="10" fill="#fff" {STROKE}/><ellipse cx="23" cy="-1" rx="19" ry="10" fill="#fff" {STROKE}/>')
    face = (f'<ellipse cx="0" cy="-104" rx="59" ry="48" fill="#fff" {STROKE}/><ellipse cx="-37" cy="-90" rx="11" ry="7" fill="#FFB3BF"/><ellipse cx="37" cy="-90" rx="11" ry="7" fill="#FFB3BF"/>'
            f'<path d="M-31 -106 q9 -11 18 0 M13 -106 q9 -11 18 0" fill="none" {STROKE}/><path d="M-10 -89 Q0 -66 10 -89 Q0 -84 -10 -89Z" fill="#F2768A" {STROKE.replace("3.5", "2.6")}/><ellipse cx="0" cy="-95" rx="5" ry="3.6" fill="#F2768A"/>')
    limbs = "".join(arm(*a) for a in arms)
    return f'<g transform="translate({x} {y}){" scale(-1 1)" if flip else ""}">{behind}{ears}{body}{face}{wear}{limbs}{held}</g>'


SANTA_HAT = (f'<path d="M-46 -140 C-40 -196 18 -208 62 -164 C44 -166 38 -156 44 -138Z" fill="#E63946" {STROKE}/><rect x="-54" y="-150" width="106" height="21" rx="10.5" fill="#fff" {STROKE}/><circle cx="64" cy="-160" r="13" fill="#fff" {STROKE}/>')
SCARF = f'<path d="M-37 -66 Q0 -46 37 -66 L40 -54 Q0 -32 -40 -54Z" fill="#2D6A4F" {STROKE}/><path d="M16 -48 l20 -4 l8 34 l-20 5Z" fill="#2D6A4F" {STROKE}/>'
PARTY_HAT = f'<path d="M-24 -146 L4 -208 L30 -144 Q2 -134 -24 -146Z" fill="#FF8A73" {STROKE}/><path d="M-13 -170 L21 -166 M-19 -157 L26 -153" stroke="#FFD166" stroke-width="6"/><circle cx="4" cy="-209" r="8.5" fill="#FFD166" {STROKE}/>'
BOW = f'<path d="M0 -56 L-19 -67 V-45Z M0 -56 L19 -67 V-45Z" fill="#E63946" {STROKE}/><circle cx="0" cy="-56" r="5.5" fill="#E63946" {STROKE}/>'
GLASSES = f'<g fill="#fff" fill-opacity=".35" {STROKE}><circle cx="-22" cy="-105" r="18"/><circle cx="22" cy="-105" r="18"/><path d="M-4 -107 q4 -5 8 0" fill="none"/></g>'
BAG = f'<rect x="-66" y="-74" width="42" height="66" rx="15" fill="#3F6FB5" {STROKE}/><rect x="-62" y="-40" width="26" height="24" rx="7" fill="#6C97D6" {STROKE}/>'


def gift(x, y, w, h, color, ribbon):
    m = x + w / 2
    return (box(x, y, w, h, color, 5) + f'<rect x="{m - 6}" y="{y}" width="12" height="{h}" fill="{ribbon}" {STROKE.replace("3.5", "2.5")}/>' + box(x - 5, y - 13, w + 10, 16, color, 5)
            + f'<path d="M{m} {y - 14} C{m - 34} {y - 42} {m - 34} {y - 8} {m} {y - 14} C{m + 34} {y - 42} {m + 34} {y - 8} {m} {y - 14}Z" fill="{ribbon}" {STROKE.replace("3.5", "2.5")}/>')


def cake(x, y):
    """케이크. (x, y)는 받침 바닥 가운데"""
    out = f'<path d="M{x - 24} {y} L{x - 11} {y - 34} H{x + 11} L{x + 24} {y}Z" fill="#BFE3F0" {STROKE}/><ellipse cx="{x}" cy="{y - 38}" rx="70" ry="11" fill="#D9F0F7" {STROKE}/>'
    for w, top, h, cream in ((112, 92, 52, "#FF9FB0"), (80, 136, 46, "#FFF6EA")):
        left = x - w / 2
        out += box(left, y - top, w, h, "#FFE9C9" if cream != "#FF9FB0" else "#FFF6EA", 9) + f'<path d="M{left} {y - top + 14} V{y - top + 6} q0 -9 9 -9 H{left + w - 9} q9 0 9 9 V{y - top + 14}Z" fill="{cream}" {STROKE}/>'
        out += "".join(f'<path d="M{left + 2 + i * (w - 4) / 6:.1f} {y - top + 12} a{(w - 4) / 12:.1f} 9 0 0 0 {(w - 4) / 6:.1f} 0Z" fill="{cream}" {STROKE.replace("3.5", "2.5")}/>' for i in range(6))
    for i, c in enumerate(("#6EC6C0", "#FF6B6B", "#6EA8FF")):
        cx = x - 22 + i * 22
        out += box(cx - 4, y - 162, 8, 26, c, 2) + f'<path d="M{cx} {y - 184} q10 14 0 21 q-10 -7 0 -21Z" fill="#FFC23D" {STROKE.replace("3.5", "2")}/>'
    return out


def cup(x, y, color="#fff"):
    return f'<ellipse cx="{x}" cy="{y}" rx="40" ry="8" fill="#fff" {STROKE}/><path d="M{x + 20} {y - 28} q22 -4 16 12 q-4 10 -22 8" fill="none" {STROKE}/><path d="M{x - 25} {y - 36} H{x + 25} Q{x + 23} {y - 3} {x} {y - 3} Q{x - 23} {y - 3} {x - 25} {y - 36}Z" fill="{color}" {STROKE}/><ellipse cx="{x}" cy="{y - 36}" rx="25" ry="6.5" fill="#7A4A2B" {STROKE}/>'


def cookie(x, y, size=1, turn=0):
    return f'<g transform="translate({x} {y}) rotate({turn}) scale({size})"><path d="M-28 10 C-34 -14 -14 -26 2 -20 C22 -26 36 -8 28 10 C20 18 10 10 0 -2 C-8 12 -20 18 -28 10Z" fill="#E9B45C" {STROKE}/><path d="M2 -20 Q-2 -10 0 -2" fill="none" {STROKE.replace("3.5", "2.5")}/></g>'


def grapes(x, y, r=11, rows=(3, 4, 3, 2, 1), color="#8A5BD6"):
    """포도송이. (x, y)는 맨 윗줄 가운데"""
    out = f'<path d="M{x} {y - r} q-2 {-r * 1.4:.0f} {r * .8:.0f} {-r * 2.2:.0f}" fill="none" stroke="#7A5230" stroke-width="{max(3, r * .4):.1f}" stroke-linecap="round"/>' + art.leaf(x + 2, y - r * 1.3, r * 3, -14, "#52B788") + art.leaf(x - 2, y - r * 1.3, r * 2.7, 196, "#6CC79B")
    for k, n in enumerate(rows):
        for i in range(n):
            cx, cy = x + (i - (n - 1) / 2) * r * 1.8, y + k * r * 1.55
            out += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{color}" stroke="{LINE}" stroke-width="{max(1.5, r * .2):.1f}"/><ellipse cx="{cx - r * .35:.1f}" cy="{cy - r * .4:.1f}" rx="{r * .24:.1f}" ry="{r * .16:.1f}" fill="#fff" opacity=".8"/>'
    return out


def scene(mode, still=True, skin="grape"):
    """still이면 공과 룰렛까지 그린 멈춘 그림, 아니면 추첨기가 그 위에 움직이는 것을 얹는다"""
    rand = random.Random(11)
    if mode == "xmas":
        body = "".join(f'<circle cx="{rand.uniform(0, 760):.0f}" cy="{rand.uniform(0, 290):.0f}" r="{rand.uniform(1.4, 4):.1f}" fill="#fff" opacity="{rand.uniform(.4, .95):.2f}"/>' for _ in range(75))
        body += "".join(art.tree(tx, 318, h, c) for tx, h, c in ((40, 170, "#28654A"), (120, 130, "#2F7D5A"), (690, 180, "#28654A"), (612, 120, "#2F7D5A")))
        body += art.ridge(760, 330, 60, 5, "#DCE9F2", 5, 380) + art.ridge(760, 355, 40, 4, "#fff", 8, 380)
        body += art.tree(270, 345, 250, "#2F8A5B") + art.star(270, 98, 21, "#FFD166") + "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="{c}" {STROKE.replace("3.5", "2")}/>' for x, y, c in ((270, 165, "#E63946"), (243, 206, "#F4D35E"), (297, 212, "#5B8DB8"), (222, 262, "#5B8DB8"), (268, 254, "#F4A261"), (316, 266, "#E63946"), (205, 306, "#F4D35E"), (330, 308, "#52B788")))
        body += gift(338, 300, 62, 48, "#F4D35E", "#E63946") + gift(170, 318, 46, 34, "#E76F51", "#fff")
        body += rabbit(478, 352, SANTA_HAT + SCARF, ((-34, -48, -60, -10), (36, -52, 74, -92)))
    elif mode == "celebrate":
        body = f'<rect y="282" width="760" height="100" fill="#FFB9C4"/><path d="M0 282 H760" {STROKE}/>' + art.confetti(rand, 760, 270, ["#FF6B6B", "#FFC23D", "#6EC6C0", "#8A7BE0"], 46)
        body += art.balloon(60, 150, 40, "#FF8A73", 130) + art.balloon(118, 105, 32, "#6EC6C0", 150, -14) + art.balloon(700, 140, 42, "#8A7BE0", 140, -18) + art.balloon(645, 96, 30, "#FFC23D", 150, 12)
        body += gift(60, 300, 76, 56, "#8ED1C6", "#FF6B6B") + gift(642, 304, 70, 52, "#FFD166", "#8A7BE0") + cake(236, 350)
        body += box(318, 124, 124, 20, "#E63946", 9) + f'<rect x="326" y="142" width="108" height="108" fill="#fff" fill-opacity=".85" {STROKE}/>'
        if still:
            body += "".join(f'<circle cx="{344 + i % 5 * 18 + (i // 5 % 2) * 5}" cy="{238 - i // 5 * 17}" r="10.5" fill="{["#FF6B6B", "#6EC6C0", "#FFC23D", "#8A7BE0"][i * 7 % 4]}" {STROKE.replace("3.5", "2")}/>' for i in range(15))
        body += f'<path d="M318 250 H442 L452 344 H308Z" fill="#F0525F" {STROKE}/><circle cx="380" cy="283" r="16" fill="#FFD166" {STROKE}/><path d="M371 283 H389" {STROKE}/><path d="M358 340 V322 q0 -14 22 -14 q22 0 22 14 V340Z" fill="#7A1F2B" {STROKE}/>'
        cone = f'<g transform="translate(-52 -72) rotate(-38)"><path d="M-14 -46 L14 -46 L5 14 L-5 14Z" fill="#FFC23D" {STROKE}/><path d="M-11 -30 L11 -26 M-8 -12 L8 -8" stroke="#E63946" stroke-width="6"/><ellipse cx="0" cy="-46" rx="15" ry="6" fill="#7A1F2B" {STROKE}/></g>'
        body += rabbit(528, 352, PARTY_HAT + BOW, ((-34, -50, -52, -66), (34, -50, 56, -18)), held=cone)
    elif mode == "party":
        body = f'<path d="M470 0 V34" {STROKE}/><path d="M438 60 Q440 32 470 32 Q500 32 502 60Z" fill="#E08E45" {STROKE}/><ellipse cx="470" cy="62" rx="14" ry="7" fill="#FFF3B8"/>' if still else ""
        body += box(36, 74, 128, 9, "#B98350", 3) + "".join(box(48 + i * 38, 46, 26, 28, c, 5) for i, c in enumerate(("#fff", "#8ECAE6", "#FFD166")))
        body += box(40, 176, 112, 116, "#C9CED6", 12) + box(54, 192, 84, 28, "#5C6470", 6) + f'<circle cx="68" cy="206" r="5" fill="#FF6B6B"/><circle cx="86" cy="206" r="5" fill="#FFD166"/>' + box(82, 224, 26, 14, "#5C6470", 3) + box(80, 256, 32, 32, "#fff", 5)
        body += box(632, 90, 100, 9, "#B98350", 3) + f'<path d="M660 90 L656 58 H688 L684 90Z" fill="#D9734E" {STROKE}/>' + "".join(art.leaf(672, 58, 34, a, "#6DB58A") for a in (-140, -110, -80, -50))
        glass = f'<path d="M20 -66 L26 -14 H62 L68 -66Z" fill="#fff" {STROKE}/><path d="M23 -50 L27 -17 H61 L65 -50Z" fill="#6B3F25"/><path d="M42 -60 L30 -90" stroke="#219EBC" stroke-width="5" stroke-linecap="round"/><circle cx="38" cy="-40" r="5" fill="#fff" opacity=".7"/><circle cx="52" cy="-34" r="5" fill="#fff" opacity=".7"/>'
        body += rabbit(222, 330, BOW.replace("#E63946", "#219EBC"), (), held=f'<g transform="translate(6 -24)">{glass}</g>' + arm(-34, -52, -40, -16) + arm(74, -48, 74, -62))
        body += box(510, 160, 24, 136, "#A9713F", 4) + f'<path d="M470 296 H574 L566 276 H478Z" fill="#A9713F" {STROKE}/>'
        if still:
            body += f'<g transform="translate(522 150)">{wheel_body(["#FF6B6B", "#FFD166", "#8ECAE6", "#52B788", "#B79AD6"])}</g>' + f'<path d="M522 86 l-11 -20 h22Z" fill="#E63946" {STROKE}/>'
        body += f'<rect y="290" width="760" height="92" fill="#D29A63"/><path d="M0 290 H760" {STROKE}/><path d="M0 336 H760 M250 290 V336 M560 336 V380" stroke="#A9713F" stroke-width="3" opacity=".5"/>'
        body += cookie(350, 226, .95, -8) + cookie(408, 228, .9, 12) + cookie(380, 214, 1, 0) + box(316, 232, 128, 110, "#F6C667", 6) + f'<path d="M316 256 H444" {STROKE}/><text x="380" y="292" text-anchor="middle" font-family="Pretendard, Malgun Gothic, sans-serif" font-weight="800" font-size="19" fill="{LINE}">포춘쿠키</text><text x="380" y="318" text-anchor="middle" font-family="Pretendard, Malgun Gothic, sans-serif" font-weight="800" font-size="16" fill="{LINE}">&amp; 커피 한 잔</text>'
        body += cup(488, 352) + cookie(570, 344, .9, 16) + cup(120, 350, "#FFE0E0") + cookie(668, 340, 1, -14)
    else:
        chalk = skin == "chalk"
        ink = "#FAF8F2" if chalk else "#9AA1B0"
        body = f'<g stroke="{ink}" stroke-width="3" fill="none" stroke-linecap="round" opacity=".55"><path d="M40 60 h70 M40 82 h52 M44 122 l12 12 l22 -26 M92 124 h44 M44 164 l12 12 l22 -26 M92 166 h36"/></g>'
        body += f'<g transform="rotate(4 672 110)">{box(616, 44, 112, 138, "#FFFDF5", 4)}<path d="M632 104 h10 M652 104 h58 M632 128 h10 M652 128 h50 M632 152 h10 M652 152 h54" stroke="#B9B3A5" stroke-width="4" stroke-linecap="round"/><path d="M630 102 l5 6 l9 -12 M630 126 l5 6 l9 -12" stroke="#52B788" stroke-width="4" fill="none" stroke-linecap="round"/><text x="672" y="82" text-anchor="middle" font-family="Pretendard, Malgun Gothic, sans-serif" font-weight="800" font-size="17" fill="{LINE}">출석 100%</text><rect x="646" y="34" width="52" height="18" fill="#FFD166" opacity=".9"/></g>'
        body += f'<rect y="334" width="760" height="50" fill="{"#8C6239" if chalk else "#DADFE8"}"/><path d="M0 334 H760" {STROKE}/>' + "".join(box(x, 322, w, 11, c, 4) for x, w, c in ((330, 48, "#F4D35E" if chalk else "#7B4BCE"), (386, 40, "#fff" if chalk else "#52B788"), (520, 62, "#6B705C" if chalk else "#5C6470")))
        body += box(70, 310, 104, 22, "#E76F51", 4) + box(80, 288, 92, 22, "#5B8DB8", 4) + box(74, 266, 96, 22, "#F4D35E", 4)
        if still:
            body += grapes(430, 104, 25, (5, 4, 3, 2, 1))
        pen = f'<g transform="translate(66 -92) rotate(24)">{grapes(0, -6, 7, (2, 3, 2, 1))}<rect x="-4" y="26" width="8" height="26" rx="3" fill="#7B4BCE" {STROKE.replace("3.5", "2.5")}/></g>'
        body += rabbit(238, 356, GLASSES, ((-34, -50, -46, -14), (34, -52, 64, -58)), BAG, pen)
    return art.svg(WIDTH, HEIGHT, body)


def wheel_body(colors, r=66):
    """룰렛 원판. 가운데가 (0, 0)"""
    count = len(colors) * (2 if len(colors) < 6 else 1)
    out = f'<circle r="{r + 7}" fill="#A9713F" {STROKE}/>'
    for i in range(count):
        a, b = 2 * math.pi * i / count, 2 * math.pi * (i + 1) / count
        out += f'<path d="M0 0 L{r * math.cos(a):.1f} {r * math.sin(a):.1f} A{r} {r} 0 {int(b - a > math.pi)} 1 {r * math.cos(b):.1f} {r * math.sin(b):.1f}Z" fill="{colors[i % len(colors)]}" stroke="{LINE}" stroke-width="2"/>'
    return out + f'<circle r="11" fill="#fff" {STROKE}/>'


def wheel(colors):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-78 -78 156 156" width="156" height="156">{wheel_body(colors)}</svg>'


def badge(color):
    """쿠키 모양 번호표"""
    points = "".join(f'<circle cx="{50 + 38 * math.cos(i * math.pi / 6):.1f}" cy="{50 + 38 * math.sin(i * math.pi / 6):.1f}" r="11" fill="{color}" stroke="{LINE}" stroke-width="4"/>' for i in range(12))
    return art.svg(100, 100, points + f'<circle cx="50" cy="50" r="40" fill="{color}"/><circle cx="50" cy="50" r="31" fill="#FFF8E8"/>')


GREET = {"xmas": "🎄 따뜻한 연말, 함께해요!", "celebrate": "🎉 함께 축하해요!", "party": "⚡ 가볍게 모여요!", "study": "📚 오늘도 갓생 도전!"}


def hero(mode, title, lines, skin="grape"):
    """보드 위에 제목과 안내를 쓰고 아래에 장면을 놓는다"""
    return (f'<div class="board"><h2 class="highlight">{html.escape(title)}</h2>' + "".join(f"<p>{html.escape(line)}</p>" for line in lines)
            + f'<div class="scene"><img alt="" src="{src(scene(mode, True, skin))}"></div></div>')
