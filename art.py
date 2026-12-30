"""그림: 카드의 배경과 스티커를 SVG 코드로 그린다. 이미지 파일을 가져다 쓰지 않는다
카드 그림의 색은 {{0}}~{{5}} 자리에 나중에 채운다"""
import math
import random


def svg(width, height, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">{body}</svg>'


# ------------------------------------------------------------ 작은 그림들
def petals(x, y, r, count, size, color, turn=0, opacity=1):
    return "".join(f'<ellipse cx="{x}" cy="{y - r:.1f}" rx="{size:.1f}" ry="{size * 1.35:.1f}" fill="{color}" opacity="{opacity}" '
                   f'transform="rotate({turn + i * 360 / count:.0f} {x} {y})"/>' for i in range(count))


def flower(x, y, r, color, heart="#F6C945"):
    """겹꽃: 바깥 잎, 밝은 안쪽 잎, 꽃술"""
    if r < 20:
        return petals(round(x), round(y), r * .5, 5, r * .36, color) + f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r * .26:.1f}" fill="{heart}"/>'
    dots = "".join(f'<circle cx="{x + math.cos(a) * r * .17:.1f}" cy="{y + math.sin(a) * r * .17:.1f}" r="{r * .045:.1f}" fill="#fff" opacity=".8"/>' for a in [i * math.pi / 3 for i in range(6)])
    return (petals(x, y, r * .62, 8, r * .3, color) + petals(x, y, r * .62, 8, r * .3, "#000", opacity=.05) + petals(x, y, r * .55, 8, r * .27, color, 22)
            + petals(x, y, r * .4, 6, r * .22, "#fff", 10, .38) + f'<circle cx="{x}" cy="{y}" r="{r * .24:.1f}" fill="{heart}"/>' + dots)


def rose(x, y, r, color):
    """장미: 둥근 잎을 겹겹이 돌려 그린다"""
    out = petals(x, y, r * .55, 6, r * .46, color) + petals(x, y, r * .55, 6, r * .46, "#fff", 30, .16)
    for k, (size, light) in enumerate(((.68, .12), (.5, .2), (.33, .28))):
        out += f'<circle cx="{x}" cy="{y}" r="{r * size:.1f}" fill="{color}"/><circle cx="{x}" cy="{y}" r="{r * size:.1f}" fill="#fff" opacity="{light}"/>'
        out += f'<path d="M{x - r * size * .8:.1f} {y} A{r * size * .8:.1f} {r * size * .8:.1f} 0 0 1 {x + r * size * .5:.1f} {y - r * size * .6:.1f}" stroke="#000" stroke-opacity=".13" stroke-width="{r * .05:.1f}" fill="none" stroke-linecap="round" transform="rotate({k * 115} {x} {y})"/>'
    return out


def leaf(x, y, length, angle, color):
    w = length * .3
    return (f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle:.0f})"><path d="M0 0 C{length * .25:.1f} {-w:.1f} {length * .75:.1f} {-w:.1f} {length:.1f} 0 C{length * .75:.1f} {w:.1f} {length * .25:.1f} {w:.1f} 0 0Z" fill="{color}"/>'
            f'<path d="M0 0 L{length * .9:.1f} 0" stroke="#fff" stroke-opacity=".35" stroke-width="1.5"/></g>')


def sprig(x, y, angle, size, color, count=6):
    """잎이 양쪽에 달린 가지"""
    out = f'<path d="M0 0 Q{size * .5:.0f} {-size * .12:.0f} {size} 0" stroke="{color}" stroke-width="3" fill="none"/>'
    for i in range(1, count + 1):
        t = i / (count + .3)
        out += leaf(size * t, -size * .24 * t * (1 - t), size * .24, -48, color) + leaf(size * t, -size * .24 * t * (1 - t), size * .24, 48, color)
    return f'<g transform="translate({x} {y}) rotate({angle})">{out}</g>'


def pine(x, y, angle, size, color):
    """솔가지"""
    out = f'<path d="M0 0 L{size} 0" stroke="#6B4423" stroke-width="5" stroke-linecap="round"/>'
    for i in range(int(size / 6)):
        at = 6 + i * 6
        reach = size * .3 * (1 - at / size * .75)
        out += f'<path d="M{at} 0 l{reach * .75:.0f} {-reach:.0f} M{at} 0 l{reach * .75:.0f} {reach:.0f}" stroke="{color}" stroke-width="4" stroke-linecap="round"/>'
    return f'<g transform="translate({x} {y}) rotate({angle})">{out}</g>'


