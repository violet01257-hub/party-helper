"""모든 AI 호출은 이 파일을 지난다. 부르기 전에 하루 한도를 먼저 확인한다"""
import os
import threading

from openai import OpenAI

import store                       # .env는 store.py가 읽는다

MODEL = os.getenv("MODEL") or "gpt-6-luna"
_client, _lock = None, threading.Lock()


def ready():
    return bool(os.getenv("OPENAI_API_KEY"))


def client():
    global _client
    with _lock:
        if _client is None:
            _client = OpenAI(timeout=60, max_retries=2)
    return _client


class AI:
    def __init__(self, store, party_id, guest):
        self.store, self.party_id, self.guest = store, party_id, guest

    def _count(self):
        self.store.take_call(self.party_id, self.guest)

    def ask(self, system, user):
        """글로 답을 받는다"""
        self._count()
        return client().responses.create(model=MODEL, instructions=system, input=user,
                                         reasoning={"effort": "none"}, max_output_tokens=1000).output_text.strip()

    def ask_structured(self, system, user, schema):
        """Pydantic 객체로 답을 받는다"""
        self._count()
        out = client().responses.parse(model=MODEL, instructions=system, input=user, text_format=schema,
                                       reasoning={"effort": "none"}, max_output_tokens=1000).output_parsed
        if out is None:
            raise ValueError("모델이 정해진 형식으로 답하지 않았습니다")
        return out

    def respond(self, system, items, tools=()):
        """대화 기록과 도구 목록을 주고, 답변 또는 도구 요청을 받는다"""
        self._count()
        return client().responses.create(model=MODEL, instructions=system, input=items, tools=list(tools),
                                         reasoning={"effort": "low"}, max_output_tokens=3000)
