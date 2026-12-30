"""카드 만들기: 주제를 고르고 글, 스티커, 사진으로 꾸며 그림으로 저장한다
모두 보는 사람의 브라우저 안에서만 움직인다. 쓴 글과 사진은 서버로 보내지도 저장하지도 않는다"""
import json
import re

import streamlit as st

import art
import designs
import party
from ui import FONT_URL, here, palette, yearend

# 색 묶음: 배경 위, 배경 아래, 그림 색 넷(자리의 뜻은 art.card에 있다), 글자색
TOPICS = {
    "yearend": ("🎆 연말", [("밤하늘", "#131A3E #3A2A63 #FFD36B #FFE9A8 #FF8FA3 #0B1026 #FFFFFF"), ("와인", "#3B1027 #7A2440 #FFD9A0 #FFE9A8 #FFA3B5 #1E0713 #FFF6E9"), ("노을", "#40306B #E58A78 #FFE07A #FFF0B8 #FFD1DC #2A1E4A #FFFFFF")],
                ["올 한 해\n정말 고마웠어!", "수고했어,\n올해도 잘 버텼다", "내년에도\n우리 자주 보자"], "Season's Greetings"),
    "christmas": ("🎄 크리스마스", [("트리 그린", "#124A3A #0C3229 #2F8A5B #D8343F #E9B949 #FFFFFF #FFFDF5"), ("산타 레드", "#B3262F #7E1620 #2F7D55 #F2C14E #FFF1DC #FFFFFF #FFF8EA"), ("눈 오는 날", "#CFE5F2 #F3F9FC #3F8F6B #D8343F #E5B544 #FFFFFF #1F4A3C")],
                  ["메리\n크리스마스!", "따뜻하고 행복한\n성탄절 보내세요", "산타보다 먼저\n도착한 내 마음"], "Merry Christmas"),
    "newyear": ("🌅 새해인사", [("해돋이", "#FFB88C #FFE8C7 #F2554A #C98A9B #8F5B7E #54385F #5A2438"), ("맑은 아침", "#A9D8F0 #EAF7FC #FF8A5B #9CCBB5 #5F9E8C #2F5F63 #173F4A"), ("금빛", "#F6D98A #FFF6DC #E8603C #D9A860 #A8733C #6B4423 #5A3212")],
                ["새해 복\n많이 받으세요", "올해는 하고 싶은 일\n다 이루자!", "건강하고 웃음 가득한\n한 해 되세요"], "Happy New Year"),
    "birthday": ("🎂 생일", [("캔디", "#FFF6EC #FFE3EC #FF7F8E #FFC857 #58C4B4 #7DA7F5 #3A2F4A"), ("민트", "#E9FAF4 #CFF1E6 #FF8C7A #FFD166 #3FA796 #6C8AE4 #1F4A44"), ("보라", "#F1EAFF #DCCBFA #FF7FB0 #FFCF5C #7B61D9 #53C2D9 #3B2A66")],
                 ["생일 축하해!\n태어나 줘서 고마워", "오늘의 주인공은\n바로 너!", "맛있는 것 많이 먹고\n행복한 하루 보내"], "Happy Birthday"),
    "wedding": ("💍 결혼", [("장미", "#FFFDF8 #FBF1E9 #EBA3AE #F6CDCB #93B09A #C6A15B #5B4636"), ("라벤더", "#FDFBFF #F1EBF8 #B79AD6 #DCCBEE #8FAE9B #B9A05F #4A3D5C"), ("살구", "#FFFBF5 #FFEFE2 #F2A27E #FAD0B5 #9DB08B #C6A15B #5E4030")],
                ["결혼을 진심으로\n축하합니다", "두 사람의 앞날에\n늘 봄날만 가득하길", "예쁘게, 오래오래\n행복하세요"], "Happy Wedding"),
    "congrats": ("🏅 축하", [("보라", "#5B4BC4 #8E63D9 #FFC83D #FF7F9A #4FD1C5 #8EC5FF #FFFFFF"), ("파랑", "#1F5FA8 #3F93D0 #FFC83D #FF7F6B #7BE0C3 #FFE59A #FFFFFF"), ("산호", "#FF8A73 #FFB48F #FFF0B8 #E8475F #2F8F83 #FFFFFF #4A1524")],
                 ["정말 축하해!\n네가 해낼 줄 알았어", "합격을\n축하합니다!", "새로운 시작을\n응원할게"], "Congratulations"),
    "thanks": ("💐 감사", [("꽃다발", "#FFF9EE #FCEBDD #E8746B #F4A58A #F6C667 #7FA37B #5B3A2E"), ("들꽃", "#F3F8FF #E2EEFB #6E8FD6 #A9BEEB #F6C667 #6FA08B #2B3D63"), ("분홍", "#FFF5F7 #FDE1E8 #E0668A #F3A6BC #FFD79A #86A880 #6B2B42")],
               ["늘 고마운\n마음을 전합니다", "네 덕분에\n행복한 하루였어", "함께해 주셔서\n감사합니다"], "Thank you"),
    "photo": ("📸 인증샷", [("카페", "#F6E0C4 #EBCBA3 #8ECAE6 #FFB703 #E76F51 #A9713F #3B2A1C"), ("하늘", "#D8EEF8 #B6DDF0 #FFB703 #FF8FA3 #219EBC #5B8DB8 #023047"), ("분홍", "#FFE7EC #FBCBD6 #A8DADC #FFD166 #FF6B6B #E0668A #4A2434")],
              ["오늘의 번개\n인증 완료!", "맛있게 먹고\n신나게 놀았다", "이 멤버\n리멤버!"], "Good Times"),
    "praise": ("🍇 칭찬판", [("화이트보드", "#FFFFFF #FFFFFF #8A5BD6 #F4D35E #52B788 #C4C9D4 #2B2D42"), ("칠판", "#264A3B #264A3B #A98BE0 #F4D35E #A7C957 #8C6239 #FAF8F2"), ("노트", "#FFFBEA #FFFBEA #7B4BCE #FF8FA3 #5B8DB8 #E8D8A8 #3A2F4A")],
               ["오늘의 갓생\n참 잘했어요!", "포도알 하나 더!\n내일도 화이팅", "꾸준함이\n이긴다"], "Well Done!"),
    "invite": ("🎈 초대", [("저녁 정원", "#27335F #6D5A94 #FFD66B #FF9F7A #8FE0C8 #2F6B57 #FFFFFF"), ("노을", "#5C3A66 #E8907A #FFE08A #FFC2A3 #BFE8D8 #4A5A45 #FFFFFF"), ("낮", "#BFE3F5 #F2FAFF #FFB02E #FF7F6B #3FB59E #7DBE7A #1E4256")],
               ["__INVITE__", "우리 모임에\n놀러 오세요!", "맛있는 음식과\n좋은 사람이 기다려요"], "You're Invited"),
}
START = {"xmas": "christmas", "celebrate": "birthday", "party": "photo", "study": "praise"}      # 화면 모드마다 처음 여는 주제
IN_YEAREND = ("yearend", "christmas", "newyear", "thanks", "photo", "invite")
EMOJI = "❤️ 💕 ⭐ ✨ 🎉 🎁 🎂 🍰 🥂 ☃️ ❄️ 🎅 🦌 🌸 🍀 🌈 ☕ 🐶 🐱 🐰 👑 💌 📚 💪".split()


