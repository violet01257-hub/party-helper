"""화면이 함께 쓰는 것: 꾸미기, 지금 모임과 권한, 안전하게 글 보여 주기, AI 실행"""
import json
import logging
import re
from dataclasses import dataclass

import openai
import streamlit as st
from streamlit import config

import ai
import classic
import party
from access import Who
from store import LimitReached, Store
from work import TooManySteps, Work


@dataclass
class Here:
    """지금 보고 있는 모임. app.py가 화면을 그릴 때마다 새로 만든다"""
    store: Store
    id: str
    row: dict
    who: Who
    link: str

    @property
    def s(self):
        return self.row["settings"]

    @property
    def work(self):
        return Work(self.store, self.id, self.s, self.row["owners"], ai.AI(self.store, self.id, not self.who.is_staff))


def here() -> Here:
    return st.session_state["_here"]


# 모드별 색. on은 메인 버튼, on-sub는 서브 버튼 위의 글자색 (바탕이 밝으면 흰 글씨가 안 보여 먹색을 쓴다)
# board는 장면과 안내를 놓는 보드의 색
MODES = {
    "xmas": {"bg": "#FAF8F2", "accent": "#E63946", "accent-sub": "#2D6A4F", "badge": "#F4D35E", "ink": "#1B262C", "on": "#FFFFFF", "on-sub": "#FFFFFF",
             "board-bg": "#17324F", "board-border": "#1B262C", "board-ink": "#FFF8E1", "board-accent": "#F4D35E", "tray-bg": "#FAF8F2", "tray-ink": "#1B262C"},
    "celebrate": {"bg": "#FFFDF5", "accent": "#FF6B6B", "accent-sub": "#FFD166", "badge": "#A8DADC", "ink": "#2B2D42", "on": "#2B2D42", "on-sub": "#2B2D42",
                  "board-bg": "#FFF1CC", "board-border": "#2B2D42", "board-ink": "#2B2D42", "board-accent": "#C2334D", "tray-bg": "#FFFDF5", "tray-ink": "#2B2D42"},
    "party": {"bg": "#F4F8FB", "accent": "#219EBC", "accent-sub": "#8ECAE6", "badge": "#FFB703", "ink": "#023047", "on": "#023047", "on-sub": "#023047",
              "board-bg": "#F6E0C4", "board-border": "#023047", "board-ink": "#3B2A1C", "board-accent": "#8A3F12", "tray-bg": "#F4F8FB", "tray-ink": "#023047"},
    "study": {"bg": "#F4F9F4", "accent": "#386641", "accent-sub": "#A7C957", "badge": "#F2E8CF", "ink": "#1B4332", "on": "#FFFFFF", "on-sub": "#1B4332"},
}
SKINS = {      # 스터디 모드의 보드: 화이트보드(포도알)와 칠판
    "grape": {"board-bg": "#FFFFFF", "board-border": "#C4C9D4", "board-ink": "#2B2D42", "board-accent": "#7B4BCE", "tray-bg": "#F4F1FA", "tray-ink": "#2B2D42"},
    "chalk": {"board-bg": "#264A3B", "board-border": "#8C6239", "board-ink": "#FAF8F2", "board-accent": "#F4D35E", "tray-bg": "#1D3A2E", "tray-ink": "#FAF8F2"},
}
FONT_URL = "https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard-dynamic-subset.min.css"

