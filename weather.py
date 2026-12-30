"""모임 시간의 날씨: 대한민국 지역 이름을 좌표로 바꾸고(OpenStreetMap), 그곳의 예보를 받는다(Open-Meteo)"""
import threading
import time
from datetime import timedelta

import httpx

import party

CITY = {"서울": (37.57, 126.98), "부산": (35.18, 129.08), "대구": (35.87, 128.60), "인천": (37.46, 126.71), "광주": (35.16, 126.85),
        "대전": (36.35, 127.38), "울산": (35.54, 129.31), "제주": (33.50, 126.53), "강릉": (37.75, 128.88)}     # 자주 쓰는 도시는 묻지 않고 바로 쓴다
PLACE_URL = "https://nominatim.openstreetmap.org/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
RAIN_CHANCE, TOO_COLD, TOO_HOT, WINDY = 50, -10, 33, 30       # 이보다 나쁘면 배달을 권한다: 비·눈 확률(%), 체감온도(도), 바람(km/h)
_places, _forecasts, _place_lock, _last_search = {}, {}, threading.Lock(), 0.0


def _search_place(query):
    """지명 서비스에서 행정구역과 섬만 찾는다. 이름이 같은 곳이 여럿이면 모두 돌려준다"""
    global _last_search
    with _place_lock:                          # 무료 서비스라 서버 전체에서 1초에 한 번만 묻는다
        time.sleep(max(0, _last_search + 1.1 - time.monotonic()))
        _last_search = time.monotonic()
        r = httpx.get(PLACE_URL, timeout=8, headers={"User-Agent": "weather-lookup-example/1.0"}, params={
            "q": query, "countrycodes": "kr", "format": "jsonv2", "accept-language": "ko", "limit": 40})
    r.raise_for_status()
    last = query.split()[-1]
    rows = [p for p in r.json() if (p["category"], p["type"]) == ("boundary", "administrative") or p["category"] == "place"]
    rows = [p for p in rows if p["name"] == last or (p["place_rank"] <= 8 and p["name"][:1] == last[:1])]
    if last[-1] not in "읍면동리가":           # 시·군·구와 섬은 큰 곳을 먼저 고른다. 읍·면·동은 같은 이름이 많아 모두 남긴다
        rows = [p for p in rows if p["place_rank"] == min(r["place_rank"] for r in rows)]
    found = []
    for p in sorted(rows, key=lambda p: p["place_rank"]):
        lat, lon = float(p["lat"]), float(p["lon"])
        if all(abs(lat - f["lat"]) + abs(lon - f["lon"]) > .05 for f in found):
            name = " ".join(reversed([x for x in p["display_name"].split(", ") if x != "대한민국" and not x.isdigit()]))
            found.append({"name": name, "lat": lat, "lon": lon})
    return found


def find_place(city):
    city = " ".join(city.split())[:40]
    if city in CITY:
        return {"name": city, "lat": CITY[city][0], "lon": CITY[city][1]}
    if city in _places:
        return _places[city]
    if not city:
        return {"error": "지역 이름이 비어 있다"}
    queries = [city + "시", city + "군"]
    queries = queries + [city] if len(city.split()[-1]) <= 2 else [city] + queries
    try:
        found = next((rows for q in queries if (rows := _search_place(q))), [])
    except (httpx.HTTPError, KeyError, ValueError):
        return {"error": "지역을 찾는 서비스에 연결하지 못했다. 잠시 뒤에 다시 한다"}
    if not found:
        return {"error": f"'{city}'을(를) 찾지 못했다. 대한민국의 시·군·구나 읍·면·동 이름을 쓴다. 예: 전주, 대전 유성구 봉명동"}
    if len(found) > 1:
        return {"error": f"'{city}'은(는) 여러 곳이다. 앞에 시·군·구를 붙인다: {', '.join(p['name'] for p in found)}"}
    if len(_places) > 5000:
        _places.clear()
    _places[city] = found[0]
    return found[0]


def advise(rows):
    """픽업할지 배달할지는 AI가 아니라 코드가 정한다"""
    reasons = []
    if any(h["rain_chance"] >= RAIN_CHANCE or h["rain_mm"] > 0 or h["snow_cm"] > 0 for h in rows):
        reasons.append("비나 눈이 올 수 있다")
    if min(h["feels_like"] for h in rows) <= TOO_COLD:
        reasons.append(f"체감온도가 {TOO_COLD}도 이하다")
    if max(h["feels_like"] for h in rows) >= TOO_HOT:
        reasons.append(f"체감온도가 {TOO_HOT}도 이상이다")
    if max(h["wind_kmh"] for h in rows) >= WINDY:
        reasons.append("바람이 세다")
    return ("배달", ", ".join(reasons)) if reasons else ("픽업", "비나 눈 소식이 없고 걸을 만하다")


def forecast(s, city=None):
    """모임 시간의 예보. 같은 곳은 30분 동안 다시 묻지 않는다"""
    place = find_place(city or s["city"])
    if "error" in place:
        return place
    day, hours = party.day_of(s), party.hours(s)
    key = (place["lat"], place["lon"], day, hours)
    if key in _forecasts and time.monotonic() - _forecasts[key][0] < 1800:
        return _forecasts[key][1]
    try:
        r = httpx.get(WEATHER_URL, timeout=8, params={
            "latitude": place["lat"], "longitude": place["lon"], "timezone": "Asia/Seoul",
            "start_date": day, "end_date": day + timedelta(days=1 if max(hours) > 23 else 0),
            "hourly": "temperature_2m,apparent_temperature,precipitation_probability,precipitation,snowfall,wind_speed_10m"})
        if r.status_code == 400:
            return {"error": f"{party.korean_day(s)} 예보가 없다. 모임 약 2주 전({party.forecast_open_day(s)})부터 볼 수 있다"}
        r.raise_for_status()
        d = r.json()["hourly"]
        rows = [{"hour": h % 24, "temp": d["temperature_2m"][h], "feels_like": d["apparent_temperature"][h],
                 "rain_chance": d["precipitation_probability"][h] or 0, "rain_mm": d["precipitation"][h] or 0,
                 "snow_cm": d["snowfall"][h] or 0, "wind_kmh": d["wind_speed_10m"][h]} for h in hours]
        choice, reason = advise(rows)
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
        return {"error": "날씨 서비스에 연결하지 못했다. 잠시 뒤에 다시 한다"}
    out = {"city": place["name"], "date": str(day), "hours": rows, "recommend": choice, "reason": reason}
    if len(_forecasts) > 1000:
        _forecasts.clear()
    _forecasts[key] = (time.monotonic(), out)
    return out