def bauble(x, y, r, color, string=30):
    return (f'<path d="M{x} {y - r - string} V{y - r}" stroke="#E7C873" stroke-width="2"/><rect x="{x - r * .22:.1f}" y="{y - r * 1.2:.1f}" width="{r * .44:.1f}" height="{r * .3:.1f}" rx="2" fill="#E7C873"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/><path d="M{x - r} {y} A{r} {r} 0 0 0 {x + r} {y} A{r} {r * .72:.1f} 0 0 1 {x - r} {y}Z" fill="#000" opacity=".14"/>'
            f'<ellipse cx="{x - r * .35:.1f}" cy="{y - r * .42:.1f}" rx="{r * .2:.1f}" ry="{r * .28:.1f}" fill="#fff" opacity=".65" transform="rotate(35 {x - r * .35:.1f} {y - r * .42:.1f})"/>')


def balloon(x, y, r, color, tail=150, sway=20):
    return (f'<path d="M{x} {y + r * 1.2:.0f} q{sway} {tail * .35:.0f} 0 {tail * .6:.0f} t0 {tail * .4:.0f}" stroke="#8A7F8D" stroke-opacity=".55" stroke-width="2" fill="none"/>'
            f'<path d="M{x - r * .13:.1f} {y + r * 1.3:.1f} L{x} {y + r * 1.12:.1f} L{x + r * .13:.1f} {y + r * 1.3:.1f}Z" fill="{color}"/><ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r * 1.18:.1f}" fill="{color}"/>'
            f'<path d="M{x - r * .55:.1f} {y + r * .95:.1f} A{r} {r * 1.18:.1f} 0 0 0 {x + r * .97:.1f} {y - r * .25:.1f} A{r * 1.1:.1f} {r * 1.2:.1f} 0 0 1 {x - r * .55:.1f} {y + r * .95:.1f}Z" fill="#000" opacity=".09"/>'
            f'<ellipse cx="{x - r * .38:.1f}" cy="{y - r * .5:.1f}" rx="{r * .16:.1f}" ry="{r * .3:.1f}" fill="#fff" opacity=".6" transform="rotate(28 {x - r * .38:.1f} {y - r * .5:.1f})"/>')


def star(x, y, r, color, turn=0, opacity=1):
    points = " ".join(f"{x + math.sin(i * math.pi / 5) * (r if i % 2 == 0 else r * .45):.1f},{y - math.cos(i * math.pi / 5) * (r if i % 2 == 0 else r * .45):.1f}" for i in range(10))
    return f'<polygon points="{points}" fill="{color}" opacity="{opacity}" stroke="{color}" stroke-width="{r * .15:.1f}" stroke-linejoin="round" transform="rotate({turn} {x} {y})"/>'


def spark(x, y, r, color, opacity=1):
    q = r * .14
    return f'<path d="M{x} {y - r} Q{x + q:.1f} {y - q:.1f} {x + r} {y} Q{x + q:.1f} {y + q:.1f} {x} {y + r} Q{x - q:.1f} {y + q:.1f} {x - r} {y} Q{x - q:.1f} {y - q:.1f} {x} {y - r}Z" fill="{color}" opacity="{opacity}"/>'


def firework(x, y, r, color, rays=18):
    out = f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" opacity=".1"/>'
    for i in range(rays):
        a = i * 2 * math.pi / rays
        long = r if i % 2 == 0 else r * .7
        c, s = math.cos(a), math.sin(a)
        out += (f'<path d="M{x + c * r * .22:.1f} {y + s * r * .22:.1f} L{x + c * long * .86:.1f} {y + s * long * .86:.1f}" stroke="{color}" stroke-width="{max(2, r * .03):.1f}" stroke-linecap="round" opacity=".85"/>'
                f'<circle cx="{x + c * long:.1f}" cy="{y + s * long:.1f}" r="{max(2.5, r * .045):.1f}" fill="#FFF6D6"/>')
    return out