BASE = """
<style>
@import url("__FONT__");
:root { __VARS__ --surface: #FFFFFF; --muted: #6C757D; }
/* 캔버스와 글꼴 */
.stApp { background-color: var(--bg); background-image: radial-gradient(rgba(0,0,0,.06) 1px, transparent 1px); background-size: 16px 16px; color: var(--ink); transition: background-color .25s ease; }
.stApp.stApp :not([data-testid="stIconMaterial"]):not(code):not([data-testid="stDataFrame"] *) { font-family: "Pretendard", "Noto Sans KR", sans-serif; }
.stAppHeader { background: transparent; }
.stMainBlockContainer { max-width: 800px; padding-top: 3.2rem; }
/* 판넬 */
.st-key-card { background: var(--surface); border: 2.5px solid var(--ink); border-radius: 24px; padding: 24px 28px 32px; box-shadow: 0 6px 0 var(--ink); }
.st-key-card :is(p, h1, h2, h3, label, [data-testid="stText"]) { word-break: keep-all; color: var(--ink); }
.st-key-card [data-testid="stText"], .st-key-card [data-testid="stText"] * { font-size: 1rem; line-height: 1.65; white-space: pre-wrap; overflow-wrap: anywhere; }
.st-key-card [data-testid="stCaptionContainer"] { opacity: 1; } .st-key-card [data-testid="stCaptionContainer"] p { color: #5C646B; font-size: .9rem; line-height: 1.55; }
/* 보드: 장면과 안내를 놓는 곳. 스터디에서는 두꺼운 테두리의 화이트보드나 칠판이 된다 */
.board { background: var(--board-bg); color: var(--board-ink); border: __EDGE__ solid var(--board-border); border-radius: 18px; padding: 24px 0 0; text-align: center; overflow: hidden; box-shadow: inset 0 2px 6px rgba(0,0,0,.08); transition: background .25s ease, border-color .25s ease, color .25s ease; }
.stApp .board :is(h2, p) { margin: 0; padding: 0 20px; word-break: keep-all; overflow-wrap: anywhere; } .stApp .board h2 { font-size: 1.45rem; font-weight: 900; line-height: 1.4; color: var(--board-accent); }
.stApp .board p { color: var(--board-ink); font-size: 1.02rem; font-weight: 700; line-height: 1.6; }
.scene { position: relative; height: 304px; margin-top: 4px; } .scene img { position: absolute; width: 608px; max-width: none; left: 50%; bottom: 0; margin-left: -304px; }
@media (min-width: 720px) { .scene { height: 370px; } .scene img { width: 740px; margin-left: -370px; } }
/* 스킨 전환 미니 토글: 판넬 오른쪽 위 */
.st-key-card { position: relative; } .st-key-skinbox { position: absolute; top: 26px; right: 26px; width: auto !important; z-index: 3; }
.st-key-skinbox [data-testid="stButtonGroup"] > div { gap: 4px; padding: 4px; background: var(--bg); border: 2px solid var(--ink); border-radius: 999px; box-shadow: 0 3px 0 var(--ink); width: fit-content; }
.stApp .st-key-skinbox button { border: 0; background: transparent; border-radius: 999px; padding: 5px 12px; min-height: 32px; } .st-key-skinbox button p { font-weight: 800; font-size: .8rem; color: inherit; }
.stApp .st-key-skinbox button:is([aria-checked="true"], [aria-pressed="true"], [kind$="Active"]) { background: var(--ink); color: #fff; } .stApp.stApp .st-key-skinbox button p { color: inherit; }
.st-key-skinbox [data-testid="stElementContainer"]:has(iframe) { position: absolute; width: 1px; height: 1px; overflow: hidden; opacity: 0; }
/* 화면 제목은 기울어진 스티커 뱃지 */
.st-key-card h1 { display: inline-block; width: auto; max-width: 100%; box-sizing: border-box; padding: 8px 20px; margin: 4px 0 10px; background: var(--badge); border: 2px solid var(--ink); border-radius: 999px;
    font-size: 1.45rem; font-weight: 800; line-height: 1.35; box-shadow: 0 3px 0 var(--ink); transform: rotate(-2deg); overflow-wrap: anywhere; }
.st-key-card h3 { font-size: 1.2rem; font-weight: 800; }
/* 버튼: 누르면 쏙 들어간다 */
.stApp button:is([kind^="secondary"], [kind^="primary"]), .stApp a[kind^="secondary"], .stApp .st-key-draw_all button { color: var(--ink); background: var(--surface); border: 2px solid var(--ink); border-radius: 16px; min-height: 46px; padding: 9px 18px; box-shadow: 0 4px 0 var(--ink); transition: transform .1s ease, box-shadow .1s ease; }
.stApp button:is([kind^="secondary"], [kind^="primary"]) p, .stApp a[kind^="secondary"] p { font-weight: 800; font-size: .95rem; color: inherit; }
.stApp button[kind^="primary"] { background: var(--accent); color: var(--on); }
.stApp .st-key-draw_all button { background: var(--accent-sub); color: var(--on-sub); }
.stApp button:is([kind^="secondary"], [kind^="primary"]):hover:not(:disabled), .stApp a[kind^="secondary"]:hover { transform: translateY(-1px); box-shadow: 0 5px 0 var(--ink); }
.stApp button:is([kind^="secondary"], [kind^="primary"]):active:not(:disabled), .stApp a[kind^="secondary"]:active { transform: translateY(3px); box-shadow: 0 1px 0 var(--ink); }
.stApp button:is([kind^="secondary"], [kind^="primary"]):disabled { opacity: .45; box-shadow: none; }
.stApp .st-key-new_game button { background: transparent; border: 1.5px dashed var(--muted); color: var(--muted); box-shadow: none; } .stApp .st-key-new_game button p { font-size: .85rem; }
.stApp :is(button, a, summary):focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; }
/* 입력 칸과 상자 */
.st-key-card :is(input, textarea, [data-testid="stDateInputField"], [data-testid="stTimeInputTimeDisplay"], [data-baseweb="select"]), .st-key-card :is([data-testid="stDateInputField"], [data-testid="stTimeInputTimeDisplay"], [data-baseweb="select"]) * { color: var(--ink); -webkit-text-fill-color: currentColor; caret-color: var(--ink); }
.st-key-card :is(input, textarea)::placeholder { color: #6B7278; opacity: 1; }
.st-key-card :is([data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"], [data-testid="stTextAreaRootElement"], [data-baseweb="select"] > div, [data-testid="stDateInputField"], [data-testid="stTimeInputTimeDisplay"]) { background: var(--bg); border: 2px solid var(--ink); border-radius: 12px; }
.st-key-card :is([data-testid="stExpander"] details, [data-testid="stCode"]) { border: 2px solid var(--ink); border-radius: 16px; background: var(--bg); }
.st-key-card [data-testid="stAlertContainer"] { border: 2px solid var(--ink); border-radius: 16px; } .st-key-card [data-testid="stAlertContainer"] p { color: var(--ink); }
/* 모드 전환 */
.st-key-view_mode { width: 100% !important; } .st-key-view_mode [role="group"], .st-key-view_mode [role="radiogroup"], .st-key-view_mode [data-testid="stButtonGroup"] > div { justify-content: center; gap: 8px; }
.st-key-view_mode [data-testid="stButtonGroup"] { width: 100%; }
.st-key-view_mode button { background: #fff; border: 2px solid var(--ink); border-radius: 999px; padding: 6px 14px; color: var(--ink); } .st-key-view_mode button p { font-weight: 700; font-size: .85rem; color: inherit; }
.stApp .st-key-view_mode button:is([aria-checked="true"], [aria-pressed="true"], [kind$="Active"]) { background: var(--ink); color: #fff; }
/* 화면 탭 */
:is(.st-key-tabs, .st-key-tools) { display: grid; grid-template-columns: repeat(auto-fill, minmax(122px, 1fr)); grid-auto-rows: 42px; gap: 6px; }
:is(.st-key-tabs, .st-key-tools) > div, :is(.st-key-tabs, .st-key-tools) > div div:not([data-testid="stMarkdownContainer"]) { width: 100%; min-width: 0; }
:is(.st-key-tabs, .st-key-tools) a { height: 40px; background: rgba(255,255,255,.75); border: 1.5px solid color-mix(in srgb, var(--ink) 30%, transparent); border-radius: 12px; padding: 0 .4rem; margin: 0; white-space: nowrap; box-sizing: border-box; display: flex; align-items: center; justify-content: center; }
:is(.st-key-tabs, .st-key-tools) a:hover { background: #fff; border-color: var(--ink); }
:is(.st-key-tabs, .st-key-tools) a p { font-size: .9rem; font-weight: 700; color: var(--ink); }
:is(.st-key-tabs, .st-key-tools) [class*="st-key-tab_on"] a { background: var(--badge); border: 2px solid var(--ink); box-shadow: 0 3px 0 var(--ink); }
[class*="st-key-toolbox"] details { border: 2px dashed color-mix(in srgb, var(--ink) 45%, transparent); border-radius: 16px; background: rgba(255,255,255,.5); } [class*="st-key-toolbox"] summary p { font-weight: 800; color: var(--ink); }
.who { color: var(--ink); font-weight: 700; font-size: .85rem; margin: 0; text-align: right; }
@media (max-width: 640px) { .st-key-skinbox { position: static; } .st-key-card { padding: 16px 16px 24px; } .st-key-card h1 { font-size: 1.2rem; } :is(.st-key-tabs, .st-key-tools) { grid-template-columns: repeat(3, 1fr); } :is(.st-key-tabs, .st-key-tools) a p { font-size: .82rem; } .stMainBlockContainer { padding-inline: .8rem; } }
@media (prefers-reduced-motion: reduce) { .stApp button { transition: none !important; } }
</style>
"""


