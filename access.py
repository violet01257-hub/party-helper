"""누가 무엇을 할 수 있는가. 화면을 그리기 전에 매번 저장소에서 다시 확인하므로, 권한을 거두면 바로 막힌다"""
from dataclasses import dataclass

# 모임장이 스태프마다 따로 허락하는 중요한 기능
GRANTS = {"settings": "모임 설정과 예산 고치기", "money": "산 물건 기록과 신청 승인"}


@dataclass(frozen=True)
class Who:
    level: str = "guest"             # guest 참여자 / staff 스태프 / co 공동 모임장 / leader 모임장
    name: str = ""
    grants: tuple = ()

    @property
    def is_staff(self):              # 전체 탭을 쓴다
        return self.level != "guest"

    @property
    def is_manager(self):            # 스태프를 관리한다
        return self.level in ("co", "leader")

    @property
    def is_leader(self):             # 공동 모임장을 정하고, 모임을 지운다
        return self.level == "leader"

    def can(self, grant):
        return self.is_manager or (self.level == "staff" and grant in self.grants)

    @property
    def label(self):
        return {"guest": "참여자", "staff": f"스태프 {self.name}", "co": f"공동 모임장 {self.name}", "leader": "모임장"}[self.level]


def check(store, row, login):
    """login은 로그인할 때 받은 (이름 또는 None, 비밀번호 표시). 지금도 맞는지 확인해 Who를 돌려준다"""
    if not login:
        return Who()
    name, stamp = login
    if name is None:
        return Who("leader") if stamp == row["leader_hash"] else Who()
    for s in store.staff(row["id"]):
        if s["name"] == name and s["hash"] == stamp:
            return Who("co" if s["co_leader"] else "staff", name, tuple(s["grants"]))
    return Who()
