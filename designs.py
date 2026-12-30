"""카드 디자인: 주제마다 다른 작은 그림(MOTIFS)과, 어느 주제에나 쓰는 다섯 가지 틀(FRAMES)
{{0}}~{{6}}은 색 묶음의 색, {{7}}은 그 묶음의 짙은 색, {{8}}은 옅은 종이색이다. [[M x y 배율]] 자리에 주제 그림이 들어간다"""
import math
import random

import art

C = [f"{{{{{i}}}}}" for i in range(9)]
DEEP, PALE = C[7], C[8]
GOLD = "#C9A45C"


def ring(count, r, draw):
    """원을 따라 늘어놓는다. draw(각도, x, y)"""
    return "".join(draw(360 * i / count, r * math.cos(2 * math.pi * i / count), r * math.sin(2 * math.pi * i / count)) for i in range(count))


def _wreath():
    leaves = ring(16, 34, lambda a, x, y: art.leaf(x, y, 21, a + 58, "#2F7D55") + art.leaf(x, y, 18, a + 128, "#4C9B6E"))
    berries = "".join(f'<circle cx="{x}" cy="{y}" r="3.6" fill="#D8343F"/>' for x, y in ((-31, -16), (-26, -22), (32, -12), (-34, 15), (33, 17), (22, -28), (8, -36)))
    return leaves + berries + '<path d="M0 34 C-22 18 -28 44 -3 37 M0 34 C22 18 28 44 3 37" fill="#D8343F"/><path d="M-1 37 L-12 54 L-5 52 L-1 40 L6 53 L12 53 L2 37Z" fill="#B3262F"/><circle cy="36" r="4.6" fill="#E9565F"/>'


def _glasses():
    one = f'<path d="M-9 -34 H9 L7 -8 Q5 2 0 3 Q-5 2 -7 -8Z" fill="#fff" fill-opacity=".55" stroke="{GOLD}" stroke-width="2"/><path d="M-8 -22 H8 L7 -8 Q5 2 0 3 Q-5 2 -7 -8Z" fill="#F2C75B"/><path d="M0 3 V30 M-10 31 H10" stroke="{GOLD}" stroke-width="2.4" stroke-linecap="round"/><circle cx="-2" cy="-14" r="1.4" fill="#fff"/><circle cx="3" cy="-8" r="1.2" fill="#fff"/>'
    return f'<g transform="translate(-17 8) rotate(14)">{one}</g><g transform="translate(17 8) rotate(-14)">{one}</g>' + art.spark(0, -42, 11, GOLD) + art.spark(-20, -40, 6, GOLD) + art.spark(20, -40, 6, GOLD)


def _sunrise():
    rays = "".join(f'<path d="M{27 * math.cos(a):.1f} {6 + 27 * math.sin(a):.1f} L{(43 if i % 2 else 37) * math.cos(a):.1f} {6 + (43 if i % 2 else 37) * math.sin(a):.1f}" stroke="{GOLD}" stroke-width="2.6" stroke-linecap="round"/>' for i, a in enumerate(math.pi + math.pi * k / 10 for k in range(11)))
    waves = "".join(f'<path d="M{-w} {y} q{w / 4} -7 {w / 2} 0 t{w / 2} 0 t{w / 2} 0 t{w / 2} 0" stroke="{c}" stroke-width="3" fill="none" stroke-linecap="round"/>' for w, y, c in ((42, 14, C[3]), (32, 23, C[4]), (20, 32, C[3])))
    return rays + f'<path d="M-21 6 A21 21 0 0 1 21 6Z" fill="{C[2]}"/>' + waves