# 기기에 맞추기: 두 앱의 꾸미기 뒤에 덧입힌다. 좁은 화면과 눕힌 휴대폰은 메뉴를 한 줄로 줄이고, 손가락으로 누르는 기기는 글씨와 버튼을 키운다
DEVICES = """
<style>
.stApp :is(.st-key-tabs, .st-key-tools) a p { overflow: visible; }
@media (max-width: 640px), (max-height: 500px) and (pointer: coarse) {
    .stApp .stMainBlockContainer { padding: .6rem .8rem calc(2rem + env(safe-area-inset-bottom)); }
    .stApp .stMainBlockContainer > [data-testid="stVerticalBlock"] { gap: .55rem; }
    .stAppHeader, .stAppHeader * { pointer-events: none; } [data-testid="stMainMenu"] { display: none; }   /* 점 세 개 메뉴가 탭을 가리지 않게 한다 */
    /* 화면 탭: 옆으로 미는 한 줄. 아래로 내려도 위에 붙어 있다 */
    .stMainBlockContainer [data-testid="stLayoutWrapper"]:has(> .st-key-tabs) { position: sticky; top: 0; z-index: 50; }
    .stApp .st-key-tabs { background: __BAR__; margin-inline: -.8rem; width: calc(100% + 1.6rem); padding: 6px .8rem 8px; box-sizing: border-box; }
    .stApp :is(.st-key-tabs, .st-key-tools) { display: flex; flex-flow: row nowrap; gap: 6px; overflow-x: auto; scrollbar-width: none; overscroll-behavior-x: contain; scroll-padding-inline: 40px; }
    .stApp :is(.st-key-tabs, .st-key-tools) > div { flex: 0 0 auto; width: auto; }
    .stApp :is(.st-key-tabs, .st-key-tools) > div div:not([data-testid="stMarkdownContainer"]) { width: auto; }
    .stApp :is(.st-key-tabs, .st-key-tools) a { height: 44px; padding: 0 12px; }
    .stApp [class*="st-key-tab_on"] { scroll-initial-target: nearest; }
    .stApp .st-key-tools { min-height: 52px; padding: 2px 0 5px; box-sizing: border-box; } .stMainBlockContainer [data-testid="stLayoutWrapper"]:has(> .st-key-tools) { flex-shrink: 0; min-height: 52px; }
    .st-key-view_mode [role="radiogroup"], .st-key-view_mode [role="group"], .st-key-view_mode [data-testid="stButtonGroup"] > div { flex-wrap: nowrap; justify-content: flex-start; overflow-x: auto; scrollbar-width: none; }
    .st-key-view_mode button { flex: 0 0 auto; }
    .who { margin-top: -.2rem; }
    /* 숫자 카드 셋은 세로로 쌓지 않고 나란히 놓는다 */
    .stApp [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [data-testid="stMetric"]) { flex-wrap: nowrap; gap: 6px; align-items: stretch; }
    .stApp [data-testid="stColumn"]:has([data-testid="stMetric"]) { min-width: 0; flex: 1 1 0; }
    .stApp [data-testid="stColumn"]:has([data-testid="stMetric"]) div { height: 100%; } .stApp [data-testid="stColumn"] [data-testid="stMetric"] { padding: 10px 7px !important; } .stApp [data-testid="stMetric"] div { height: auto !important; } .stApp [data-testid="stMetric"] > div { padding: 0 !important; }
    .stApp [data-testid="stMetric"] :is([data-testid="stMetricLabel"], [data-testid="stMetricValue"]), .stApp [data-testid="stMetric"] :is([data-testid="stMetricLabel"], [data-testid="stMetricValue"]) * { white-space: normal; overflow: visible; text-overflow: clip; word-break: keep-all; overflow-wrap: anywhere; }
    .stApp .st-key-card [data-testid="stMetricLabel"] p { font-size: .82rem; line-height: 1.3; } .stApp [data-testid="stMetricValue"] { font-size: 1rem; font-weight: 800; line-height: 1.35; letter-spacing: -.02em; }
    /* 숫자와 시간 칸은 두 개씩 */
    .stApp [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] :is([data-testid="stNumberInput"], [data-testid="stTimeInput"])) { gap: .8rem; align-items: flex-end; }
    .stApp [data-testid="stColumn"]:has(:is([data-testid="stNumberInput"], [data-testid="stTimeInput"])) { min-width: 0; flex: 1 1 calc(50% - .4rem); }
    .stApp [data-testid="stColumn"] [data-testid="stNumberInputContainer"] button { display: none; }   /* 반 칸짜리 숫자 칸은 −/+ 대신 숫자를 다 보여 준다 */
    .stApp .st-key-card [data-testid="stElementToolbar"] { display: none; }
    .stApp .st-key-card .stFormSubmitButton, .stApp .st-key-card .stFormSubmitButton button { width: 100%; }
}
@media (max-width: 640px), (pointer: coarse) {
    /* 아이폰은 글씨가 16px보다 작은 칸을 누르면 화면을 확대한다 */
    .stApp :is(input, textarea, [data-baseweb="select"], [data-baseweb="select"] *, [data-testid="stDateInputField"] *, [data-testid="stTimeInputTimeDisplay"]) { font-size: 16px; }
    .stApp [data-testid="stButtonGroup"] button { min-height: 40px; }
    .stApp [data-testid="stNumberInputContainer"] button { min-width: 36px; }
    .stApp button { touch-action: manipulation; }
    .stApp [data-testid="stTooltipIcon"] button { position: relative; } .stApp [data-testid="stTooltipIcon"] button::after { content: ""; position: absolute; inset: -12px; }
}
@media (hover: none) { .stApp.stApp button:is([kind^="secondary"], [kind^="primary"]):hover:not(:disabled):not(:active), .stApp.stApp a[kind^="secondary"]:hover:not(:active) { transform: none; filter: none; } }
</style>
"""


