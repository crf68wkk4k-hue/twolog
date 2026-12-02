"""투로그 v69 확인 — 「새 리스트」 테두리 제거 · 탭 포인트 색을 앱 전체 주요 버튼까지

    python3 tests/v69.py

1) 버전 — sw.js «twolog-v69» · app.js APP_VERSION "v69" · 설정 맨 위 「버전 v69」
2) 노트 — 「새 리스트」 카드에 테두리선이 «완전히» 없음 (border 0 · 그림자 0 · outline 0)
   · 모양·크기는 그대로 (다른 카드와 같은 폭 · 모서리 16px · 높이 96px 이상)
   · 바탕은 노트 포인트 색 14% · ＋와 글씨는 진한 톤
3) 가계부 — 「- 지출하기」가 노트 포인트 색 (글씨는 바탕 밝기에 따라 자동) · 「+ 입금하기」는 서브 톤
   · 진행률 바 채움도 노트 포인트 색 · 지출 시트의 「추가하기」도 노트 색
4) 리뷰 — 「Add」가 노트 포인트 색 (글씨 자동)
5) 노트 시트 — 「저장하기」 노트 색 · 「카드 삭제」는 빨강 · 「새 다이어리」 노트 색
6) 탭 전체 — 오늘/캘린더/노트/사진첩에서 여는 시트의 주요 버튼이 «그 탭» 포인트 색
   (프로필 시트 = 오늘 · 일정 시트 = 캘린더 · 카드 시트 = 노트 · 사진 담기 = 사진첩)
   · 탭 색을 바꾸면 그 화면 버튼에 바로 반영
7) 설정 — 설정 시트의 「완료」는 포인트 색과 상관없이 기본 검정 (다크는 흰색)
8) 다크 모드 — 같은 규칙 (테두리 0 · 버튼 색 · 글씨 대비 · 빨강 삭제)
9) 콘솔/페이지 오류 0건

스크린샷 → downloads/twolog-screens/ (v69-*.png, 노트 색은 소영 폰과 같은 올리브)
"""
import base64, functools, http.server, json, os, re, socketserver, sys, tempfile, threading, time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOT = os.path.abspath(os.path.join(ROOT, "..", "downloads", "twolog-screens"))
os.makedirs(SHOT, exist_ok=True)

STUB = open(os.path.join(HERE, "stub-supabase.js"), encoding="utf-8").read()
ESM = re.compile(r"https://esm\.sh/.*")

# 사진 담기 시트까지 확인하려고 스모크 테스트의 작은 JPEG 을 그대로 씁니다
_SMOKE = open(os.path.join(HERE, "smoke.py"), encoding="utf-8").read()
_JB64 = re.search(r'JPEG_B64 = \(\n(.*?)\n\)', _SMOKE, re.S).group(1)
PHOTO = os.path.join(tempfile.mkdtemp(), "v69-photo.jpg")
with open(PHOTO, "wb") as _f:
    _f.write(base64.b64decode("".join(re.findall(r'"([^"]*)"', _JB64))
                             ))

fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  :: " + str(extra)) if extra else ""))
    if not cond:
        fails.append(name)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.ThreadingTCPServer.allow_reuse_address = True
PORT = 0


def serve():
    global PORT
    handler = functools.partial(Quiet, directory=ROOT)
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    PORT = httpd.server_address[1]
    httpd.serve_forever()


threading.Thread(target=serve, daemon=True).start()
time.sleep(0.8)
URL = "http://127.0.0.1:%d/" % PORT

LIB = "/workspace/.libs/usr/lib/x86_64-linux-gnu"
CHROMES = [
    None,
    "/workspace/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell",
    "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome",
]


def launch(p):
    env = dict(os.environ)
    if os.path.isdir(LIB):
        env["LD_LIBRARY_PATH"] = LIB
    last = None
    for exe in CHROMES:
        try:
            kw = {"args": ["--no-sandbox"], "env": env}
            if exe:
                kw["executable_path"] = exe
            return p.chromium.launch(**kw)
        except Exception as e:  # noqa: BLE001
            last = e
    raise last


def new_ctx(browser, **kw):
    args = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                device_scale_factor=2)
    args.update(kw)
    return browser.new_context(**args)


def watch(page, bucket):
    page.on("pageerror", lambda e: bucket.append("pageerror: " + str(e)))
    page.on("console", lambda m: bucket.append("console: " + m.text) if m.type == "error" else None)


def stub_route(page):
    page.route(ESM, lambda route: route.fulfill(status=200, content_type="application/javascript", body=STUB))