def stickers():
    """직접 그린 스티커"""
    cut = lambda body: art.svg(200, 200, body)
    ribbon = '<path d="M100 96 C60 40 14 50 20 96 C14 142 60 150 100 104Z" fill="#E63946"/><path d="M100 96 C140 40 186 50 180 96 C186 142 140 150 100 104Z" fill="#E63946"/><path d="M92 106 L58 182 L88 168 L100 190 L104 108Z M108 106 L142 182 L112 168 L100 190Z" fill="#C42D3A"/><rect x="80" y="76" width="40" height="44" rx="12" fill="#F4717C"/>'
    heart = '<path d="M100 178 C20 118 14 72 40 44 C64 20 92 34 100 60 C108 34 136 20 160 44 C186 72 180 118 100 178Z" fill="#FF6B6B"/><path d="M44 62 C52 46 66 44 74 50" stroke="#fff" stroke-width="10" stroke-linecap="round" fill="none" opacity=".7"/>'
    tape = '<path d="M14 82 L22 74 L14 66 L186 66 L178 76 L186 86 L178 96 L186 106 L178 116 L186 128 L14 128 L22 118 L14 108 L22 98Z" fill="#FFD166" opacity=".9"/>' + "".join(f'<circle cx="{x}" cy="97" r="8" fill="#fff" opacity=".8"/>' for x in range(42, 170, 29))
    bubble = '<path d="M30 30 H170 Q188 30 188 50 V112 Q188 132 170 132 H92 L58 168 L62 132 H30 Q12 132 12 112 V50 Q12 30 30 30Z" fill="#fff" stroke="#1B262C" stroke-width="5" stroke-linejoin="round"/>'
    label = '<rect x="10" y="60" width="180" height="80" rx="40" fill="#F4D35E" stroke="#1B262C" stroke-width="5"/>'
    return {"꽃": cut(art.flower(100, 100, 92, "#F78FB3")), "장미": cut(art.rose(100, 100, 88, "#E8746B")), "하트": cut(heart), "리본": cut(ribbon), "별": cut(art.star(100, 106, 88, "#FFC83D")),
            "반짝이": cut(art.spark(84, 108, 78, "#FFD166") + art.spark(158, 48, 36, "#FFD166")), "오너먼트": cut(art.bauble(100, 118, 70, "#D8343F", 24)), "트리": cut(art.tree(100, 196, 188, "#2F8A5B")),
            "풍선": cut(art.balloon(100, 78, 58, "#6EA8FF", 60, 10)), "불꽃": cut(art.firework(100, 100, 90, "#FFB703", 16)), "마스킹테이프": cut(tape), "말풍선": cut(bubble), "이름표": cut(label)}


def page():
    h = here()
    st.html('<style>.st-key-editor [data-testid="stElementContainer"] { position: static; width: 100%; height: auto; opacity: 1; pointer-events: auto; }</style>')
    st.title("💌 카드 만들기", anchor=False)
    st.caption("주제와 디자인을 고르고 글씨만 입력하면 됩니다. 내 그림을 템플릿으로 쓸 수도 있습니다. 쓴 글과 사진은 이 브라우저 밖으로 나가지 않으며, 새로고침하면 사라지니 다 만들면 저장해 주세요.")
    s = h.s
    invite = f"{s['title']}에\n초대합니다!\n\n{party.when(s)}\n{s['place']}"
    data = {"id": h.id, "start": START.get(st.session_state["theme"], "invite"), "invite": invite, "from": s["title"], "members": [m for m in s["members"] if not re.fullmatch(r"멤버\d+", m)], "preset": st.session_state.get("card_preset"), "stickers": stickers(), "frames": {key: {"name": name, "art": art.svg(800, 1000, body)} for key, (name, body) in designs.FRAMES.items()}, "emoji": EMOJI,
            "topics": {key: {"name": name, "art": art.card(key), "motif": designs.MOTIFS[key], "colors": [{"name": n, "c": designs.tones(c.split())} for n, c in palettes], "lines": lines, "small": small}
                       for key, (name, palettes, lines, small) in TOPICS.items() if not yearend() or key in IN_YEAREND}}
    colors = "".join(f"--{k}:{v};" for k, v in palette(st.session_state["theme"]).items() if not k.startswith(("board", "tray")))
    code = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")          # 모임 이름에 태그가 들어 있어도 스크립트를 끊지 못한다
    with st.container(key="editor"):
        st.iframe(EDITOR.replace("__COLORS__", colors).replace("__FONT__", FONT_URL).replace("__DATA__", code))