def yearend():
    """연말 파티 전용판(yearend_app.py)인가"""
    return st.session_state.get("edition") == "yearend"


def palette(mode, skin="grape"):
    return classic.COLORS if yearend() else MODES[mode] | (SKINS[skin] if mode == "study" else {})


# .streamlit/config.toml과 같은 값. 그 파일을 빠뜨리고 배포해도 다크 모드에서 글자가 흐려지거나 방문자에게 에러 내용이 보이지 않게 한다
SETTINGS = {"theme.base": "light", "theme.primaryColor": "#1B262C", "theme.backgroundColor": "#FFFFFF", "theme.secondaryBackgroundColor": "#F4F4F0", "theme.textColor": "#1B262C",
            "client.showErrorDetails": "none", "client.toolbarMode": "viewer"}


def keep_settings():
    missing = {k: v for k, v in SETTINGS.items() if config.get_option(k) != v}
    if missing:
        for k, v in missing.items():
            config.set_option(k, v)
        st.rerun()                                      # 화면 색은 다음 실행부터 바뀐다


def style(mode, skin):
    colors = "".join(f"--{name}: {value}; " for name, value in palette(mode, skin).items())
    st.html(BASE.replace("__FONT__", FONT_URL).replace("__VARS__", colors).replace("__EDGE__", "6px" if mode == "study" else "2.5px") + (classic.STYLE + classic.SLEIGH if yearend() else "")
            + DEVICES.replace("__BAR__", "#0F3D2E" if yearend() else "var(--bg)"))


