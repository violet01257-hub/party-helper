"""연말 파티판의 꾸미기: 눈 내리는 초록 배경, 금테 크림색 카드, 눈 쌓인 제목, 실행 중에 날아가는 썰매
원래 파티 앱(party_ui.py, party_fonts.py, party_app.py)의 디자인을 옮겨 왔다. ui.py의 기본 꾸미기 위에 덧입힌다"""
import base64
from pathlib import Path
from urllib.parse import quote

COLORS = {"bg": "#FFFDF7", "accent": "#B93C28", "accent-sub": "#14532D", "badge": "#F4D35E", "ink": "#1B262C", "on": "#FFFFFF", "on-sub": "#FFFFFF",
          "board-bg": "#17324F", "board-border": "#C9A227", "board-ink": "#FFF8E1", "board-accent": "#FFE08A", "tray-bg": "#FFFDF7", "tray-ink": "#1B262C"}


def snow_filter(size):
    """글자 맨 윗부분을 눈이 둥글게 감싸는 SVG 필터. size는 글자 크기(px)
    글자 모양을 보고 만들므로 제목을 바꿔도 된다. near와 far는 위에 다른 획이 있는 곳이라, 거기에는 눈을 쌓지 않는다"""
    n = lambda v: f"{v * size / 44:.2f}"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg"><filter id="s" x="-3%" y="-35%" width="106%" height="150%" color-interpolation-filters="sRGB">
<feMorphology in="SourceAlpha" operator="dilate" radius="{n(.6)} {n(6)}"/><feOffset dy="{n(10)}" result="near"/>
<feMorphology in="SourceAlpha" operator="dilate" radius="{n(11)} {n(7)}"/><feOffset dy="{n(17)}" result="far"/>
<feMerge result="below"><feMergeNode in="near"/><feMergeNode in="far"/></feMerge><feComposite in="SourceAlpha" in2="below" operator="out"/><feMorphology operator="erode" radius="{n(.7)}"/><feMorphology operator="dilate" radius="{n(2.1)} {n(1.7)}"/><feOffset dy="{n(-2.4)}" result="top"/>
<feTurbulence type="fractalNoise" baseFrequency="{.05 * 44 / size:.3f} {.004 * 44 / size:.4f}" numOctaves="1" seed="7" result="noise"/>
<feDisplacementMap in="top" in2="noise" scale="{n(5)}" xChannelSelector="A" yChannelSelector="R"/>
<feGaussianBlur stdDeviation="{n(2)}"/><feComponentTransfer result="snow"><feFuncA type="linear" slope="7" intercept="-2.4"/></feComponentTransfer>
<feFlood flood-color="#FFFFFF"/><feComposite in2="snow" operator="in" result="white"/>
<feGaussianBlur in="snow" stdDeviation="{n(1.8)}"/><feOffset dy="{n(-1.7)}" result="raised"/><feComposite in="snow" in2="raised" operator="out" result="under"/>
<feFlood flood-color="#8DB6DA" flood-opacity=".16"/><feComposite in2="under" operator="in" result="shade"/>
<feMorphology in="snow" operator="dilate" radius="{n(.4)}"/><feGaussianBlur stdDeviation="{n(.5)}" result="edge"/><feFlood flood-color="#B4CCE0"/><feComposite in2="edge" operator="in" result="rim"/>
<feOffset in="snow" dy="{n(1.6)}"/><feGaussianBlur stdDeviation="{n(1)}" result="cast"/><feFlood flood-color="#2B0509" flood-opacity=".12"/><feComposite in2="cast" operator="in"/><feComposite in2="SourceAlpha" operator="in" result="shadow"/>
<feOffset in="SourceAlpha" dy="{n(2)}"/><feGaussianBlur stdDeviation="{n(1.4)}" result="drop"/><feFlood flood-color="#0F3D2E" flood-opacity=".3"/><feComposite in2="drop" operator="in" result="ground"/>
<feMerge><feMergeNode in="ground"/><feMergeNode in="SourceGraphic"/><feMergeNode in="shadow"/><feMergeNode in="rim"/><feMergeNode in="white"/><feMergeNode in="shade"/></feMerge></filter></svg>"""
    return f'url("data:image/svg+xml,{quote(svg)}#s")'


STYLE = """
<style>
@import url("https://fonts.googleapis.com/css2?family=Bagel+Fat+One&family=Jua&display=swap");
.stApp.stApp { background-color: #0F3D2E; background-image: radial-gradient(circle, #fff 0 3px, transparent 4px), radial-gradient(circle, rgba(255,255,255,.7) 0 2px, transparent 3px);
    background-size: 190px 190px, 130px 130px; animation: snowfall 14s linear infinite; }