def confetti(rand, width, height, colors, count, keep=None):
    """keep(x, y)가 참인 곳에만 뿌린다"""
    out = ""
    for _ in range(count):
        x, y, turn, c = rand.uniform(0, width), rand.uniform(0, height), rand.randint(0, 180), rand.choice(colors)
        if keep and not keep(x, y):
            continue
        shape = rand.randrange(3)
        out += (f'<rect x="{x:.0f}" y="{y:.0f}" width="9" height="16" rx="2" fill="{c}" transform="rotate({turn} {x:.0f} {y:.0f})"/>' if shape == 0 else
                f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5.5" fill="{c}"/>' if shape == 1 else
                f'<path d="M{x:.0f} {y:.0f} q7 -10 14 0 t14 0" stroke="{c}" stroke-width="4" fill="none" stroke-linecap="round" transform="rotate({turn} {x:.0f} {y:.0f})"/>')
    return out


def bunting(width, top, sag, colors, flags, size):
    """삼각 깃발 줄"""
    y = lambda x: top + sag * 4 * (x / width) * (1 - x / width)
    out = f'<path d="M0 {top} Q{width / 2} {top + sag * 2} {width} {top}" stroke="#A58F78" stroke-width="3" fill="none"/>'
    step = width / flags
    for i in range(flags):
        a, b = i * step + step * .08, (i + 1) * step - step * .08
        out += (f'<path d="M{a:.1f} {y(a):.1f} L{b:.1f} {y(b):.1f} L{(a + b) / 2:.1f} {(y(a) + y(b)) / 2 + size:.1f}Z" fill="{colors[i % len(colors)]}"/>'
                f'<path d="M{(a + b) / 2:.1f} {(y(a) + y(b)) / 2:.1f} L{b:.1f} {y(b):.1f} L{(a + b) / 2:.1f} {(y(a) + y(b)) / 2 + size:.1f}Z" fill="#000" opacity=".05"/>')
    return out


def cloud(x, y, size, color="#fff", opacity=.9):
    return "".join(f'<ellipse cx="{x + dx * size:.0f}" cy="{y + dy * size:.0f}" rx="{rx * size:.0f}" ry="{ry * size:.0f}" fill="{color}" opacity="{opacity}"/>' for dx, dy, rx, ry in
                   ((0, 0, 1, .28), (-.35, -.2, .42, .34), (.22, -.28, .5, .42), (.62, -.08, .36, .24)))


def ridge(width, base, height, bumps, color, seed, bottom):
    """부드러운 산줄기"""
    rand = random.Random(seed)
    step = width / bumps
    points = [(i * step, base - height * rand.uniform(.35, 1) * (1 if i % 2 else .35)) for i in range(bumps + 1)]
    d = f"M0 {bottom} L0 {points[0][1]:.0f}"
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        d += f" C{x1 + step * .5:.0f} {y1:.0f} {x2 - step * .5:.0f} {y2:.0f} {x2:.0f} {y2:.0f}"
    return f'<path d="{d} L{width} {bottom}Z" fill="{color}"/>'


def tree(x, y, h, color):
    out = f'<rect x="{x - h * .04:.0f}" y="{y - h * .12:.0f}" width="{h * .08:.0f}" height="{h * .14:.0f}" fill="#4A3221"/>'
    for w, top, bottom in ((.36, .5, .1), (.29, .74, .33), (.2, 1, .58)):
        out += (f'<path d="M{x} {y - h * top:.0f} L{x + h * w:.0f} {y - h * bottom:.0f} Q{x} {y - h * (bottom - .07):.0f} {x - h * w:.0f} {y - h * bottom:.0f}Z" fill="{color}"/>'
                f'<path d="M{x} {y - h * top:.0f} L{x + h * w * .45:.0f} {y - h * (top - (top - bottom) * .45):.0f} Q{x} {y - h * (top - (top - bottom) * .36):.0f} {x - h * w * .45:.0f} {y - h * (top - (top - bottom) * .45):.0f}Z" fill="#fff" opacity=".88"/>')
    return out


