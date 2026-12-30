"""모임 하나의 설정과 계산. 날짜, 인원, 예산, 장소가 모두 설정값(dict)이고, 돈과 시간은 AI가 아니라 여기서 계산한다"""
import math
import re
from datetime import date, datetime, timedelta

THEMES = {"xmas": "🎄 연말/크리스마스", "celebrate": "🎉 축하/행사", "party": "⚡ 친목/번개", "study": "📚 스터디/갓생"}
MAX_PEOPLE, MAX_ROWS = 100, 30

# 새 모임에 넣어 두는 예시. 화면에서 예시 값이라고 알리고 고치게 한다
SAMPLE_ITEMS = [
    {"name": "모임용품", "price": 15000, "shops": "다이소", "refundable": True, "must": True},
    {"name": "케이크", "price": 30000, "shops": "카페", "refundable": False, "must": True},
    {"name": "종이컵", "price": 3000, "shops": "다이소, 편의점", "refundable": True, "must": False},
    {"name": "과자", "price": 10000, "shops": "편의점, 다이소", "refundable": True, "must": False},
]
SAMPLE_FOODS = [
    {"name": "피자", "unit": "판", "serves": 3, "delivery_price": 25000, "delivery_min": 40, "pickup_price": 20000, "pickup_min": 30},
    {"name": "치킨", "unit": "마리", "serves": 2, "delivery_price": 22000, "delivery_min": 60, "pickup_price": 20000, "pickup_min": 30},
]


# 연말 파티판의 처음 값: 원래 파티에서 쓰던 물건, 음식, 역할
YEAREND_ITEMS = [{"name": n, "price": p, "shops": s, "refundable": r, "must": m} for n, p, s, r, m in (
    ("파티용품", 15000, "다이소", True, True), ("홀케이크", 30000, "카페", False, True), ("조각 케이크", 7000, "카페", False, False), ("종이컵", 3000, "다이소, 편의점", True, False),
    ("얼음컵", 1500, "편의점", False, False), ("과자", 10000, "편의점, 다이소", True, False), ("음료수", 2000, "편의점", True, False), ("아이스크림", 3000, "편의점", False, False))]
YEAREND_FOODS = [
    {"name": "피자", "unit": "판", "serves": 3, "delivery_price": 25000, "delivery_min": 40, "pickup_price": 17500, "pickup_min": 30},
    {"name": "치킨", "unit": "마리", "serves": 2, "delivery_price": 22000, "delivery_min": 60, "pickup_price": 22000, "pickup_min": 30},
    {"name": "초밥", "unit": "인분", "serves": 1, "delivery_price": 30000, "delivery_min": 30, "pickup_price": 15000, "pickup_min": 20},
]
YEAREND_ROLES = ["케이크", "배달 주문", "음료", "파티 용품", "정리", "총무"]


def new_settings(title, day, start, end, place, city, people, fee, yearend=False):
    first = to_minutes(start)
    items, foods = (YEAREND_ITEMS, YEAREND_FOODS) if yearend else (SAMPLE_ITEMS, SAMPLE_FOODS)
    return {"title": title, "day": day.isoformat(), "start": start, "end": end, "place": place, "city": city, "map_url": "",
            "people": people, "fee": fee, "support": 0, "room": 0, "theme": "xmas" if day.month == 12 else "party",
            "members": [f"멤버{i}" for i in range(1, people + 1)], "roles": list(YEAREND_ROLES) if yearend else ["음식", "준비물", "정리", "총무"],
            "diet": "", "notes": "", "order_at": to_clock(first - 10), "meal_by": to_clock(first + 60), "travel_min": 10,
            "items": [dict(i) for i in items], "foods": [dict(f) for f in foods]}


# ------------------------------------------------------------ 시간
def to_minutes(clock):
    hour, minute = map(int, clock.split(":"))
    return hour * 60 + minute


def to_clock(minutes):
    return f"{minutes // 60 % 24:02d}:{minutes % 60:02d}"


def korean_clock(clock):
    hour, minute = map(int, clock.split(":"))
    return f"{'오전' if hour < 12 else '오후'} {hour % 12 or 12}시" + (f" {minute}분" if minute else "")


def day_of(s):
    return date.fromisoformat(s["day"])


def korean_day(s):
    d = day_of(s)
    return f"{d.year}년 {d.month}월 {d.day}일 {'월화수목금토일'[d.weekday()]}요일"