def _cake():
    flame = '<path d="M0 -44 q6 8 0 13 q-6 -5 0 -13Z" fill="#F4A93C"/>'
    return (f'<path d="M-40 40 H40" stroke="{GOLD}" stroke-width="3.4" stroke-linecap="round"/><rect x="-32" y="8" width="64" height="30" rx="5" fill="{C[2]}"/><path d="M-32 18 V12 q0 -5 5 -5 H27 q5 0 5 5 V18 q-5.3 8 -10.7 0 t-10.7 0 t-10.7 0 t-10.7 0 t-10.7 0 t-10.7 0Z" fill="#fff"/>'
            f'<rect x="-21" y="-15" width="42" height="23" rx="5" fill="#FBE3C8"/><path d="M-21 -6 V-11 q0 -5 5 -5 H16 q5 0 5 5 V-6 q-5.2 7 -10.5 0 t-10.5 0 t-10.5 0 t-10.5 0Z" fill="{C[3]}"/>'
            + "".join(f'<g transform="translate({x} 0)"><rect x="-1.8" y="-30" width="3.6" height="15" rx="1" fill="{c}"/>{flame}</g>' for x, c in ((-11, C[4]), (0, C[2]), (11, C[5]))))


def _rings():
    return (art.sprig(-4, 30, 200, 44, C[4], 5) + art.sprig(4, 30, -20, 44, C[4], 5) + f'<g fill="none" stroke="{GOLD}" stroke-width="4.6"><circle cx="-11" cy="4" r="18"/><circle cx="11" cy="4" r="18"/></g><path d="M-11 -28 l7 7 l-7 8 l-7 -8Z" fill="#E4F4FB" stroke="{GOLD}" stroke-width="1.5"/>'
            + art.rose(0, 32, 10, C[2]) + art.rose(-13, 34, 7, C[3]) + art.rose(13, 34, 7, C[3]))


def _laurel():
    side = "".join(art.leaf(-31 * math.cos(a), 6 + 33 * math.sin(a), 15, math.degrees(-a) - 118 + k * 2, GOLD) for k, a in enumerate(-1 + .33 * i for i in range(7)))
    return side + f'<g transform="scale(-1 1)">{side}</g>' + art.star(0, 2, 19, C[2]) + f'<path d="M-9 39 Q0 34 9 39" stroke="{GOLD}" stroke-width="3" fill="none" stroke-linecap="round"/>'


def _bouquet():
    stems = "".join(f'<path d="M0 26 L{x} {y}" stroke="{C[5]}" stroke-width="2.4"/>' for x, y in ((-20, -10), (0, -20), (20, -10)))
    return (stems + "".join(art.leaf(x, y, 22, a, C[5]) for x, y, a in ((-18, 4, -150), (18, 4, -30), (-9, -20, -120), (9, -20, -60))) + art.rose(-19, -11, 13, C[3]) + art.rose(19, -11, 13, C[3]) + art.rose(0, -20, 16, C[2]) + art.flower(-6, 0, 9, C[4]) + art.flower(9, 1, 8, C[4])
            + f'<path d="M-15 12 Q0 20 15 12 L7 44 H-7Z" fill="#fff" stroke="{GOLD}" stroke-width="1.6"/><path d="M-8 26 Q0 30 8 26" stroke="{C[2]}" stroke-width="4" fill="none"/>')


def _camera():
    return (f'<path d="M-38 -16 q0 -6 6 -6 H-17 L-11 -32 H11 L17 -22 H32 q6 0 6 6 V22 q0 6 -6 6 H-32 q-6 0 -6 -6Z" fill="{DEEP}"/><path d="M-38 -10 H38 V-4 H-38Z" fill="{C[3]}"/><circle cy="4" r="18" fill="#fff"/><circle cy="4" r="13.5" fill="{C[2]}"/><circle cy="4" r="7" fill="{DEEP}"/><circle cx="-4" cy="0" r="2.6" fill="#fff"/><circle cx="28" cy="-15" r="2.6" fill="#fff"/>' + art.spark(32, -38, 9, GOLD))