def mode_switcher(first):
    """상단 모드 전환 탭. 모임장이 고른 모드로 시작하고, 보는 사람은 자기 화면만 바꿔 볼 수 있다"""
    ss = st.session_state
    if yearend():                                       # 연말 파티판은 모드가 하나다
        ss["theme"], ss["study_skin"] = "xmas", "grape"
        style("xmas", "grape")
        return "xmas"
    if ss.get("mode_first") != first or ss.get("view_mode") not in MODES:
        ss.mode_first, ss.view_mode = first, first
    if ss.get("study_skin") not in SKINS:               # 지난번에 고른 스킨은 브라우저 쿠키에 남아 있다
        kept = st.context.cookies.get("study_skin")
        ss.study_skin = kept if kept in SKINS else "grape"
    if ss.get("theme") != ss.view_mode:                 # 모드가 바뀌면 추첨기도 그 모드의 것으로 바뀐다
        ss.pop("lotto_mode", None)
    ss["theme"] = ss.view_mode
    style(ss.view_mode, ss.study_skin)
    st.pills("화면 모드", list(MODES), key="view_mode", required=True, format_func=party.THEMES.get, label_visibility="collapsed", width="stretch")
    return ss.view_mode


def skin_toggle():
    """스터디 모드일 때 판넬 오른쪽 위에 놓는 포도알/칠판 전환"""
    if st.session_state.get("theme") != "study":
        return
    with st.container(key="skinbox"):
        skin = st.pills("스터디 스킨", list(SKINS), key="study_skin", required=True, format_func={"grape": "🍇 포도알", "chalk": "🟩 칠판"}.get, label_visibility="collapsed", persist_state="session")
        if st.context.cookies.get("study_skin", "grape") != skin:
            st.iframe(f'<script>window.parent.document.cookie = "study_skin={skin};path=/;max-age=31536000;SameSite=Lax";</script>', height=1)