def when(s):
    next_day = "다음 날 " if to_minutes(s["end"]) <= to_minutes(s["start"]) else ""
    return f"{korean_day(s)} {korean_clock(s['start'])}~{next_day}{korean_clock(s['end'])}"


def hours(s):
    """날씨를 볼 시각: 시작 한 시간 전부터 끝까지. 자정을 넘으면 24 이상이 된다"""
    start, end = to_minutes(s["start"]), to_minutes(s["end"])
    if end <= start:
        end += 24 * 60
    return range(max(0, start // 60 - 1), math.ceil(end / 60) + 1)


# ------------------------------------------------------------ 돈
def collected(s):
    return s["fee"] * s["people"] + s["support"]


def budget(s):
    return collected(s) - s["room"]


def split_cost(s, total):
    """총액을 넣으면 남은 회비로 모자라는 돈과 한 사람당 더 낼 돈을 계산한다 (100원 단위 올림)"""
    if total < 0:
        return {"error": "총액은 0원 이상이어야 한다"}
    short = max(0, total - budget(s))
    return {"total": total, "budget": budget(s), "short": short, "people": s["people"],
            "per_person": math.ceil(short / s["people"] / 100) * 100}


def food_options(s):
    """음식마다 배달과 픽업을 비교한다: 몇 개, 얼마, 언제 도착, 시간과 예산에 맞는가"""
    order, start, limit = to_minutes(s["order_at"]), to_minutes(s["start"]), to_minutes(s["meal_by"])
    start += 24 * 60 if start < order - 12 * 60 else 0                       # 자정 근처 모임
    limit += 24 * 60 if limit < start else 0
    out = []
    for f in s["foods"]:
        count = math.ceil(s["people"] / f["serves"])
        for way, price, minutes in (("배달", f["delivery_price"], f["delivery_min"]),
                                    ("픽업", f["pickup_price"], f["pickup_min"] + s["travel_min"])):
            if price:
                arrive = order + minutes
                out.append({"food": f["name"], "way": way, "count": f"{count}{f['unit']}", "n": count, "unit": f["unit"], "price": price, "serves": f["serves"], "total": price * count, "arrive": to_clock(arrive),
                            "in_time": start <= arrive <= limit, "in_budget": price * count <= budget(s)})
    return out


def option_text(o):
    return (f"{o['food']} {o['way']} {o['count']} {o['total']:,}원, {korean_clock(o['arrive'])} 도착"
            f" ({'시간 맞음' if o['in_time'] else '시간 안 맞음'}, {'예산 안' if o['in_budget'] else '예산 넘음'})")


# ------------------------------------------------------------ AI와 사람이 함께 보는 정보
def item_text(i):
    return f"{i['name']} {i['price']:,}원 ({i['shops'] or '파는 곳 모름'}, 환불 {'됨' if i['refundable'] else '안 됨'})"


def info(s, owners=None):
    """주제별 정보. 설정에 있는 것만 넣고, 없는 것은 모른다고 적어 지어내지 않게 한다"""
    return {
        "일정과 장소": f"{s['title']}: {when(s)}, 장소는 {s['place']} ({s['city']}).",
        "인원과 음식 주의": f"모두 {s['people']}명이 온다. 못 먹는 음식과 주의할 점: {s['diet'] or '적어 둔 것이 없다'}.",
        "예산": (f"처음 회비는 {collected(s):,}원(한 사람당 {s['fee']:,}원씩 {s['people']}명, 지원금 {s['support']:,}원)이고, "
               f"장소 대여비로 {s['room']:,}원을 냈다. 남은 예산은 {budget(s):,}원이다. 대여비는 이미 뺐으니 다시 빼지 않는다."),
        "배달과 픽업": (f"주문은 {korean_clock(s['order_at'])}에 하고, {korean_clock(s['start'])}부터 {korean_clock(s['meal_by'])} 사이에 도착해야 한다. "
                   + (" / ".join(option_text(o) for o in food_options(s)) or "적어 둔 음식이 없다")),
        "준비물 가격": ", ".join(item_text(i) for i in s["items"]) or "적어 둔 물건이 없다",
        "역할 담당": ", ".join(f"{role}: {name}" for role, name in (owners or {}).items()) or "아직 정하지 않았다",
        "그 밖의 안내": s["notes"] or "적어 둔 것이 없다",
    }


def facts(s, owners=None):
    return "\n".join(f"- {topic}: {text}" for topic, text in info(s, owners).items())


# ------------------------------------------------------------ 검사
def _number(value, low, high, name, problems):
    try:
        number = int(value)
        if low <= number <= high:
            return number
    except (TypeError, ValueError, OverflowError):
        pass
    problems.append(f"{name}: {low:,}~{high:,} 사이의 숫자를 넣어 주세요.")
    return low


def _text(value, size):
    return "" if value is None or value != value else re.sub(r"\s+", " ", str(value)).strip()[:size]      # value != value: 빈 칸(NaN)


def _unique(names, label, problems):
    twice = sorted({n for n in names if names.count(n) > 1})
    if twice:
        problems.append(f"{label}: 이름이 겹칩니다 ({', '.join(twice)}).")


def clean(raw):
    """화면에서 받은 설정을 정리하고 검사한다. (설정, 문제 목록)을 돌려준다"""
    p = []
    s = {k: _text(raw[k], size) for k, size in (("title", 40), ("place", 60), ("city", 40), ("map_url", 300))}
    s |= {"diet": str(raw["diet"] or "").strip()[:300], "notes": str(raw["notes"] or "").strip()[:800]}
    for key, label in (("title", "모임 이름"), ("place", "장소"), ("city", "지역")):
        if not s[key]:
            p.append(f"{label}: 빈칸입니다.")
    if s["map_url"] and not re.match(r"https?://[^\s]+$", s["map_url"]):
        p.append("지도 링크: http:// 또는 https://로 시작하는 주소를 넣어 주세요.")
    for key in ("start", "end", "order_at", "meal_by"):
        s[key] = raw[key]
        datetime.strptime(raw[key], "%H:%M")
    s["day"] = date.fromisoformat(raw["day"]).isoformat()
    if s["start"] == s["end"]:
        p.append("시간: 시작과 끝이 같습니다.")
    s["people"] = _number(raw["people"], 1, MAX_PEOPLE, "인원", p)
    for key, label in (("fee", "한 사람당 회비"), ("support", "지원금"), ("room", "장소 대여비")):
        s[key] = _number(raw[key], 0, 100_000_000, label, p)
    s["travel_min"] = _number(raw["travel_min"], 0, 600, "픽업 오가는 시간", p)
    s["theme"] = raw["theme"] if raw["theme"] in THEMES else "party"
    for key, label in (("members", "멤버"), ("roles", "역할")):
        s[key] = [n for n in (_text(v, 20) for v in raw[key]) if n][:MAX_PEOPLE if key == "members" else MAX_ROWS]
        _unique(s[key], label, p)
    if not s["roles"]:
        p.append("역할: 한 개 이상 적어 주세요.")
    if any("+" in r for r in s["roles"]):
        p.append("역할: 이름에 + 기호는 쓸 수 없습니다.")

    s["items"], s["foods"] = [], []
    for row in raw["items"][:MAX_ROWS]:
        if name := _text(row.get("name"), 20):
            s["items"].append({"name": name, "price": _number(row.get("price"), 0, 100_000_000, f"준비물 '{name}' 가격", p),
                               "shops": _text(row.get("shops"), 60), "refundable": row.get("refundable") is True or row.get("refundable") == 1,
                               "must": row.get("must") is True or row.get("must") == 1})
    for row in raw["foods"][:MAX_ROWS]:
        if name := _text(row.get("name"), 20):
            f = {"name": name, "unit": _text(row.get("unit"), 5) or "개", "serves": _number(row.get("serves"), 1, 100, f"음식 '{name}' 몇 인분", p)}
            for way, label in (("delivery", "배달"), ("pickup", "픽업")):
                for part, high in (("price", 100_000_000), ("min", 600)):
                    value = row.get(f"{way}_{part}")
                    f[f"{way}_{part}"] = 0 if value is None or value != value else _number(value, 0, high, f"음식 '{name}' {label}", p)
            s["foods"].append(f)
    _unique([i["name"] for i in s["items"]], "준비물", p)
    _unique([f["name"] for f in s["foods"]], "음식", p)
    return s, p


def shops_of(item):
    return [shop.strip() for shop in item["shops"].split(",") if shop.strip()]


def forecast_open_day(s):
    """예보가 나오기 시작하는 날 (약 2주 전)"""
    return day_of(s) - timedelta(days=14)