def _grapes():
    out = art.leaf(2, -30, 26, -16, "#52B788") + art.leaf(-2, -30, 24, 196, "#6CC79B") + '<path d="M0 -26 q-1 -12 7 -18" stroke="#7A5230" stroke-width="3" fill="none" stroke-linecap="round"/>'
    for k, n in enumerate((4, 3, 2, 1)):
        out += "".join(f'<circle cx="{(i - (n - 1) / 2) * 17:.1f}" cy="{-15 + k * 15}" r="9.2" fill="{C[2]}"/><circle cx="{(i - (n - 1) / 2) * 17 - 3:.1f}" cy="{-18 + k * 15}" r="2.3" fill="#fff" opacity=".7"/>' for i in range(n))
    return out


def _envelope():
    heart = f'<path d="M0 -3 C-13 -11 -11 -21 -5 -21 C-2 -21 0 -18 0 -17 C0 -18 2 -21 5 -21 C11 -21 13 -11 0 -3Z" fill="{C[3]}"/>'
    return f'<path d="M-38 -10 L0 -34 L38 -10 V32 H-38Z" fill="{C[4]}"/><rect x="-28" y="-26" width="56" height="44" rx="3" fill="#fff"/>{heart}<path d="M-38 -10 L0 16 L38 -10 V32 H-38Z" fill="{C[2]}"/><path d="M-38 32 L-6 11 M38 32 L6 11" stroke="#fff" stroke-width="1.6" opacity=".7"/>'


MOTIFS = {"yearend": _glasses(), "christmas": _wreath(), "newyear": _sunrise(), "birthday": _cake(), "wedding": _rings(), "congrats": _laurel(), "thanks": _bouquet(), "photo": _camera(), "praise": _grapes(), "invite": _envelope()}


def _minimal():
    corner = f'<path d="M0 46 V0 H46 M12 46 Q12 12 46 12" fill="none" stroke="{GOLD}" stroke-width="2.4"/><circle cx="12" cy="12" r="4" fill="{GOLD}"/>'
    corners = "".join(f'<g transform="translate({x} {y}) scale({a} {b})">{corner}</g>' for x, y, a, b in ((58, 58, 1, 1), (742, 58, -1, 1), (58, 942, 1, -1), (742, 942, -1, -1)))
    return (f'<rect width="800" height="1000" fill="{PALE}"/><path d="M116 58 H684 M116 942 H684 M58 116 V884 M742 116 V884" stroke="{GOLD}" stroke-width="1.6"/>{corners}[[M 400 235 2.3]]'
            f'<path d="M290 752 H382 M418 752 H510" stroke="{GOLD}" stroke-width="1.8"/><path d="M400 743 l9 9 l-9 9 l-9 -9Z" fill="{C[2]}"/>')


def _arch():
    rand, dots = random.Random(5), ""
    for row in range(11):
        for col in range(9):
            x, y = 50 + col * 88 + row % 2 * 44, 36 + row * 94
            dots += art.spark(x, y, 11, C[3], .5) if (row + col) % 2 else f'<circle cx="{x}" cy="{y}" r="4" fill="{C[2]}" opacity=".7"/>'
    path = "M122 1000 V430 A278 278 0 0 1 678 430 V1000Z"
    return (f'<rect width="800" height="1000" fill="{DEEP}"/>{dots}<path d="{path}" fill="{PALE}"/><path d="M144 1000 V430 A256 256 0 0 1 656 430 V1000" fill="none" stroke="{GOLD}" stroke-width="2.4"/>[[M 400 318 2.3]]')