def hex_rgb(hexv):
    h = str(hexv or "").strip().lstrip("#")
    if len(h) != 6:
        return None
    return "rgb(%d, %d, %d)" % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


ACC = {"home": "#EFD353", "cal": "#B4D8D4", "diary": "#D2CBE3", "photo": "#F2CFC9"}
# 라이트: 흰 바탕에서 또렷하게 «진하게» / 다크: «밝게» 로 칠해진 톤
WANT = {
    "light": {"note": "rgb(115, 112, 124)", "note_ink": "rgb(255, 255, 255)",
              "cal": "rgb(98, 119, 116)", "home": "rgb(131, 115, 45)",
              "photo": "rgb(132, 114, 110)", "def": "rgb(17, 17, 17)"},
    "dark": {"note": "rgb(210, 203, 227)", "note_ink": "rgb(17, 17, 17)",
             "cal": "rgb(180, 216, 212)", "home": "rgb(239, 211, 83)",
             "photo": "rgb(242, 207, 201)", "def": "rgb(242, 242, 242)"},
}

# 위저드: 데모 상태에 가계부·리뷰 속지를 하나씩 더해 두고 그 화면으로 옮깁니다
SEED_LISTS = """() => {
  const S = window.__app.state;
  S.lists = S.lists || [];
  if (!S.lists.some(l => l.id === 'lexp')) S.lists.push({id: 'lexp', title: '우리 가계부', emoji: '', kind: 'expense', items: []});
  if (!S.lists.some(l => l.id === 'lrev')) S.lists.push({id: 'lrev', title: '맛집 리뷰', emoji: '', kind: 'review', items: []});
  S.noteOrder = S.noteOrder || [];
  ['list:lexp', 'list:lrev'].forEach(k => { if (S.noteOrder.indexOf(k) < 0) S.noteOrder.push(k); });
  window.__app.rerender();
}"""


def seg(page, key):
    page.evaluate("(k) => { window.__app.state.ui.seg = k; window.__app.rerender(); }", key)
    page.wait_for_timeout(650)


NOTE_CARD_JS = """() => {
  const card = document.querySelector('#s-diary .ncard.new');
  const normal = document.querySelector('#s-diary .ncard:not(.new)');
  if (!card) return null;
  const cs = getComputedStyle(card);
  const ap = card.querySelector('.ap');
  const box = card.getBoundingClientRect();
  return {
    borderW: cs.borderTopWidth, borderStyle: cs.borderTopStyle,
    shadow: cs.boxShadow, outline: cs.outlineWidth + ' ' + cs.outlineStyle,
    bg: cs.backgroundColor, color: cs.color, ap: ap ? getComputedStyle(ap).color : '',
    w: Math.round(box.width), h: Math.round(box.height), r: cs.borderTopLeftRadius,
    normalW: normal ? Math.round(normal.getBoundingClientRect().width) : null,
    lt: card.className
  };
}"""


def alpha_of(rgba):
    m = re.match(r"rgba?\(([^)]+)\)", str(rgba or ""))
    if not m:
        return 1.0
    parts = [p.strip() for p in m.group(1).split(",")]
    return float(parts[3]) if len(parts) == 4 else 1.0