def md(text):
    """사용자가 쓴 글을 마크다운 안에 넣을 때 기호가 링크나 그림으로 바뀌지 않게 한다"""
    text = re.sub(r"([\\`*_{}\[\]()#+\-.!|<>~$:&])", r"\\\1", str(text))
    return re.sub(r"(?i)(https?|www)(?=\\)", "\\1\u2060", text)       # 주소 모양의 글이 저절로 링크가 되지 않게 보이지 않는 글자로 끊는다


def attempt(work):
    """AI가 필요한 일을 하고, 실패하면 이유를 쉽게 알려 준다. 성공하면 True. 자세한 에러는 서버 기록에만 남긴다"""
    if not ai.ready():
        st.info("AI 기능이 아직 켜져 있지 않습니다. 서비스 운영자가 AI 키를 넣으면 쓸 수 있습니다.", icon="🔌")
        return False
    try:
        work()
        return True
    except LimitReached as e:
        st.warning(str(e), icon="⏳")
    except TooManySteps:
        st.warning("정해진 횟수 안에 답을 정하지 못했습니다. 질문을 짧게 나눠 보세요.")
    except openai.RateLimitError:
        st.warning("지금 AI를 쓰는 사람이 많습니다. 잠시 뒤에 다시 해 주세요.")
    except Exception:
        logging.getLogger("party").exception("AI 작업 실패")
        st.error("AI가 답하지 못했습니다. 잠시 뒤에 다시 해 주세요.")
    return False


def calls_left():
    h = here()
    st.caption(f"오늘 남은 AI 사용: {h.store.calls_left(h.id, not h.who.is_staff)}번")


def describe(call):
    """도구를 한 번 부른 기록을 읽기 쉬운 한 줄로 바꾼다"""
    out = json.loads(call["output"])
    if "error" in out:
        return f"⚠️ {out['error']}"
    if call["tool"] == "get_item":
        return f"🛒 {out['item']}: {out['price']:,}원 · {', '.join(out['shops'])} · 환불 {'가능' if out['refundable'] else '안 됨'}"
    if call["tool"] == "get_info":
        return f"📌 {out['topic']}: {out['info']}"
    if call["tool"] == "split_cost":
        return f"🧮 총액 {out['total']:,}원, 모자라는 돈 {out['short']:,}원, 한 사람당 {out['per_person']:,}원"
    if call["tool"] == "get_weather":
        return f"⛅ {out['city']} {out['date']}: {out['recommend']} 추천 ({out['reason']})"
    return f"🧾 환불 신청: {out['status']}"


def question_box(key, examples, answer, button="물어보기"):
    """예시 버튼과 질문 칸. answer(질문)은 (답, 도구 기록)을 돌려준다"""
    def use(q):
        st.session_state[f"{key}_q"] = q
    if f"{key}_q" not in st.session_state:
        use(next(iter(examples.values())))
    with st.container(horizontal=True):
        for n, (label, q) in enumerate(examples.items()):
            st.button(label, key=f"{key}_example_{n}", on_click=use, args=(q,))
    with st.form(f"{key}_form", border=False):
        q = st.text_input("질문", key=f"{key}_q", max_chars=200, persist_state="session").strip()
        sent = st.form_submit_button(button, icon=":material/send:", type="primary")
    if sent and q:
        out = {}
        with st.spinner("확인하는 중..."):
            if attempt(lambda: out.update(zip(("answer", "calls"), answer(q)))):
                st.session_state[f"{key}_result"] = out | {"q": q}
            else:
                st.session_state.pop(f"{key}_result", None)
    if result := st.session_state.get(f"{key}_result"):
        with st.container(border=True):
            st.text(f"💬 {result['q']}")
            st.text(result["answer"])
        if result["calls"]:
            with st.expander(f"도구로 {len(result['calls'])}번 확인한 내용"):
                for call in result["calls"]:
                    st.text(describe(call))
    calls_left()