def _typo():
    size, out = 200, f'<rect width="800" height="1000" fill="{DEEP}"/>'
    shapes = {"q": lambda c: f'<path d="M0 0 H200 A200 200 0 0 1 0 200Z" fill="{c}"/>', "o": lambda c: f'<circle cx="100" cy="100" r="72" fill="{c}"/>', "h": lambda c: f'<path d="M0 100 A100 100 0 0 1 200 100Z M0 200 A100 100 0 0 1 200 200Z" fill="{c}"/>',
              "s": lambda c: "".join(f'<rect y="{y}" width="200" height="20" fill="{c}"/>' for y in range(10, 200, 40)), "d": lambda c: "".join(f'<circle cx="{x}" cy="{y}" r="11" fill="{c}"/>' for x in range(34, 200, 44) for y in range(34, 200, 44)), "x": lambda c: art.spark(100, 100, 88, c)}
    plan = [("q", 2, 3, 0), ("M", PALE, 0, 0), ("s", 4, 2, 0), ("o", 3, 5, 0), ("d", 3, 4, 0), ("h", 2, 3, 90), ("x", 3, 2, 0), ("q", 4, PALE, 180), ("h", 4, 2, 0), ("q", 3, 4, 270), ("M", PALE, 0, 0), ("s", 2, 3, 90)]
    color = lambda v: v if isinstance(v, str) else C[v]
    for i, (kind, a, b, turn) in enumerate(plan):
        x, y = i % 4 * size, i // 4 * size
        if kind == "M":
            out += f'<rect x="{x}" y="{y}" width="200" height="200" fill="{PALE}"/>[[M {x + 100} {y + 100} 1.6]]'
        else:                                                        # a는 도형, b는 바탕의 색
            out += f'<g transform="translate({x} {y})"><rect width="200" height="200" fill="{color(b)}"/><g transform="rotate({turn} 100 100)">{shapes[kind](color(a))}</g></g>'
    return out + f'<rect y="600" width="800" height="7" fill="{PALE}"/>'


def _photo():
    return (f'<rect width="800" height="1000" fill="{PALE}"/><rect x="48" y="48" width="704" height="590" rx="10" fill="{C[3]}" opacity=".4"/><g transform="translate(400 330)" fill="#fff"><path d="M-78 -36 h34 l16 -24 h56 l16 24 h34 q12 0 12 12 v84 q0 12 -12 12 h-156 q-12 0 -12 -12 v-84 q0 -12 12 -12Z"/><circle cy="16" r="33" fill="{C[2]}"/><circle cy="16" r="18" fill="#fff"/></g>'
            f'<path d="M48 962 H752" stroke="{GOLD}" stroke-width="2"/>')


def _letter():
    stripes = "".join(f'<path d="M{x} 0 H{x + 40} L{x - 960} 1000 H{x - 1000}Z" fill="{C[2 + i % 2]}"/>' for i, x in enumerate(range(0, 1840, 80)))
    lines = "".join(f'<path d="M110 {y} H690" stroke="{DEEP}" stroke-opacity=".13" stroke-width="2"/>' for y in range(300, 800, 74))
    return f'<rect width="800" height="1000" fill="#fff"/>{stripes}<rect x="38" y="38" width="724" height="924" fill="{PALE}"/>{lines}<rect x="586" y="78" width="130" height="152" fill="#fff" stroke="{DEEP}" stroke-opacity=".35" stroke-width="3" stroke-dasharray="8 7"/>[[M 651 153 1.15]]<g fill="none" stroke="{DEEP}" stroke-opacity=".28" stroke-width="3"><circle cx="560" cy="172" r="46"/><path d="M430 150 q22 -12 44 0 t44 0 M430 172 q22 -12 44 0 t44 0 M430 194 q22 -12 44 0 t44 0"/></g>'


FRAMES = {"minimal": ("미니멀", _minimal()), "arch": ("아치", _arch()), "typo": ("타이포", _typo()), "photo": ("사진", _photo()), "letter": ("편지", _letter())}


def tones(colors):
    """색 묶음에서 짙은 색과 옅은 종이색을 고른다"""
    def rgb(c):
        return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    light = lambda c: sum(v * w for v, w in zip(rgb(c), (.3, .59, .11)))
    deep = min(colors, key=light)
    pale = max((colors[0], colors[1], colors[6]), key=light)
    if light(pale) < 205:
        pale = "#FBF8F1"
    return colors + [deep, "#" + "".join(f"{round(v + (253 - v) * .55):02X}" for v in rgb(pale))]
