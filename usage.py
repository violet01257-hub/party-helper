"""운영자용: 오늘 서비스 전체가 쓴 AI 호출을 한도와 견줘 보여 준다
실행: python usage.py  (실제 요금은 OpenAI 사이트의 Usage 화면에서 본다)"""
from store import LIMITS, Store, today

for title, name in (("모든 모임 (app.py)", "parties.db"), ("연말 파티 (yearend_app.py)", "yearend.db")):
    rows = {r["scope"]: r["calls"] for r in Store(name=name).run("SELECT scope, calls FROM usage WHERE day=?", (today().isoformat(),))}
    total, parties = rows.pop("all", 0), sorted(((n, k[6:]) for k, n in rows.items() if k.startswith("party:")), reverse=True)
    print(f"{title}: {total}번 / {LIMITS['all']}번 ({total * 100 / max(1, LIMITS['all']):.1f}%)")
    for count, party_id in parties[:10]:
        print(f"   모임 {party_id[:6]}…: {count}번 / {LIMITS['party']}번")
