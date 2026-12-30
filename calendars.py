"""모임 일정을 각자의 캘린더에 넣기. 로그인 없이 구글은 링크로, 나머지는 일정 파일(.ics)로 넣는다"""
import hashlib
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import party

KST = timezone(timedelta(hours=9))


def times(s):
    """시작과 끝(UTC 표기). 끝이 시작보다 이르면 다음 날이다"""
    day = datetime.combine(party.day_of(s), datetime.min.time(), KST)
    start, end = party.to_minutes(s["start"]), party.to_minutes(s["end"])
    if end <= start:
        end += 24 * 60
    return [(day + timedelta(minutes=m)).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ") for m in (start, end)]


def details(s, link):
    return f"회비 {s['fee']:,}원\n모임 페이지: {link}"


def where(s):
    return f"{s['place']} ({s['city']})"


def google(s, link):
    return "https://calendar.google.com/calendar/render?" + urlencode({
        "action": "TEMPLATE", "text": s["title"], "dates": "/".join(times(s)), "location": where(s), "details": details(s, link), "ctz": "Asia/Seoul"})


def _escape(text):
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")


def _fold(line):
    """한 줄은 75바이트까지. 한글이 중간에 잘리지 않게 글자 단위로 나눈다"""
    rows, row = [], ""
    for ch in line:
        if len((row + ch).encode()) > 74:
            rows.append(row)
            row = " "
        row += ch
    return "\r\n".join(rows + [row])


def ics(s, link):
    start, end = times(s)
    uid = hashlib.sha256(link.encode()).hexdigest()[:32]        # 같은 모임은 늘 같은 번호
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//party_sharing//KO", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "BEGIN:VEVENT",
             f"UID:{uid}@party-sharing", f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}", f"DTSTART:{start}", f"DTEND:{end}",
             f"SUMMARY:{_escape(s['title'])}", f"LOCATION:{_escape(where(s))}", f"DESCRIPTION:{_escape(details(s, link))}",
             "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-P1D", f"DESCRIPTION:{_escape(s['title'])}", "END:VALARM", "END:VEVENT", "END:VCALENDAR"]
    return ("\r\n".join(map(_fold, lines)) + "\r\n").encode()