with sync_playwright() as p:
    browser = launch(p)

    # ==================================================================
    # 0. 버전
    # ==================================================================
    c0 = new_ctx(browser)
    p0 = c0.new_page()
    sw = p0.request.get(URL + "sw.js").text()
    app_js = p0.request.get(URL + "app.js").text()
    check("sw.js 캐시 twolog-v69", 'const VERSION = "twolog-v69"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v69", 'var APP_VERSION = "v69"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    p0.close()
    c0.close()

    # ==================================================================
    # 1~6. 라이트 · 다크 — 로컬 데모
    # ==================================================================
    for mode in ("light", "dark"):
        w = WANT[mode]
        sfx = "" if mode == "light" else " (다크)"
        errs = []
        ctx = new_ctx(browser, color_scheme=mode)
        ctx.add_init_script("window.__TWOLOG_MODE = 'local';")
        pg = ctx.new_page()
        watch(pg, errs)
        stub_route(pg)
        pg.goto(URL + "?demo=1", wait_until="networkidle")
        pg.wait_for_timeout(1300)
        pg.evaluate("(m) => window.__app.setMode(m)", mode)
        pg.wait_for_timeout(350)
        pg.evaluate("(acc) => { window.__app.state.theme.tabAccents = acc; window.__app.rerender(); }", ACC)
        pg.wait_for_timeout(500)

        # 설정 맨 위 버전
        pg.evaluate("() => window.__app.go('set')")
        pg.wait_for_timeout(400)
        ver = pg.evaluate("() => (document.querySelector('#s-set .app-ver') || {}).textContent || ''")
        check("설정 맨 위 「버전 v69」" + sfx, ver.strip() == "버전 v69", ver)

        # ---------- 노트 — 「새 리스트」 테두리 0 ----------
        pg.evaluate("() => window.__app.go('diary')")
        pg.wait_for_timeout(750)
        card = pg.evaluate(NOTE_CARD_JS)
        check("「새 리스트」 카드 테두리 0px" + sfx,
              card and card["borderW"] == "0px" and card["borderStyle"] == "none",
              (card or {}).get("borderW"), )
        check("「새 리스트」 카드 그림자·outline 0 (테두리선 없음)" + sfx,
              card and card["shadow"] == "none" and card["outline"].startswith("0px"),
              card and (card["shadow"], card["outline"]))
        check("「새 리스트」 바탕 = 노트 포인트 색 14%" + sfx,
              card and alpha_of(card["bg"]) == 0.14, card and card["bg"])
        check("「새 리스트」 ＋·글씨 = 진한 노트 포인트 색" + sfx,
              card and card["color"] == w["note"] and card["ap"] == w["note"],
              card and (card["color"], card["ap"]))
        check("「새 리스트」 모양·크기 그대로 (폭·모서리 16px·높이 96 이상)" + sfx,
              card and card["w"] == card["normalW"] and card["r"] == "16px" and card["h"] >= 96,
              card and (card["w"], card["normalW"], card["r"], card["h"]))
        check("「새 리스트」에 얇은 테두리용 클래스가 남지 않음" + sfx,
              card and "lt" not in card["lt"].split(), card and card["lt"])

        # ---------- 가계부 — 지출하기 ----------
        pg.evaluate(SEED_LISTS)
        pg.wait_for_timeout(600)
        seg(pg, "list:lexp")
        led = pg.evaluate("""() => {
          const o = document.querySelector('#s-diary .exp-act.out');
          const i = document.querySelector('#s-diary .exp-act.in');
          const bar = document.querySelector('#s-diary .exp-bar i');
          const cell = document.querySelector('#s-diary .exp-cell.today .exp-cell-n');
          return {
            out: o ? {bg: getComputedStyle(o).backgroundColor, ink: getComputedStyle(o).color,
                      txt: o.textContent.replace(/\\s+/g, '')} : null,
            in: i ? {bg: getComputedStyle(i).backgroundColor, ink: getComputedStyle(i).color,
                     txt: i.textContent.replace(/\\s+/g, '')} : null,
            bar: bar ? getComputedStyle(bar).backgroundColor : null,
            cell: cell ? getComputedStyle(cell).color : null
          };
        }""")
        check("가계부 「- 지출하기」 = 노트 포인트 색" + sfx,
              led["out"] and led["out"]["txt"] == "-지출하기" and led["out"]["bg"] == w["note"], led["out"])
        check("가계부 「- 지출하기」 글씨는 바탕 밝기에 따라 자동" + sfx,
              led["out"] and led["out"]["ink"] == w["note_ink"], led["out"])
        check("가계부 「+ 입금하기」는 서브 버튼 톤 (포인트 색 아님)" + sfx,
              led["in"] and led["in"]["bg"] != w["note"] and led["in"]["txt"] == "+입금하기", led["in"])
        check("가계부 진행률 바 채움 = 노트 포인트 색" + sfx,
              led["bar"] == w["note"], led["bar"])

        # 지출 시트의 추가하기
        pg.evaluate("() => document.querySelector('#s-diary .exp-act.out').click()")
        pg.wait_for_timeout(900)
        exp = pg.evaluate("""() => { const b = document.querySelector('#sheet .btn-primary');
          return b ? {bg: getComputedStyle(b).backgroundColor, ink: getComputedStyle(b).color,
                      txt: b.textContent.trim()} : null; }""")
        check("지출 시트 「추가하기」 = 노트 포인트 색" + sfx,
              exp and exp["bg"] == w["note"] and exp["ink"] == w["note_ink"], exp)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(450)

        # ---------- 리뷰 — Add ----------
        seg(pg, "list:lrev")
        rv = pg.evaluate("""() => { const b = document.querySelector('#s-diary .todo-add-btn');
          return b ? {bg: getComputedStyle(b).backgroundColor, ink: getComputedStyle(b).color,
                      txt: b.textContent.trim()} : null; }""")
        check("리뷰 「Add」 = 노트 포인트 색" + sfx,
              rv and rv["txt"] == "Add" and rv["bg"] == w["note"], rv)
        check("리뷰 「Add」 글씨 자동 대비" + sfx, rv and rv["ink"] == w["note_ink"], rv)

        # ---------- 노트 시트 — 저장하기 · 삭제 · 새 다이어리 ----------
        seg(pg, "todo")
        pg.evaluate("() => document.querySelector('#s-diary .ncard:not(.new)').click()")
        pg.wait_for_timeout(900)
        sh = pg.evaluate("""() => {
          const s = document.querySelector('#sheet .btn-primary');
          const d = document.querySelector('#sheet .btn-del');
          return {btn: s ? {bg: getComputedStyle(s).backgroundColor, ink: getComputedStyle(s).color,
                            txt: s.textContent.trim()} : null,
                  del: d ? getComputedStyle(d).color : null};
        }""")
        check("노트 카드 시트 「저장하기」 = 노트 포인트 색" + sfx,
              sh["btn"] and sh["btn"]["bg"] == w["note"] and sh["btn"]["ink"] == w["note_ink"], sh["btn"])
        check("노트 카드 시트 「카드 삭제」는 늘 빨강" + sfx,
              sh["del"] in ("rgb(217, 72, 59)", "rgb(255, 107, 94)"), sh["del"])
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(450)

        pg.evaluate("""() => { const l = window.__app.state.lists.find(x => x.kind === 'memo');
          window.__app.state.ui.seg = 'list:' + l.id; window.__app.rerender(); }""")
        pg.wait_for_timeout(750)
        d41 = pg.evaluate("""() => { const b = document.querySelector('#s-diary .d41-new');
          return b ? {bg: getComputedStyle(b).backgroundColor, ink: getComputedStyle(b).color} : null; }""")
        check("「새 다이어리」도 노트 포인트 색" + sfx,
              d41 and d41["bg"] == w["note"] and d41["ink"] == w["note_ink"], d41)

        # ---------- 탭 전체 — 각 탭에서 여는 시트의 주요 버튼 ----------
        # 오늘 — 프로필 시트 저장하기
        pg.evaluate("() => window.__app.go('home')")
        pg.wait_for_timeout(600)
        pg.evaluate("() => document.querySelector('#s-home [data-act=\"personSheet\"]').click()")
        pg.wait_for_timeout(900)
        hm = pg.evaluate("""() => { const b = document.querySelector('#sheet .prof-save');
          return b ? {bg: getComputedStyle(b).backgroundColor, ink: getComputedStyle(b).color} : null; }""")
        check("오늘 탭 시트(프로필) 「저장하기」 = 오늘 포인트 색" + sfx,
              hm and hm["bg"] == w["home"], hm)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(450)

        # 캘린더 — 일정 추가
        pg.evaluate("() => window.__app.go('cal')")
        pg.wait_for_timeout(650)
        pg.evaluate("() => document.querySelector('#s-cal [data-act=\"addEvent\"]').click()")
        pg.wait_for_timeout(800)
        cal = pg.evaluate("""() => { const b = document.querySelector('#sheet .btn-primary');
          const wc = document.querySelector('#sheet .wopt.active');
          return b ? {bg: getComputedStyle(b).backgroundColor, ink: getComputedStyle(b).color,
                      txt: b.textContent.trim(),
                      chip: wc ? getComputedStyle(wc).borderColor : ''} : null; }""")
        check("캘린더 「추가하기」 = 캘린더 포인트 색" + sfx,
              cal and cal["txt"] == "추가하기" and cal["bg"] == w["cal"], cal)
        check("캘린더 「추가하기」 글씨는 밝기에 따라 검정/흰색" + sfx,
              cal and cal["ink"] in ("rgb(17, 17, 17)", "rgb(255, 255, 255)"),
              cal and cal["ink"])
        check("캘린더 선택 칩(함께) 테두리 = 캘린더 포인트 색" + sfx,
              cal and cal["chip"] == w["cal"], cal and cal["chip"])
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(450)

        # 사진첩 — 사진 담기
        pg.evaluate("() => window.__app.go('photo')")
        pg.wait_for_timeout(800)
        pg.set_input_files("#photoInput", [PHOTO])
        pg.wait_for_timeout(900)
        ph = pg.evaluate("""() => { const b = document.querySelector('#sheet #upBtn');
          return b ? {bg: getComputedStyle(b).backgroundColor, ink: getComputedStyle(b).color,
                      txt: b.textContent.trim()} : null; }""")
        check("사진첩 「N장 담기」 = 사진첩 포인트 색" + sfx,
              ph and ph["bg"] == w["photo"], ph)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(450)

        # ---------- 탭 색을 바꾸면 그 화면 버튼에 «바로» ----------
        pg.evaluate("() => window.__app.go('diary')")
        pg.wait_for_timeout(600)
        seg(pg, "list:lexp")
        pg.evaluate("""() => { window.__app.state.theme.tabAccents.diary = '#5B7048';
          window.__app.rerender(); }""")
        pg.wait_for_timeout(500)
        now = pg.evaluate("""() => {
          const root = document.documentElement;
          return {point: getComputedStyle(root).getPropertyValue('--point').trim(),
                  out: getComputedStyle(document.querySelector('#s-diary .exp-act.out')).backgroundColor};
        }""")
        check("노트 색을 바꾸면 지출하기 버튼에 즉시 반영" + sfx,
              now["out"] == hex_rgb(now["point"]) and now["out"] != w["note"], now)
        pg.evaluate("(acc) => { window.__app.state.theme.tabAccents = acc; window.__app.rerender(); }", ACC)
        pg.wait_for_timeout(400)

        # ---------- 설정 — 기본 검정 유지 ----------
        pg.evaluate("() => window.__app.go('set')")
        pg.wait_for_timeout(650)
        pg.evaluate("() => { const b = document.querySelector('#s-set [data-act=\"openThemeManager\"]'); if (b) b.click(); }")
        pg.wait_for_timeout(900)
        st = pg.evaluate("""() => { const b = document.querySelector('#sheet .btn-primary');
          const root = document.documentElement;
          return {btn: b ? {bg: getComputedStyle(b).backgroundColor, ink: getComputedStyle(b).color,
                            txt: b.textContent.trim()} : null,
                  point: getComputedStyle(root).getPropertyValue('--point').trim()}; }""")
        check("설정 시트 「완료」는 기본 검정(다크는 흰색)" + sfx,
              st["btn"] and st["btn"]["bg"] == w["def"] and st["btn"]["txt"] == "완료", st["btn"])
        check("설정 화면에는 포인트 색 버튼 변수가 얹히지 않음" + sfx, st["point"] == "", st["point"])

        if mode == "light":
            # 테마 관리에서 노트 색을 직접 고르는 길 — 그 색이 노트 화면 버튼까지 이어지는지
            pg.evaluate("() => document.querySelector('#sheet [data-act=\"tmAccentTab\"][data-tab=\"diary\"]').click()")
            pg.wait_for_timeout(450)
            pg.evaluate("() => document.querySelector('#sheet .tm-acc-pal [data-color=\"#C4C66A\"]').click()")
            pg.wait_for_timeout(550)
            chosen = pg.evaluate("() => (window.__app.state.theme.tabAccents || {}).diary")
            check("테마 관리에서 고른 노트 색이 저장됨", chosen == "#C4C66A", chosen)
            pg.evaluate("() => document.querySelector('#sheet [data-close=\"1\"]').click()")
            pg.wait_for_timeout(450)
            pg.evaluate("() => window.__app.go('diary')")
            pg.wait_for_timeout(700)
            seg(pg, "list:lexp")
            got = pg.evaluate("""() => ({out: getComputedStyle(document.querySelector('#s-diary .exp-act.out')).backgroundColor,
                                        point: getComputedStyle(document.documentElement).getPropertyValue('--point').trim()})""")
            check("고른 색이 가계부 지출하기 버튼에 칠해짐", got["out"] == hex_rgb(got["point"]), got)
            pg.screenshot(path=os.path.join(SHOT, "v69-note-ledger.png"))
            seg(pg, "list:lrev")
            pg.screenshot(path=os.path.join(SHOT, "v69-note-review.png"))
            seg(pg, "todo")
            pg.evaluate("() => { document.getElementById('screens').scrollTop = 0; }")
            pg.wait_for_timeout(350)
            pg.screenshot(path=os.path.join(SHOT, "v69-note-cards.png"))
        else:
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(400)

        check("콘솔/페이지 오류 없음" + sfx, len(errs) == 0, errs[:4])
        ctx.close()

    browser.close()

print("")
if fails:
    print("실패 %d건:" % len(fails))
    for f in fails:
        print(" - " + f)
    sys.exit(1)
print("v69 전 항목 PASS")