EDITOR = r"""<!DOCTYPE html><html lang="ko"><meta charset="utf-8">
<style>
@import url("__FONT__");
@import url("https://fonts.googleapis.com/css2?family=Bagel+Fat+One&family=Black+Han+Sans&family=Dancing+Script:wght@700&family=Gaegu:wght@700&family=Gowun+Batang:wght@700&family=Jua&family=Nanum+Pen+Script&display=swap");
:root { __COLORS__ --muted: #5C646B; }
* { box-sizing: border-box; } html { overflow: hidden; }
body { margin: 0; padding: 4px 4px 12px; color: var(--ink); font-family: "Pretendard", "Noto Sans KR", sans-serif; font-size: 15px; word-break: keep-all; }
button, select, textarea, input { font: inherit; color: inherit; }
button { cursor: pointer; font-weight: 800; background: #fff; border: 2px solid var(--ink); border-radius: 16px; min-height: 44px; padding: 8px 14px; box-shadow: 0 4px 0 var(--ink); transition: transform .1s, box-shadow .1s; }
button:hover { transform: translateY(-1px); box-shadow: 0 5px 0 var(--ink); } button:active { transform: translateY(3px); box-shadow: 0 1px 0 var(--ink); } button:disabled { opacity: .4; box-shadow: none; transform: none; cursor: default; }
:is(button, select, textarea, input, canvas, summary):focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
.pill { border-radius: 999px; min-height: 38px; padding: 5px 13px; font-size: 13.5px; font-weight: 700; box-shadow: none; } .pill:hover, .pill:active { box-shadow: none; transform: none; }
.pill[aria-pressed=true] { background: var(--ink); color: #fff; }
.wrap { display: flex; flex-wrap: wrap; gap: 8px; } #topics { justify-content: center; margin-bottom: 14px; }
#designs { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 9px; margin-bottom: 18px; }
#designs button { padding: 5px 5px 6px; border-radius: 12px; box-shadow: none; border-width: 1.5px; font-size: 12.5px; font-weight: 700; min-height: 0; display: grid; gap: 5px; justify-items: center; align-content: start; }
#designs :is(img, .own) { width: 100%; aspect-ratio: 4 / 5; border-radius: 7px; display: block; object-fit: cover; } #designs .own { display: grid; place-items: center; font-size: 26px; background: repeating-linear-gradient(45deg, var(--bg) 0 8px, #fff 8px 16px); border: 1.5px dashed var(--muted); }
#designs button[aria-pressed=true] { background: var(--badge); border-width: 2.5px; box-shadow: 0 3px 0 var(--ink); }
.main { display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); gap: 20px; align-items: start; }
.frame { background: var(--bg); border: 2.5px solid var(--ink); border-radius: 20px; padding: 14px; }
canvas { display: block; width: 100%; height: auto; border-radius: 8px; touch-action: pan-y; cursor: grab; box-shadow: 0 3px 14px rgba(0,0,0,.16); } canvas.busy { touch-action: none; }
.done { justify-content: center; margin-top: 14px; } .go { background: var(--accent); color: var(--on); } .sub { background: var(--accent-sub); color: var(--on-sub); }
.ghost { background: transparent; border: 1.5px dashed var(--muted); color: var(--muted); box-shadow: none; font-size: 13.5px; } .ghost:hover, .ghost:active { box-shadow: none; }
h2 { font-size: 15px; font-weight: 800; margin: 18px 0 8px; } #tools > h2:first-child { margin-top: 0; }
.swatch { display: flex; align-items: center; gap: 7px; } .swatch i { width: 18px; height: 18px; border-radius: 50%; border: 1.5px solid var(--ink); }
.box { background: var(--bg); border: 2px solid var(--ink); border-radius: 18px; padding: 14px; margin-top: 16px; } .box h2 { margin-top: 0; }
textarea, .line { width: 100%; border: 2px solid var(--ink); border-radius: 12px; padding: 9px 11px; background: #fff; } textarea { min-height: 96px; resize: vertical; font-size: 16px; } .line { min-height: 44px; }
select { width: 100%; min-height: 44px; border: 2px solid var(--ink); border-radius: 12px; padding: 0 9px; background: #fff; }
label { display: grid; gap: 4px; font-weight: 700; font-size: 13.5px; margin-top: 10px; } .box label:first-of-type { margin-top: 0; } input[type=range] { width: 100%; accent-color: var(--ink); height: 28px; }
details { margin-top: 16px; border: 2px dashed var(--muted); border-radius: 18px; padding: 0 14px; } summary { cursor: pointer; font-weight: 800; padding: 13px 0; } details[open] { padding-bottom: 14px; } details > h2:first-of-type { margin-top: 4px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(46px, 1fr)); gap: 7px; }
.grid button { min-height: 46px; padding: 3px; font-size: 23px; line-height: 1; border-radius: 12px; box-shadow: none; border-width: 1.5px; background: var(--bg); } .grid img { width: 36px; height: 36px; display: block; margin: auto; }
.dots { margin-top: 10px; gap: 7px; } .dots button { width: 32px; height: 32px; min-height: 0; padding: 0; border-radius: 50%; box-shadow: none; } .dots button[aria-pressed=true] { outline: 3px solid var(--accent); outline-offset: 2px; }
input[type=color] { width: 44px; height: 32px; padding: 0; border: 2px solid var(--ink); border-radius: 10px; background: #fff; } .few { margin-top: 12px; } .few button { min-height: 40px; font-size: 13px; padding: 5px 11px; border-radius: 12px; box-shadow: 0 2px 0 var(--ink); }
#calls { margin-top: 8px; gap: 6px; } #calls .pill { min-height: 34px; padding: 3px 11px; font-size: 13px; border-width: 1.5px; }
#members { margin-top: 8px; max-height: 128px; overflow-y: auto; }
#say { min-height: 1.4em; text-align: center; font-size: 13.5px; font-weight: 700; margin: 8px 0 0; } .tip { font-size: 13px; color: var(--muted); margin: 8px 0 0; line-height: 1.5; } [hidden] { display: none !important; }
@media (max-width: 600px) { .main { grid-template-columns: 1fr; } .frame { padding: 8px; } #designs { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
</style>
<div class="wrap" id="topics" role="group" aria-label="카드 주제"></div>
<div id="designs" role="group" aria-label="카드 디자인"></div>
<div class="main">
  <div><div class="frame"><canvas id="card" width="800" height="1000" tabindex="0" aria-label="카드 미리보기. 글이나 스티커를 끌어 옮길 수 있습니다. 화살표 키로도 옮깁니다."></canvas></div>
    <div class="wrap done"><button class="go" id="save">⬇ 그림으로 저장</button><button class="sub" id="share" hidden>📤 공유하기</button><button class="ghost" id="undo">↶ 되돌리기</button><button class="ghost" id="reset">처음부터</button></div><p id="say" role="status"></p></div>
  <div id="tools">
    <div class="box" id="own" style="margin-top:0;margin-bottom:16px" hidden><h2>자유 템플릿</h2><div class="wrap"><button id="addown">🖼 내 템플릿 올리기</button></div><p class="tip">직접 만들었거나 써도 되는 그림을 배경으로 넣어 보세요. 그림 비율에 맞춰 카드 크기도 바뀝니다. 그림이 없으면 빈 카드로 시작합니다.</p>
      <div class="wrap" id="shapes" role="group" aria-label="빈 카드 모양" style="margin-top:10px"></div><label id="plainlabel">빈 카드 색<input type="color" id="plain"></label></div>
    <div class="box" style="margin-top:0"><h2>✏️ 글씨만 입력하세요</h2>
      <label>받는 사람 (안 써도 됩니다)<input class="line" id="w_n" maxlength="30" placeholder="예: 민지"></label><div class="wrap" id="members" role="group" aria-label="멤버 중에서 받는 사람 고르기"></div><div class="wrap" id="calls" role="group" aria-label="받는 사람을 부르는 말"></div><label>큰 글<textarea id="w_t" maxlength="300"></textarea></label><label>작은 글<input class="line" id="w_s" maxlength="60"></label><label>보내는 사람<input class="line" id="w_f" maxlength="60"></label></div>
    <h2>추천 문구</h2><div class="wrap" id="lines"></div>
    <h2>색</h2><div class="wrap" id="palettes" role="group" aria-label="카드 색"></div>
    <div class="wrap" style="margin-top:14px"><button id="addphoto">🖼 내 사진 넣기</button></div>
    <div class="box" id="edit" hidden><h2 id="what"></h2>
      <div id="textual"><textarea id="words" maxlength="300" aria-label="글 내용"></textarea><label style="margin-top:10px">글꼴<select id="font"></select></label></div>
      <label>크기<input type="range" id="size" min="20" max="600"></label><label>기울기<input type="range" id="turn" min="-180" max="180"></label>
      <div class="wrap dots" id="inks" role="group" aria-label="글자색"></div>
      <div class="wrap few"><button id="outline">테두리</button><button id="front">맨 앞으로</button><button id="back">맨 뒤로</button><button id="twin">하나 더</button><button id="drop">🗑 지우기</button></div></div>
    <details id="more"><summary>🎨 스티커로 더 꾸미기</summary><p class="tip" style="margin-top:0">카드 위의 글과 스티커는 끌어서 옮기고, 노란 손잡이로 크기와 기울기를 바꿉니다.</p><div class="grid" id="stickers"></div><div class="wrap" style="margin-top:12px"><button id="addtext">글 상자 더하기</button></div></details>
    <input type="file" id="file" accept="image/*" hidden>
  </div>
</div>
<script>
(function () {
  const DATA = __DATA__, W = window.parent, $ = id => document.getElementById(id), canvas = $("card"), pen = canvas.getContext("2d");
  const FONTS = [["Pretendard", "깔끔한 고딕", 800], ["Bagel Fat One", "통통한 베이글", 400], ["Jua", "둥근 주아", 400], ["Gaegu", "손글씨 개구", 700], ["Nanum Pen Script", "펜글씨", 400], ["Gowun Batang", "단정한 바탕", 700], ["Black Han Sans", "굵은 제목", 400], ["Dancing Script", "영문 필기체", 700]];
  const INKS = ["#FFFFFF", "#1B262C", "#E63946", "#FFD166", "#2D6A4F", "#5B8DB8", "#FF8FA3"], pictures = new Map(), SHAPES = [["세로", 1000], ["정사각", 800], ["가로", 560]];
  // 디자인마다 글이 놓이는 자리: [높이, 가장 큰 크기, 글꼴, 넘지 않을 높이]. s 작은 글, t 큰 글, f 보내는 사람. 글이 길면 저절로 작아진다
  const LAYOUTS = {
    art: { s: [330, 46, 7, 60], t: [510, 74, 1, 300], f: [705, 32, 0, 60], ink: 6 },
    minimal: { s: [410, 50, 7, 70], t: [585, 62, 5, 270], f: [838, 30, 5, 80], ink: 7 },
    arch: { s: [478, 46, 7, 66], t: [650, 54, 5, 270], f: [872, 28, 5, 80], ink: 7, wide: 430 },
    typo: { s: [662, 34, 0, 50], t: [800, 82, 6, 190], f: [943, 28, 0, 44], ink: 8, left: 56, wide: 690 },
    photo: { s: [690, 42, 7, 56], t: [806, 56, 5, 160], f: [925, 26, 5, 40], ink: 7, slot: [48, 48, 704, 590, 0] },
    letter: { s: [178, 48, 7, 60], t: [530, 68, 4, 480], f: [872, 38, 4, 60], ink: 7, left: 110, wide: 580, smallwide: 300 },
    free: { s: [.27, 46, 7, 60], t: [.5, 76, 1, 330], f: [.78, 32, 0, 60] },
  };
  const ART = { photo: { s: [605, 40, 7, 50], t: [705, 52, 1, 130], f: [812, 26, 0, 40], wide: 520, slot: [138, 138, 524, 420, -2.5] }, praise: { s: [262, 46, 7, 60], t: [460, 68, 1, 300], f: [690, 30, 0, 50], wide: 560 }, invite: { s: [262, 46, 7, 60], t: [530, 58, 1, 390], f: [800, 30, 0, 50] } };
  const layout = () => state.design === "art" ? { ...LAYOUTS.art, ...ART[state.topic] } : LAYOUTS[state.design];
  const height = () => state.design === "free" ? state.tall : 1000;
  const address = svg => "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  function picture(src) {                                                   // 그림은 한 번만 읽고, 다 읽히면 다시 그린다
    if (!pictures.has(src)) { const image = new Image(); image.onload = draw; image.src = src; pictures.set(src, image); }
    return pictures.get(src);
  }
  const kept = (W.__partyCards = W.__partyCards || {});                     // 다른 탭에 다녀와도 만들던 카드가 남는다. 이 창의 메모리에만 둔다
  let state = kept[DATA.id] ? JSON.parse(kept[DATA.id]) : null, picked = -1, past = [];

  const topic = () => DATA.topics[state.topic], colors = () => topic().colors[state.color].c;
  const line = k => topic().lines[k].replace("__INVITE__", DATA.invite);
  const back = (name, design, c) => address((design === "art" ? DATA.topics[name].art : DATA.frames[design].art.replace(/\[\[M (\S+) (\S+) (\S+)\]\]/g, (_, x, y, k) => `<g transform="translate(${x} ${y}) scale(${k})">${DATA.topics[name].motif}</g>`)).replace(/\{\{(\d)\}\}/g, (_, n) => c[n]));
  const light = hex => { const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16)); return r * .3 + g * .59 + b * .11 > 150; };
  const inkOf = () => state.design === "free" ? (state.own ? (state.dark ? "#FFFFFF" : "#1B262C") : light(state.plain) ? "#1B262C" : "#FFFFFF") : colors()[layout().ink];
  const role = r => state.items.find(t => t.role === r);
  const CALLS = [["To.", n => "To. " + n], ["Dear.", n => "Dear. " + n], ["~에게", n => n + "에게"], ["~께", n => n + "께"], ["이름만", n => n]];
  function greet(name) {                                                     // 이름에 고른 말을 붙인다. '민지한테'처럼 직접 다 쓰면 그대로 둔다
    const n = name.trim();
    return !n || /^(to|dear)\b|(에게|한테|께)[,.!~ ]*$/i.test(n) ? n : CALLS[state.call || 0][1](n);
  }
  const nameSize = tall => Math.round(clamp(tall * .16, [28, 44])), nameRoom = tall => Math.round(nameSize(tall) * 1.5);
  function nameSpot() {                                                      // 받는 사람은 큰 글 자리의 위쪽에 놓는다. 낮은 카드에서는 작은 글과 겹치지 않게 내린다
    const L = layout(), H = height(), y = v => v <= 1 ? v * H : v, full = Math.min(L.t[3], H * .42), top = y(L.t[0]) - full / 2, down = Math.max(0, y(L.s[0]) + L.s[1] * .62 - top);
    return { y: top + down + nameRoom(full) / 2, size: nameSize(full), room: nameRoom(full), taken: down + nameRoom(full) };
  }
  function place() {                                                         // 세 가지 글을 디자인의 자리에 다시 놓는다. 스티커와 더한 글은 그대로 둔다
    const L = layout(), H = height(), y = v => v <= 1 ? v * H : v, others = state.items.filter(t => !t.role), texts = [];
    const N = nameSpot(), taken = greet(state.words.n) ? N.taken : 0, spots = { ...L, n: [N.y, N.size, L.t[2], N.room] };
    for (const r of ["s", "n", "t", "f"]) {
      const [at, size, font, tall] = spots[r], words = r === "n" ? greet(state.words.n) : state.words[r];
      texts.push({ kind: "text", role: r, words, x: L.left || 400, y: y(at) + (r === "t" ? taken / 2 : 0), left: !!L.left, size, big: size, tall: Math.min(tall, H * .42) - (r === "t" ? taken : 0), wide: (r === "s" && L.smallwide) || L.wide || 660, turn: 0, font: r === "s" && /[가-힣]/.test(words) ? 5 : font, ink: null, edge: false });
    }
    state.items = [...texts, ...others.map(t => ({ ...t, y: Math.min(t.y, H) }))];
  }
  function fresh(name, design) {
    const t = DATA.topics[name];
    state = { v: 2, topic: name, design, color: 0, items: [], touched: {}, words: { n: "", s: t.small, t: t.lines[0].replace("__INVITE__", DATA.invite), f: DATA.from }, slot: null, own: null, dark: false, plain: "#FDF6EC", tall: 1000 };
    place(); picked = -1;
  }
  function keep() { const now = JSON.stringify(state); if (past[past.length - 1] !== now) past.push(now); if (past.length > 25) past.shift(); kept[DATA.id] = now; $("undo").disabled = past.length < 2; }

  // ---- 그리기
  const fontOf = t => `${FONTS[t.font][2]} ${t.size}px "${FONTS[t.font][0]}", "Pretendard", "Malgun Gothic", sans-serif`;
  const asked = new Set();
  function rowsOf(t) {                                                      // 넓은 글은 단어, 그래도 넓으면 글자에서 줄을 바꾼다
    pen.font = fontOf(t);
    const rows = [], wide = t.wide || 700;
    for (const raw of t.words.split("\n")) {
      let row = "";
      for (const part of raw.split(/(?<= )/)) {
        if (pen.measureText((row + part).trimEnd()).width <= wide) { row += part; continue; }
        if (row) { rows.push(row.trimEnd()); row = ""; }
        for (const ch of part) { if (row && pen.measureText(row + ch).width > wide) { rows.push(row); row = ""; } row += ch; }
      }
      rows.push(row.trimEnd());
    }
    return rows;
  }
  function measure(t) {
    const key = FONTS[t.font][0] + t.words;
    if (!asked.has(key)) { asked.add(key); document.fonts.load(`${FONTS[t.font][2]} 40px "${FONTS[t.font][0]}"`, t.words || "가").then(draw, () => {}); }      // 쓴 글자가 든 글꼴 조각을 받은 뒤 다시 그린다
    if (t.big) {                                                             // 자리에 맞을 때까지 줄인다. 단어 중간에서 끊기지 않는 크기를 먼저 찾는다
      const widest = () => { pen.font = fontOf(t); return Math.max(0, ...t.words.split(/\s+/).map(w => pen.measureText(w).width)); };
      for (t.size = t.big; t.size > 20 && (rowsOf(t).length * t.size * 1.35 > t.tall || (t.size > 34 && widest() > t.wide)); t.size -= 2);
    }
    const rows = rowsOf(t);
    return { rows, w: Math.max(30, ...rows.map(r => pen.measureText(r).width)), h: rows.length * t.size * 1.35 };
  }
  function box(t) {
    if (t.kind === "text") return measure(t);
    if (t.kind === "photo") { const i = picture(t.src); return { w: t.size, h: t.size * ((i.naturalHeight / i.naturalWidth) || 1) }; }
    return { w: t.size, h: t.size };
  }
  const middle = (t, b) => t.left ? t.x + b.w / 2 : t.x;                     // 왼쪽 맞춤 글은 x가 왼쪽 끝이다
  function cover(image, x, y, w, h) {                                        // 빈틈없이 채우고 넘치는 곳은 자른다
    const k = Math.max(w / image.naturalWidth, h / image.naturalHeight), sw = w / k, sh = h / k;
    pen.drawImage(image, (image.naturalWidth - sw) / 2, (image.naturalHeight - sh) / 2, sw, sh, x, y, w, h);
  }
  function paint(withMarks, scale = 1) {
    const c = colors(), L = layout(), H = height();
    if (canvas.width !== 800 * scale || canvas.height !== Math.round(H * scale)) { canvas.width = 800 * scale; canvas.height = Math.round(H * scale); }
    pen.setTransform(scale, 0, 0, scale, 0, 0); pen.fillStyle = state.design === "free" ? state.plain : c[8]; pen.fillRect(0, 0, 800, H);
    const image = state.design === "free" ? state.own && picture(state.own) : picture(back(state.topic, state.design, c));
    if (image && image.complete && image.naturalWidth) state.own && state.design === "free" ? cover(image, 0, 0, 800, H) : pen.drawImage(image, 0, 0, 800, 1000);
    if (L.slot && state.slot) {
      const [x, y, w, h, turn] = L.slot, photo = picture(state.slot);
      if (photo.complete && photo.naturalWidth) { pen.save(); pen.translate(400, turn ? 480 : 0); pen.rotate(turn * Math.PI / 180); pen.translate(-400, turn ? -480 : 0); cover(photo, x, y, w, h); pen.restore(); }
    }
    state.items.forEach((t, k) => {
      const b = box(t);
      if (t.kind === "text" && !t.words.trim() && k !== picked) return;
      pen.save(); pen.translate(middle(t, b), t.y); pen.rotate(t.turn * Math.PI / 180);
      if (t.kind === "text") {
        pen.font = fontOf(t); pen.textAlign = t.left ? "left" : "center"; pen.textBaseline = "middle"; const ink = t.ink || inkOf(), x = t.left ? -b.w / 2 : 0; pen.fillStyle = ink;
        b.rows.forEach((row, i) => {
          const y = (i - (b.rows.length - 1) / 2) * t.size * 1.35;
          if (t.edge) { pen.lineJoin = "round"; pen.lineWidth = Math.max(5, t.size * .17); pen.strokeStyle = light(ink) ? "#1B262C" : "#fff"; pen.strokeText(row, x, y); }
          pen.fillText(row, x, y);
        });
      } else if (t.kind === "emoji") { pen.font = `${t.size * .8}px "Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji", sans-serif`; pen.textAlign = "center"; pen.textBaseline = "middle"; pen.fillStyle = "#000"; pen.fillText(t.mark, 0, t.size * .05); }
      else {
        const image = picture(t.kind === "photo" ? t.src : address(DATA.stickers[t.mark]));
        if (image.complete && image.naturalWidth) {
          if (t.kind === "photo") { pen.save(); pen.shadowColor = "rgba(0,0,0,.28)"; pen.shadowBlur = 16; pen.shadowOffsetY = 6; pen.fillStyle = "#fff"; pen.fillRect(-b.w / 2 - 12, -b.h / 2 - 12, b.w + 24, b.h + 24); pen.restore(); }
          pen.drawImage(image, -b.w / 2, -b.h / 2, b.w, b.h);
        }
      }
      if (withMarks && k === picked) {
        pen.setLineDash([10, 7]); pen.lineWidth = 3; pen.strokeStyle = "#fff"; pen.strokeRect(-b.w / 2 - 12, -b.h / 2 - 12, b.w + 24, b.h + 24); pen.lineDashOffset = 8; pen.strokeStyle = "#1B262C"; pen.strokeRect(-b.w / 2 - 12, -b.h / 2 - 12, b.w + 24, b.h + 24); pen.setLineDash([]);
        const [hx, hy] = grip(b); pen.beginPath(); pen.arc(hx, hy, 20, 0, 7); pen.fillStyle = "#F4D35E"; pen.fill(); pen.lineWidth = 4; pen.stroke();
        pen.fillStyle = "#1B262C"; pen.font = '800 24px "Pretendard", sans-serif'; pen.textAlign = "center"; pen.textBaseline = "middle"; pen.fillText("⤡", hx, hy + 1);
      }
      pen.restore();
    });
  }
  const grip = b => [Math.min(b.w / 2 + 12, 380), Math.min(b.h / 2 + 12, 480)];
  let waiting = false;
  function draw() { if (!waiting && state) { waiting = true; requestAnimationFrame(() => { waiting = false; paint(true); }); } }

  // ---- 끌어 옮기기. 노란 손잡이는 크기와 기울기를 함께 바꾼다
  const spot = e => { const r = canvas.getBoundingClientRect(); return [(e.clientX - r.left) * 800 / r.width, (e.clientY - r.top) * height() / r.height]; };
  const inside = (t, b, x, y) => { const a = -t.turn * Math.PI / 180, dx = x - middle(t, b), dy = y - t.y; return [dx * Math.cos(a) - dy * Math.sin(a), dx * Math.sin(a) + dy * Math.cos(a)]; };
  const limits = t => t.kind === "text" ? [20, 180] : [40, 760], clamp = (v, [a, b]) => Math.min(b, Math.max(a, v));
  let held = null;
  function hit(x, y) {
    const now = state.items[picked];
    if (now) { const b = box(now), [ix, iy] = inside(now, b, x, y), [hx, hy] = grip(b); if (Math.hypot(ix - hx, iy - hy) < 42) return [picked, true]; }
    for (let k = state.items.length - 1; k >= 0; k--) { const t = state.items[k], b = box(t); if (t.kind === "text" && !t.words.trim()) continue; const [ix, iy] = inside(t, b, x, y); if (Math.abs(ix) < b.w / 2 + 14 && Math.abs(iy) < b.h / 2 + 14) return [k, false]; }
    return [-1, false];
  }
  canvas.addEventListener("touchstart", e => { const p = e.touches[0]; if (hit(...spot(p))[0] >= 0) e.preventDefault(); }, { passive: false });      // 빈 곳을 밀면 화면이 넘어가고, 글이나 스티커를 밀면 그것이 움직인다
  canvas.addEventListener("pointerdown", e => {
    const [x, y] = spot(e), before = picked, [k, grow] = hit(x, y);
    picked = k; held = null;
    if (k >= 0) {
      const t = state.items[k], cx = middle(t, box(t));
      held = grow ? { grow, far: Math.hypot(x - cx, y - t.y), angle: Math.atan2(y - t.y, x - cx), size: t.size, turn: t.turn, cx } : { dx: x - t.x, dy: y - t.y };
      canvas.setPointerCapture(e.pointerId); canvas.classList.add("busy");
    } else if (before < 0 && layout().slot && !state.slot) { const [sx, sy, w, h] = layout().slot; if (x > sx && x < sx + w && y > sy && y < sy + h) wantSlot = true; }
    show();
  });
  let wantSlot = false;
  canvas.addEventListener("click", () => { if (wantSlot) { wantSlot = false; pick("slot"); } });                                         // 사진 자리를 누르면 사진을 고른다
  canvas.addEventListener("pointermove", e => {
    if (!held) return;
    const [x, y] = spot(e), t = state.items[picked];
    if (held.grow) {
      if (t.big) { t.big = 0; t.wide = 740; }                                                                                          // 직접 크기를 바꾼 글은 저절로 줄이지 않는다
      t.size = Math.round(clamp(held.size * Math.hypot(x - held.cx, y - t.y) / Math.max(20, held.far), limits(t)));
      let turn = held.turn + (Math.atan2(y - t.y, x - held.cx) - held.angle) * 180 / Math.PI; turn = Math.round(((turn + 180) % 360 + 360) % 360 - 180); t.turn = Math.abs(turn) < 4 ? 0 : turn;
    } else { t.x = clamp(x - held.dx, [0, 800]); t.y = clamp(y - held.dy, [0, height()]); if (!t.left && Math.abs(t.x - 400) < 9) t.x = 400; }      // 가운데에 가까우면 딱 붙는다
    draw(); sliders();
  });
  for (const name of ["pointerup", "pointercancel"]) canvas.addEventListener(name, () => { canvas.classList.remove("busy"); if (held) { held = null; keep(); } });
  canvas.addEventListener("keydown", e => {
    const t = state.items[picked], step = { ArrowLeft: [-8, 0], ArrowRight: [8, 0], ArrowUp: [0, -8], ArrowDown: [0, 8] }[e.key];
    if (!t) return;
    if (step) { e.preventDefault(); t.x = clamp(t.x + step[0], [0, 800]); t.y = clamp(t.y + step[1], [0, height()]); draw(); keep(); }
    if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); $("drop").click(); }
  });

  // ---- 버튼과 칸
  function make(parent, label, act, cls = "") { const b = document.createElement("button"); b.type = "button"; b.className = cls; if (typeof label === "string") b.textContent = label; else b.append(label); b.onclick = act; $(parent).append(b); return b; }
  function add(item) { if (state.items.length >= 40) return say("한 카드에는 40개까지 넣을 수 있습니다."); state.items.push(item); picked = state.items.length - 1; keep(); show(); }
  const say = words => { $("say").textContent = words; };
  function sliders() { const t = state.items[picked]; if (!t) return; [$("size").min, $("size").max] = limits(t); $("size").value = t.size; $("turn").value = t.turn; }
  function makeRoom(before, after) {                                        // 받는 사람이 생기거나 없어지면 큰 글을 그만큼 옮긴다
    const t = role("t"); if (before === after || !t || !t.big) return;
    const room = nameSpot().taken * (after ? 1 : -1); t.y += room / 2; t.tall -= room;
  }
  function write(r, words) {                                                // 세 칸 가운데 하나에 쓴 글을 카드에 옮긴다
    if (r === "n") makeRoom(!!greet(state.words.n), !!greet(words));
    state.words[r] = words; let t = role(r);
    if (!t) { const mine = state.items; place(); state.items = [...mine, role(r)]; t = role(r); }                                       // 지운 글을 다시 쓰면 제자리에 돌아온다
    t.words = r === "n" ? greet(words) : words; if (r === "s" && t.big) t.font = /[가-힣]/.test(words) ? 5 : layout().s[2];
  }
  function turnTo(change) { change(); place(); picked = -1; keep(); show(); }
  function show() {                                                         // 고른 것에 맞춰 도구를 바꾼다
    for (const id of ["topics", "designs", "palettes", "lines", "shapes", "calls"]) $(id).replaceChildren();
    for (const [name, t] of Object.entries(DATA.topics)) make("topics", t.name, () => {
      if (name === state.topic) return;
      turnTo(() => { state.topic = name; state.color = 0; if (!state.touched.t) state.words.t = line(0); if (!state.touched.s) state.words.s = t.small; });      // 직접 쓴 글은 주제를 바꿔도 남는다
    }, "pill").setAttribute("aria-pressed", name === state.topic);
    for (const [name, label] of [["art", "일러스트"], ...Object.entries(DATA.frames).map(([k, f]) => [k, f.name]), ["free", "자유 템플릿"]]) {
      let look; if (name === "free") { look = document.createElement(state.own ? "img" : "span"); if (state.own) look.src = state.own; else { look.className = "own"; look.textContent = "＋"; } } else { look = new Image(); look.src = back(state.topic, name, colors()); }
      look.alt = ""; const b = make("designs", look, () => { if (name !== state.design) turnTo(() => { state.design = name; }); }); b.append(label); b.setAttribute("aria-pressed", name === state.design);
    }
    topic().colors.forEach((p, k) => { const b = make("palettes", "", () => { state.color = k; keep(); show(); }, "pill swatch"); for (const n of [7, 2, 3]) { const i = document.createElement("i"); i.style.background = p.c[n]; b.append(i); } b.append(p.name); b.setAttribute("aria-pressed", k === state.color); });
    $("palettes").hidden = $("palettes").previousElementSibling.hidden = state.design === "free";
    topic().lines.forEach((_, k) => make("lines", k === 0 && state.topic === "invite" ? "우리 모임 정보" : line(k).replace(/\n+/g, " "), () => { write("t", line(k)); state.touched.t = false; keep(); show(); }, "pill"));
    CALLS.forEach(([label], k) => make("calls", label, () => { state.call = k; write("n", state.words.n); keep(); show(); }, "pill").setAttribute("aria-pressed", (state.call || 0) === k));
    $("members").replaceChildren(); $("members").hidden = !DATA.members.length;
    for (const m of DATA.members) make("members", m, () => { write("n", state.words.n === m ? "" : m); keep(); show(); }, "pill").setAttribute("aria-pressed", state.words.n === m);
    for (const r of ["n", "s", "t", "f"]) if ($("w_" + r).value !== state.words[r]) $("w_" + r).value = state.words[r];
    $("own").hidden = state.design !== "free"; $("plain").value = state.plain; $("addown").textContent = state.own ? "🖼 다른 템플릿으로 바꾸기" : "🖼 내 템플릿 올리기"; $("plainlabel").hidden = $("shapes").hidden = !!state.own;
    for (const [label, tall] of SHAPES) make("shapes", label, () => turnTo(() => { state.tall = tall; }), "pill").setAttribute("aria-pressed", state.tall === tall);
    $("addphoto").textContent = layout().slot ? (state.slot ? "🖼 사진 바꾸기" : "🖼 사진 자리에 내 사진 넣기") : "🖼 내 사진 넣기";
    const t = state.items[picked]; $("edit").hidden = !t;
    if (t) {
      const isText = t.kind === "text"; $("what").textContent = isText ? "고른 글 꾸미기" : t.kind === "photo" ? "고른 사진 꾸미기" : "고른 스티커 꾸미기";
      for (const id of ["textual", "inks", "outline"]) $(id).hidden = !isText;
      if (isText) {
        $("words").hidden = !!t.role; if ($("words").value !== t.words) $("words").value = t.words; $("font").value = t.font; $("outline").textContent = t.edge ? "테두리 빼기" : "테두리 넣기"; $("inks").replaceChildren();
        for (const ink of INKS) { const b = make("inks", "", () => { t.ink = ink; keep(); show(); }); b.style.background = ink; b.title = ink; b.setAttribute("aria-label", "글자색 " + ink); b.setAttribute("aria-pressed", (t.ink || inkOf()) === ink); }
        const any = document.createElement("input"); any.type = "color"; any.value = t.ink || inkOf(); any.setAttribute("aria-label", "다른 글자색 고르기"); any.oninput = () => { t.ink = any.value; draw(); }; any.onchange = keep; $("inks").append(any);
      }
      sliders();
    }
    draw(); fit();
  }
  FONTS.forEach(([name, label], k) => $("font").append(new Option(label, k)));
  for (const [name, svg] of Object.entries(DATA.stickers)) { const i = new Image(); i.src = address(svg); i.alt = ""; const b = make("stickers", i, () => add({ kind: "drawn", mark: name, x: 400 + (Math.random() - .5) * 300, y: height() * .8, size: 150, turn: 0 })); b.title = name; b.setAttribute("aria-label", name + " 스티커"); }
  for (const mark of DATA.emoji) make("stickers", mark, () => add({ kind: "emoji", mark, x: 400 + (Math.random() - .5) * 300, y: height() * .8, size: 120, turn: 0 })).setAttribute("aria-label", mark + " 스티커");
  for (const r of ["n", "s", "t", "f"]) { $("w_" + r).oninput = () => { state.touched[r] = true; write(r, $("w_" + r).value); draw(); }; $("w_" + r).onchange = () => { keep(); if (r === "n") show(); }; }
  $("words").oninput = () => { state.items[picked].words = $("words").value; draw(); }; $("words").onchange = keep;
  $("font").onchange = () => { state.items[picked].font = +$("font").value; keep(); draw(); };
  $("size").oninput = () => { const t = state.items[picked]; if (t.big) { t.big = 0; t.wide = 740; } t.size = +$("size").value; draw(); }; $("turn").oninput = () => { state.items[picked].turn = +$("turn").value; draw(); }; $("size").onchange = $("turn").onchange = keep;
  $("outline").onclick = () => { const t = state.items[picked]; t.edge = !t.edge; keep(); show(); };
  $("front").onclick = () => { state.items.push(...state.items.splice(picked, 1)); picked = state.items.length - 1; keep(); show(); };
  $("back").onclick = () => { state.items.unshift(...state.items.splice(picked, 1)); picked = 0; keep(); show(); };
  $("twin").onclick = () => { const t = { ...state.items[picked] }; delete t.role; add({ ...t, big: 0, x: clamp(t.x + 40, [0, 800]), y: clamp(t.y + 40, [0, height()]) }); };
  $("drop").onclick = () => { const [t] = state.items.splice(picked, 1); if (t && t.role) { if (t.role === "n") makeRoom(true, false); state.words[t.role] = ""; } picked = -1; keep(); show(); };
  $("addtext").onclick = () => add({ kind: "text", words: "여기에 쓰기", x: 400, y: height() * .85, size: 48, wide: 700, turn: 0, font: 2, ink: null, edge: false });
  $("undo").onclick = () => { if (past.length < 2) return; past.pop(); state = JSON.parse(past[past.length - 1]); kept[DATA.id] = past[past.length - 1]; picked = -1; $("undo").disabled = past.length < 2; show(); };
  $("reset").onclick = () => { fresh(state.topic, state.design); keep(); show(); };
  $("plain").oninput = () => { state.plain = $("plain").value; draw(); }; $("plain").onchange = () => { keep(); show(); };
  let use = "photo";
  function pick(what) { use = what; $("file").click(); }
  $("addphoto").onclick = () => pick(layout().slot ? "slot" : "photo"); $("addown").onclick = () => pick("own");
  $("file").onchange = () => {                                              // 큰 사진은 줄여서 쓴다. 서버로 올리지 않는다
    const file = $("file").files[0]; $("file").value = ""; if (!file) return;
    const url = URL.createObjectURL(file), image = new Image();
    image.onload = () => {
      const most = use === "photo" ? 1000 : 1600, k = Math.min(1, most / Math.max(image.naturalWidth, image.naturalHeight)), small = document.createElement("canvas"), ink = small.getContext("2d"); small.width = Math.max(1, Math.round(image.naturalWidth * k)); small.height = Math.max(1, Math.round(image.naturalHeight * k));
      ink.fillStyle = "#fff"; ink.fillRect(0, 0, small.width, small.height); ink.drawImage(image, 0, 0, small.width, small.height); URL.revokeObjectURL(url);      // 투명한 곳은 흰색으로 채운다
      const src = small.toDataURL("image/jpeg", .9); say("");
      if (use === "photo") return add({ kind: "photo", src, x: 400, y: height() / 2, size: 360, turn: -3 });
      if (use === "slot") { state.slot = src; keep(); return show(); }
      const one = document.createElement("canvas"); one.width = one.height = 1; const dot = one.getContext("2d"); dot.drawImage(small, small.width * .15, small.height * .2, small.width * .7, small.height * .6, 0, 0, 1, 1); const [r, g, b] = dot.getImageData(0, 0, 1, 1).data;
      turnTo(() => { state.own = src; state.dark = r * .3 + g * .59 + b * .11 < 140; state.tall = Math.round(clamp(800 * small.height / small.width, [400, 1600])); });      // 어두운 그림에는 흰 글씨를 쓴다
    };
    image.onerror = () => { URL.revokeObjectURL(url); say("이 그림은 열 수 없습니다. JPG나 PNG로 다시 골라 주세요."); };
    image.src = url;
  };
  const export_ = () => new Promise(done => { paint(false, 2); canvas.toBlob(b => { paint(true); done(b); }, "image/png"); });      // 저장할 때만 두 배로 크게 그린다
  const fileName = () => "party_card" + (state.words.n.trim() ? "_" + state.words.n.trim().replace(/[\\/:*?"<>|.\s]+/g, "_") : "") + ".png";      // 여러 명에게 만들 때 파일이 구분된다
  $("save").onclick = async () => { const a = document.createElement("a"); a.href = URL.createObjectURL(await export_()); a.download = fileName(); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); say("카드를 저장했습니다."); };
  try { $("share").hidden = !(W.navigator.canShare && W.navigator.canShare({ files: [new W.File([""], "card.png", { type: "image/png" })] })); } catch (e) {}
  $("share").onclick = async () => { try { await W.navigator.share({ files: [new W.File([await export_()], fileName(), { type: "image/png" })] }); } catch (e) { if (e.name !== "AbortError") say("여기서는 공유 창을 열 수 없습니다. 저장한 뒤 보내 주세요."); } };

  function fit() { if (window.frameElement) window.frameElement.style.height = Math.ceil(document.body.getBoundingClientRect().height) + 2 + "px"; }
  new ResizeObserver(fit).observe(document.body);
  const preset = DATA.preset, seen = DATA.id + " preset";
  if (preset && kept[seen] !== preset.n) {                                   // 추첨 결과에서 넘어왔으면 그 결과로 새 카드를 연다
    kept[seen] = preset.n; fresh(preset.topic, "art"); state.words = { n: "", s: preset.head, t: preset.words, f: DATA.from }; state.touched = { s: true, t: true }; place(); role("t").font = 2;
  }
  if (!state || state.v !== 2 || state.words.n === undefined) fresh(DATA.start, "art");
  keep(); show();
})();
</script></html>"""