@keyframes snowfall { from { background-position: 0 0, 40px 60px; } to { background-position: 0 190px, 40px 320px; } }
.stAppHeader button, .stAppHeader span { color: #FBFAF6; }
.stApp .stMainBlockContainer { max-width: 840px; }
.stApp.stApp.stApp :not([data-testid="stIconMaterial"]):not(code):not([data-testid="stDataFrame"] *) { font-family: "Jua", "Malgun Gothic", sans-serif; font-synthesis: none; }
.stApp.stApp.stApp.stApp .st-key-card :is(h1, h2, h3), .stApp.stApp.stApp.stApp .st-key-card :is(h1, h2, h3) :not([data-testid="stIconMaterial"]) { font-family: "Bagel Fat One", "Jua", sans-serif; font-weight: 400; letter-spacing: .02em; }
.stApp .st-key-card { background: #FFFDF7; border: 3px solid #C9A227; border-radius: 18px; padding: 1.5rem 2rem 2rem; box-shadow: 0 10px 30px rgba(0,0,0,.35); }
.stApp .st-key-card h1 { display: block; padding: 0 10px; margin: 0; background: none; border: 0; border-radius: 0; box-shadow: none; transform: none; font-size: 44px; line-height: 1.5; color: #A61C28; filter: __SNOW44__; }
.stApp .st-key-card h3 { font-size: 28px; line-height: 1.5; color: #14532D; padding-inline: 10px; filter: __SNOW28__; }
.stApp .st-key-card p, .stApp .st-key-card [data-testid="stText"], .stApp .st-key-card [data-testid="stText"] * { font-size: 1.15rem; line-height: 1.5; }
.stApp .st-key-card [data-testid="stCaptionContainer"] p { font-size: 1rem; }
.stApp .board { border-width: 3px; } .stApp .board h2 { font-size: 1.8rem; } .stApp .board p { font-weight: 400; font-size: 1.2rem; }
/* 버튼과 입력 칸 */
.stApp.stApp button:is([kind^="secondary"], [kind^="primary"]), .stApp.stApp a[kind^="secondary"], .stApp.stApp .st-key-draw_all button, .stApp.stApp .st-key-new_game button { background: #fff; color: #181B2C; border: 1px solid #D8D3C4; border-radius: 9px; box-shadow: none; }
.stApp.stApp button[kind^="primary"] { background: #B93C28; border-color: #B93C28; color: #fff; }
.stApp.stApp button:is([kind^="secondary"], [kind^="primary"]):hover:not(:disabled), .stApp.stApp a[kind^="secondary"]:hover { box-shadow: none; transform: none; filter: brightness(.95); }
.stApp.stApp button:is([kind^="secondary"], [kind^="primary"]):active:not(:disabled) { box-shadow: none; transform: translateY(1px); }
.stApp.stApp button:is([kind^="secondary"], [kind^="primary"]) p, .stApp.stApp a[kind^="secondary"] p { font-weight: 400; font-size: 1.1rem; }
.stApp .st-key-card :is([data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"], [data-testid="stTextAreaRootElement"], [data-testid="stDateInputField"], [data-testid="stTimeInputTimeDisplay"]) { background: #F6F3EA; border: 1px solid #D8D3C4; border-radius: 9px; }
.stApp .st-key-card :is([data-testid="stExpander"] details, [data-testid="stCode"], [data-testid="stAlertContainer"]) { border: 1px solid #D8D3C4; border-radius: 12px; }
/* 탭: 초록 배경 위에 떠 있고, 고른 탭은 카드와 같은 크림색 */
.stApp :is(.st-key-tabs, .st-key-tools) a { background: rgba(255,255,255,.14); border: 0; border-radius: 10px; } .stApp :is(.st-key-tabs, .st-key-tools) a:hover { background: rgba(255,255,255,.28); }
.stApp :is(.st-key-tabs, .st-key-tools) a p { color: #FBFAF6; font-size: 1.05rem; font-weight: 400; }
.stApp :is(.st-key-tabs, .st-key-tools) [class*="st-key-tab_on"] a { background: #FFFDF7; border: 0; box-shadow: none; } .stApp :is(.st-key-tabs, .st-key-tools) [class*="st-key-tab_on"] a p { color: #A61C28; }
.stApp [class*="st-key-toolbox"] details { border: 1px solid rgba(255,255,255,.35); background: rgba(255,255,255,.07); } .stApp [class*="st-key-toolbox"] summary, .stApp [class*="st-key-toolbox"] summary:hover { background: transparent; } .stApp [class*="st-key-toolbox"] summary :is(p, span) { color: #FBFAF6; font-weight: 400; }
.stApp .who { color: #FBFAF6; font-weight: 400; font-size: 1rem; }
.rack, .won > div { border-color: #C9A227 !important; }
@media (max-width: 640px) { .stApp .st-key-card { padding: 1rem 1rem 1.5rem; } .stApp .st-key-card h1 { font-size: 32px; } .stApp .st-key-card h3 { font-size: 24px; } .stApp :is(.st-key-tabs, .st-key-tools) a p { font-size: .95rem; } }
@media (prefers-reduced-motion: reduce) { .stApp.stApp { animation: none; } }
</style>
""".replace("__SNOW44__", snow_filter(44)).replace("__SNOW28__", snow_filter(28))

SLEIGH = """
<style>
[data-testid="stStatusWidgetRunningIcon"] {
    position: fixed; top: 94px; left: 0; width: 158px; height: 56px; margin: 0; pointer-events: none;
    animation: sleigh 5s linear infinite;
    background: url("data:image/svg+xml;base64,__SVG__") center / contain no-repeat;
}
[data-testid="stStatusWidgetRunningIcon"] > * { display: none; }
@keyframes sleigh { from { transform: translateX(-158px); } to { transform: translateX(100vw); } }
@media (prefers-reduced-motion: reduce) { [data-testid="stStatusWidgetRunningIcon"] { animation: none; left: calc(50% - 79px); } }
</style>
""".replace("__SVG__", base64.b64encode(Path(__file__).with_name("sleigh.svg").read_bytes()).decode("ascii"))