# ------------------------------------------------------------ 카드 (800 x 1000). 가운데는 글을 쓰게 비워 둔다
def card(topic):
    rand = random.Random(topic)
    edge = lambda x, y: y < 215 or y > 815 or x < 90 or x > 710
    base = '<defs><linearGradient id="b" x2="0" y2="1"><stop stop-color="{{0}}"/><stop offset="1" stop-color="{{1}}"/></linearGradient></defs><rect width="800" height="1000" fill="url(#b)"/>'
    c = [f"{{{{{i}}}}}" for i in range(6)]
    if topic == "christmas":
        body = base + "".join(f'<circle cx="{rand.uniform(0, 800):.0f}" cy="{rand.uniform(0, 900):.0f}" r="{rand.uniform(1.5, 5):.1f}" fill="#fff" opacity="{rand.uniform(.25, .7):.2f}"/>' for _ in range(75))
        for x, y, a, size in ((-10, 40, 12, 250), (-10, 10, 40, 230), (30, -10, 72, 210), (170, -20, 40, 170), (810, 40, 168, 250), (810, 10, 140, 230), (770, -10, 108, 210), (630, -20, 140, 170), (400, -30, 60, 130), (400, -30, 120, 130)):
            body += pine(x, y, a, size, c[2])
        body += "".join(bauble(*b) for b in ((95, 190, 34, c[3], 60), (185, 130, 26, c[4], 60), (705, 190, 34, c[4], 60), (615, 130, 26, c[3], 60), (400, 105, 24, c[3], 50)))
        body += "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="{c[3]}"/><circle cx="{x - 3}" cy="{y - 3}" r="2.5" fill="#fff" opacity=".7"/>' for x, y in ((40, 62), (58, 78), (36, 84), (760, 62), (742, 78), (764, 84), (290, 34), (308, 46), (510, 34), (492, 46)))
        body += "".join(tree(x, y, h, c[2]) for x, y, h in ((70, 930, 190), (165, 945, 130), (640, 945, 140), (735, 930, 200))) + ridge(800, 965, 60, 4, "#E3EEF5", 5, 1000) + ridge(800, 990, 40, 5, "#fff", 8, 1000)
    elif topic == "yearend":
        body = base + "".join(f'<circle cx="{rand.uniform(0, 800):.0f}" cy="{rand.uniform(0, 780):.0f}" r="{rand.uniform(.8, 2.4):.1f}" fill="#fff" opacity=".6"/>' for _ in range(80))
        body += firework(150, 150, 118, c[2], 22) + firework(640, 130, 134, c[3], 24) + firework(395, 85, 70, c[4], 16) + firework(735, 330, 52, c[2], 14) + firework(60, 350, 48, c[4], 14)
        x = 0
        while x < 800:                                                     # 불 켜진 도시
            w, h = rand.randint(46, 92), rand.randint(70, 190)
            body += f'<rect x="{x}" y="{1000 - h}" width="{w}" height="{h}" fill="{c[5]}"/>'
            for wy in range(1000 - h + 14, 985, 22):
                for wx in range(x + 9, x + w - 12, 17):
                    if rand.random() < .55:
                        body += f'<rect x="{wx}" y="{wy}" width="8" height="11" rx="1" fill="{c[3]}" opacity="{rand.uniform(.5, 1):.2f}"/>'
            x += w + rand.randint(0, 6)
    elif topic == "newyear":
        body = base + "".join(f'<path d="M400 190 L{400 + math.cos(a) * 1100:.0f} {190 + math.sin(a) * 1100:.0f} L{400 + math.cos(a + .11) * 1100:.0f} {190 + math.sin(a + .11) * 1100:.0f}Z" fill="#fff" opacity=".12"/>' for a in [i * math.pi / 11 for i in range(22)])
        body += f'<circle cx="400" cy="150" r="128" fill="{c[2]}" opacity=".25"/><circle cx="400" cy="150" r="96" fill="{c[2]}"/>'
        body += cloud(130, 170, 95, opacity=.85) + cloud(660, 200, 105, opacity=.85) + cloud(330, 225, 70, opacity=.7)
        body += ridge(800, 885, 130, 5, c[3], 3, 1000) + ridge(800, 940, 105, 6, c[4], 6, 1000) + ridge(800, 985, 75, 5, c[5], 9, 1000)
        body += "".join(f'<path d="M{x} {y} q{s} {-s * .8:.0f} {s * 2} 0 q{s} {-s * .8:.0f} {s * 2} 0" stroke="{c[5]}" stroke-width="4" fill="none" stroke-linecap="round"/>' for x, y, s in ((560, 95, 10), (625, 70, 8), (180, 85, 9)))
    elif topic == "birthday":
        body = base + confetti(rand, 800, 1000, c[2:6], 110, edge) + bunting(800, 0, 45, c[2:6], 11, 66)
        body += "".join(balloon(*b) for b in ((70, 300, 50, c[2], 230, 20), (140, 215, 40, c[3], 260, -16), (735, 300, 50, c[4], 230, -20), (665, 215, 40, c[5], 260, 16)))
        body += (f'<ellipse cx="400" cy="978" rx="200" ry="16" fill="#000" opacity=".1"/><rect x="250" y="890" width="300" height="86" rx="12" fill="{c[2]}"/><rect x="295" y="828" width="210" height="72" rx="12" fill="#fff"/>'
                 f'<path d="M250 902 q0 -14 14 -14 h272 q14 0 14 14 v10 q-15 26 -30 0 t-30 0 t-30 0 t-30 0 t-30 0 t-30 0 t-30 0 t-30 0 t-30 0 t-30 0Z" fill="#fff"/><path d="M295 840 q0 -14 14 -14 h182 q14 0 14 14 v6 q-15 22 -30 0 t-30 0 t-30 0 t-30 0 t-30 0 t-30 0 t-30 0Z" fill="{c[3]}"/>')
        for i, x in enumerate((340, 380, 420, 460)):
            body += f'<rect x="{x - 5}" y="786" width="10" height="42" rx="3" fill="{c[2 + i % 4]}"/><path d="M{x} 756 q11 16 0 27 q-11 -11 0 -27Z" fill="#FFB52E"/><path d="M{x} 767 q5 8 0 14 q-5 -6 0 -14Z" fill="#FFF3B8"/>'
    elif topic == "wedding":
        body = base + '<rect x="42" y="42" width="716" height="916" rx="10" fill="none" stroke="{{5}}" stroke-width="3"/><rect x="54" y="54" width="692" height="892" rx="6" fill="none" stroke="{{5}}" stroke-width="1.2"/>'
        for x, y, angles in ((40, 50, (5, 32, 60, 88)), (760, 950, (185, 212, 240, 268))):
            body += "".join(sprig(x, y, a, 270, c[4], 8) for a in angles)
        body += "".join(f(x, y, r, color) for f, x, y, r, color in ((rose, 85, 95, 66, c[2]), (rose, 195, 70, 48, c[3]), (rose, 70, 210, 48, c[3]), (flower, 265, 110, 28, c[2]), (flower, 125, 275, 28, c[2]), (flower, 165, 160, 32, "#fff"),
                                                                 (rose, 715, 905, 66, c[2]), (rose, 605, 930, 48, c[3]), (rose, 730, 790, 48, c[3]), (flower, 535, 890, 28, c[2]), (flower, 675, 725, 28, c[2]), (flower, 635, 840, 32, "#fff")))
        body += f'<g fill="none" stroke="{c[5]}" stroke-width="9"><circle cx="380" cy="150" r="34"/><circle cx="424" cy="150" r="34"/></g><path d="M380 98 l12 12 l-12 13 l-12 -13Z" fill="#DFF3FF" stroke="{c[5]}" stroke-width="2"/>'
    elif topic == "congrats":
        body = base + "".join(f'<path d="M400 -60 L{x} 1000 L{x + 90} 1000Z" fill="#fff" opacity=".1"/>' for x in range(-250, 1000, 190)) + confetti(rand, 800, 1000, c[2:6], 190, edge)
        body += f'<path d="M352 190 L322 262 L356 250 L372 282 L398 206Z" fill="{c[4]}"/><path d="M448 190 L478 262 L444 250 L428 282 L402 206Z" fill="{c[4]}"/>' + petals(400, 142, 62, 14, 15, c[3]) + f'<circle cx="400" cy="142" r="64" fill="{c[2]}"/><circle cx="400" cy="142" r="51" fill="none" stroke="#fff" stroke-width="3" opacity=".7"/>' + star(400, 144, 34, "#fff")
        body += star(110, 130, 30, c[2], -15) + star(690, 130, 30, c[3], 15) + star(195, 205, 17, c[4], 10) + star(605, 205, 17, c[5], -10)
    elif topic == "thanks":
        body = base + "".join(flower(rand.uniform(0, 800), rand.uniform(20, 200), rand.uniform(8, 16), rand.choice(c[2:5])) for _ in range(14))
        body += "".join(sprig(400 + dx, 1010, a, size, c[5], 8) for dx, a, size in ((-60, -150, 330), (-30, -128, 250), (30, -52, 250), (60, -30, 330), (-160, -160, 260), (160, -20, 260), (0, -105, 190), (0, -75, 190)))
        body += "".join(f(x, y, r, color) for f, x, y, r, color in ((rose, 400, 930, 74, c[2]), (rose, 280, 950, 60, c[3]), (rose, 520, 950, 60, c[3]), (flower, 180, 930, 46, c[4]), (flower, 620, 930, 46, c[4]), (rose, 90, 965, 52, c[2]), (rose, 710, 965, 52, c[2]), (flower, 340, 862, 32, c[4]), (flower, 462, 862, 32, c[4]), (flower, 30, 900, 34, c[3]), (flower, 770, 900, 34, c[3])))
    elif topic == "photo":                                                 # 가운데 흰 폴라로이드. 사진을 얹으면 된다
        body = base + "".join(f'<path d="M0 {y} H800" stroke="{c[5]}" stroke-width="3" opacity=".18"/>' for y in range(80, 1000, 92))
        body += "".join(star(rand.uniform(20, 780), rand.choice([rand.uniform(20, 90), rand.uniform(910, 980)]), rand.uniform(9, 17), rand.choice(c[2:5]), rand.randint(-20, 20)) for _ in range(14))
        body += (f'<g transform="rotate(-2.5 400 480)"><rect x="112" y="112" width="590" height="770" rx="6" fill="#000" opacity=".16"/><rect x="100" y="100" width="600" height="770" rx="6" fill="#fff"/><rect x="138" y="138" width="524" height="420" fill="{c[2]}" opacity=".32"/>'
                 f'<path d="M330 318 h30 l14 -20 h52 l14 20 h30 q12 0 12 12 v76 q0 12 -12 12 h-140 q-12 0 -12 -12 v-76 q0 -12 12 -12Z" fill="#fff" opacity=".9"/><circle cx="400" cy="366" r="30" fill="{c[2]}"/><rect x="318" y="76" width="164" height="50" fill="{c[3]}" opacity=".88" transform="rotate(3 400 100)"/></g>')
    elif topic == "praise":                                                # 화이트보드나 칠판, 네 귀퉁이에 포도송이
        import scenes
        body = f'<rect width="800" height="1000" fill="{c[5]}"/><rect x="36" y="36" width="728" height="928" rx="14" fill="{c[0]}"/><rect x="36" y="36" width="728" height="928" rx="14" fill="none" stroke="#000" stroke-opacity=".12" stroke-width="5"/>'
        body += "".join(scenes.grapes(x, y, r, rows, c[2]) for x, y, r, rows in ((135, 130, 22, (3, 4, 3, 2, 1)), (672, 128, 17, (3, 4, 3, 2, 1))))
        body += scenes.rabbit(630, 950, scenes.GLASSES, ((-34, -50, -64, -88), (34, -52, 58, -18)), scenes.BAG) + star(110, 890, 26, c[3], -12) + star(180, 915, 17, c[4], 14) + spark(300, 905, 20, c[3])
    else:                                                                  # invite: 전구 켜진 저녁 정원
        body = base + "".join(f'<circle cx="{rand.uniform(0, 800):.0f}" cy="{rand.uniform(0, 600):.0f}" r="{rand.uniform(.8, 2.2):.1f}" fill="#fff" opacity=".5"/>' for _ in range(55))
        for top, sag in ((20, 95), (85, 80)):
            body += f'<path d="M0 {top} Q400 {top + sag * 2} 800 {top}" stroke="#2B2B33" stroke-opacity=".6" stroke-width="3" fill="none"/>'
            for i in range(1, 12):
                x = i * 800 / 12
                y = top + sag * 4 * (x / 800) * (1 - x / 800)
                body += f'<circle cx="{x:.0f}" cy="{y + 22:.0f}" r="26" fill="{c[2 + i % 3]}" opacity=".22"/><rect x="{x - 5:.0f}" y="{y:.0f}" width="10" height="10" fill="#2B2B33"/><path d="M{x - 9:.0f} {y + 10:.0f} h18 q5 16 -9 28 q-14 -12 -9 -28Z" fill="{c[2 + i % 3]}"/><ellipse cx="{x - 3:.0f}" cy="{y + 20:.0f}" rx="2.5" ry="6" fill="#fff" opacity=".7"/>'
        body += ridge(800, 930, 90, 5, c[5], 4, 1000) + ridge(800, 985, 60, 6, "#000", 7, 1000).replace('fill="#000"', 'fill="#000" opacity=".25"') + "".join(flower(rand.uniform(0, 800), rand.uniform(935, 990), rand.uniform(9, 18), rand.choice(c[2:5] + ["#fff"])) for _ in range(34))
    return svg(800, 1000, body)
