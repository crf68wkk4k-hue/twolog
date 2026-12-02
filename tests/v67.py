"""투로그 v67 확인 — 테마 관리 화면 색 설정 정밀 개편

    python3 tests/v67.py

1) 버전 — sw.js «twolog-v67» · app.js APP_VERSION "v67"
2) 이 폰에 테마가 없을 때만 폰 OS 설정을 따라 시작 (v66 동작 유지)
3) 테마 관리 시트 — 맨 위 미리 보기 → 화면 모드 → 일정 색 → 폰트 → 포인트 색(맨 아래)
   · 제목이 위에서 잘리지 않고, 시트 아래는 홈바 안전 영역만큼 띄움
   · 페이지 캡션 색 없음 · 컬러 버튼/동그라미/현재 색 네모/컬러·기본 버튼 없음
4) 일정 색 — 소영·준영·공동 칩 3개(각자 색 점) + 팔레트 10색 5×2줄 + 맨 끝 무지개
   · 칩을 고르면 그 사람 색만 바뀌고 시트는 닫히지 않음 · 점·미리 보기 일정 바가 바로 반영
5) 포인트 색 — 오늘·캘린더·노트·사진첩 칩 4개 + 팔레트 12색 6×2줄 + 맨 끝 무지개
   · 아주 연한 색에는 얇은(0.5px) 테두리 · 선택 칩은 그 색으로 채우고 글씨는 밝기에 따라 검정/흰색
   · 「탭 이름 · #HEX」(기본이면 「· 기본」) · 「전체 기본값으로」는 네 탭 모두 초기화
6) 미리 보기 — 고른 색이 일정 바 · 선택 칩 · 새 리스트 · 하단 탭에 바로 칠해짐
7) 라이트·다크 스크린샷 v67-theme-light.png · v67-theme-dark.png · v67-theme-accent.png
"""
import functools, http.server, json, os, re, socketserver, threading, time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOT = os.path.abspath(os.path.join(ROOT, "..", "downloads", "twolog-screens"))
os.makedirs(SHOT, exist_ok=True)

STUB = open(os.path.join(HERE, "stub-supabase.js"), encoding="utf-8").read()
ESM = re.compile(r"https://esm\.sh/.*")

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


URL = "http://127.0.0.1:%d/" % PORT

SHEET_JS = r"""() => {
  const sh = document.getElementById('sheet');
  const sr = sh.getBoundingClientRect();
  const h2 = sh.querySelector('.sheet-hd h2');
  const hr = h2 ? h2.getBoundingClientRect() : null;
  const pal = sel => {
    const items = [...sh.querySelectorAll(sel + ' .tm-sw')].map(e => {
      const r = e.getBoundingClientRect();
      return {x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height),
              c: e.getAttribute('data-color'), lt: e.classList.contains('tm-lt'),
              sh: getComputedStyle(e).boxShadow};
    });
    const rows = {};
    items.forEach(i => { rows[i.y] = (rows[i.y] || 0) + 1; });
    const first = Math.min(...items.map(i => i.y));
    return {n: items.length, rows: Object.values(rows), cols: new Set(items.filter(i => i.y === first).map(i => i.x)).size,
            w: items[0] ? items[0].w : 0, h: items[0] ? items[0].h : 0,
            lts: items.filter(i => i.lt).map(i => i.c), ltShadow: (items.find(i => i.lt) || {}).sh || '',
            maxBottom: Math.max(...items.map(i => i.y + i.h))};
  };
  const rainbow = sel => {
    const e = sh.querySelector(sel + ' .tm-rainbow');
    if (!e) return null;
    const r = e.getBoundingClientRect(), p = e.parentNode.getBoundingClientRect();
    return {w: Math.round(r.width), h: Math.round(r.height), y: Math.round(r.top),
            cx: Math.round(r.left + r.width / 2), pcx: Math.round(p.left + p.width / 2),
            grad: getComputedStyle(e).backgroundImage.slice(0, 40)};
  };
  const prev = sh.querySelector('.tm-prev');
  const pv = prev ? {
    top: Math.round(prev.getBoundingClientRect().top),
    tag: (sh.querySelector('.tm-prev-tag') || {}).textContent || '',
    evs: [...sh.querySelectorAll('.tp-ev')].map(e => ({who: e.getAttribute('data-who'),
      bg: getComputedStyle(e).backgroundColor, color: getComputedStyle(e).color})),
    chipOn: (() => { const c = sh.querySelector('.tp-chip.on'); return c ? {bg: getComputedStyle(c).backgroundColor, color: getComputedStyle(c).color} : null; })(),
    card: (() => { const c = sh.querySelector('.tp-card'); return c ? {bg: getComputedStyle(c).backgroundColor, color: getComputedStyle(c).color} : null; })(),
    tabs: [...sh.querySelectorAll('.tp-tab')].map(e => ({n: e.textContent.trim(), on: e.classList.contains('on'),
      color: getComputedStyle(e).color}))
  } : null;
  return {
    open: document.getElementById('sheetWrap').classList.contains('open'),
    cls: sh.className,
    padTop: getComputedStyle(sh).paddingTop, padBottom: getComputedStyle(sh).paddingBottom,
    title: h2 ? h2.textContent.trim() : '',
    titleGap: hr ? Math.round(hr.top - sr.top) : null, titleH: hr ? Math.round(hr.height) : null,
    secs: [...sh.querySelectorAll('.cp > .cp-hd > span:first-child')].map(s => s.textContent.trim()),
    modeBtns: [...sh.querySelectorAll('[data-group="mode"] .seg-btn')].map(b => b.textContent.trim()),
    schedChips: [...sh.querySelectorAll('[data-act="tmSchedWho"]')].map(b => ({
      who: b.getAttribute('data-who'), n: b.textContent.trim(), sel: b.classList.contains('sel'),
      dot: b.querySelector('.tm-dot') ? getComputedStyle(b.querySelector('.tm-dot')).backgroundColor : ''})),
    schedPal: pal('.tm-sched-pal'),
    schedRainbow: rainbow('.tm-sched-pal'),
    accChips: [...sh.querySelectorAll('[data-act="tmAccentTab"]')].map(b => ({
      tab: b.getAttribute('data-tab'), n: b.textContent.trim(), sel: b.classList.contains('sel'),
      fill: b.classList.contains('fill'), lt: b.classList.contains('lt'),
      bg: getComputedStyle(b).backgroundColor, color: getComputedStyle(b).color})),
    accPal: pal('.tm-acc-pal'),
    accRainbow: rainbow('.tm-acc-pal'),
    rainbowInp: sh.querySelectorAll('.tm-rainbow input[type=color]').length,
    legend: (sh.querySelector('.tm-cur') || {}).textContent || '',
    reset: (sh.querySelector('.tm-reset') || {}).textContent || '',
    lastSec: (() => { const s = [...sh.querySelectorAll('.cp > .cp-hd > span:first-child')]; return s.length ? s[s.length - 1].textContent.trim() : ''; })(),
    fonts: sh.querySelectorAll('.font-list .font-row').length,
    hasCap: !!sh.querySelector('[data-act="pickCapAll"]') || !!sh.querySelector('.cap-all'),
    leftover: sh.querySelectorAll('.cp-foot, .cp-pick, .cp-reset, .own-pick, .own-chip, .own-block').length,
    prev: pv,
    bodyText: sh.innerText.replace(/\s+/g, ' ').slice(0, 500)
  };
}"""


def open_theme(page):
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(300)
    page.click('#s-set [data-act="openThemeManager"]')
    page.wait_for_timeout(450)


def shot(page, path, where="top"):
    if where == "top":
        page.evaluate("() => { const s = document.getElementById('sheet'); s.scrollTop = 0; }")
    elif where == "accent":
        page.evaluate("""() => { const s = document.getElementById('sheet');
          const el = [...s.querySelectorAll('.cp-hd > span:first-child')].find(e => e.textContent.trim() === '포인트 색');
          s.scrollTop = el.closest('.cp').offsetTop - 18; }""")
    elif where == "bottom":
        page.evaluate("() => { const s = document.getElementById('sheet'); s.scrollTop = s.scrollHeight; }")
    page.wait_for_timeout(300)
    page.screenshot(path=path)


with sync_playwright() as p:
    browser = launch(p)

    # ------------------------------------------------------------------
    # 0. 버전
    # ------------------------------------------------------------------
    ctx0 = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                               has_touch=True, device_scale_factor=2)
    page0 = ctx0.new_page()
    sw = page0.request.get(URL + "sw.js").text()
    app_js = page0.request.get(URL + "app.js").text()
    check("sw.js 캐시 twolog-v67", 'const VERSION = "twolog-v67"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v67", 'var APP_VERSION = "v67"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    page0.close()
    ctx0.close()

    # ------------------------------------------------------------------
    # 1. 이 폰에 테마가 없을 때만 폰 OS 설정을 따라 시작 (v66 동작 유지)
    # ------------------------------------------------------------------
    for os_mode, want in [("dark", "dark"), ("light", "light")]:
        c = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                has_touch=True, device_scale_factor=2, color_scheme=os_mode)
        c.add_init_script("window.__TWOLOG_MODE = 'local';")
        pg = c.new_page()
        pg.route(ESM, lambda r: r.fulfill(status=200, content_type="application/javascript", body=STUB))
        pg.goto(URL + "?demo=1", wait_until="networkidle")
        pg.wait_for_timeout(900)
        got = pg.evaluate(
            "() => [window.__app.mode, document.documentElement.getAttribute('data-theme'),"
            " JSON.parse(localStorage.getItem('twolog:v1:localTheme') || '{}').mode]")
        check("처음 켠 기기 — 폰이 %s면 %s로 시작" % (os_mode, want), got == [want, want, want], got)
        c.close()

    # ------------------------------------------------------------------
    # 2. 테마 관리 시트 — 라이트
    # ------------------------------------------------------------------
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                              has_touch=True, device_scale_factor=2, color_scheme="light")
    ctx.add_init_script("window.__TWOLOG_MODE = 'local';")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    page.route(ESM, lambda r: r.fulfill(status=200, content_type="application/javascript", body=STUB))
    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(1100)

    open_theme(page)
    s = page.evaluate(SHEET_JS)
    check("테마 관리 시트 열림", s["open"] and s["cls"] == "sheet sheet-theme", s["cls"])
    check("섹션 순서 — 화면 모드 → 일정 색 → 폰트 → 포인트 색",
          s["secs"] == ["화면 모드", "일정 색", "폰트", "포인트 색"], s["secs"])
    check("포인트 색이 맨 아래 섹션", s["lastSec"] == "포인트 색", s["lastSec"])
    check("시트 화면 모드 — 라이트 · 다크 2칸", s["modeBtns"] == ["라이트", "다크"], s["modeBtns"])
    check("페이지 캡션 색 없음", not s["hasCap"] and "페이지 캡션" not in s["bodyText"])
    check("컬러 버튼·동그라미·현재 색 네모·컬러/기본 버튼 없음", s["leftover"] == 0, s["leftover"])
    check("제목 「테마 관리」가 위에서 잘리지 않음 (시트 위에서 16px 이상)",
          s["title"] == "테마 관리" and s["titleGap"] is not None and s["titleGap"] >= 16 and s["titleH"] >= 20,
          (s["title"], s["titleGap"], s["titleH"]))
    check("시트 아래 — 홈바 안전 영역만큼 띄움 (>= 30px)",
          float(s["padBottom"].replace("px", "")) >= 30, s["padBottom"])

    # 미리 보기 — 맨 위에 있고, 지금 색 그대로
    check("미리 보기 상자가 시트 맨 위(화면 모드 위)에 있음",
          s["prev"] is not None and s["prev"]["top"] < s["prev"]["top"] + 1 and "미리 보기" in s["bodyText"], s["prev"])
    pv = s["prev"]
    check("미리 보기 — 일정 바 3개(소영·준영·공동 색)",
          [e["who"] for e in pv["evs"]] == ["me", "you", "both"]
          and [e["bg"] for e in pv["evs"]] == ["rgb(158, 99, 107)", "rgb(61, 92, 130)", "rgb(98, 90, 127)"],
          pv["evs"])
    check("미리 보기 — 포인트 색 없으면 기본(검정) 선택 칩 · 하단 탭",
          pv["chipOn"]["bg"] == "rgb(17, 17, 17)" and
          [t["on"] for t in pv["tabs"]] == [True, False, False, False] and
          pv["tabs"][0]["color"] == "rgb(17, 17, 17)", (pv["chipOn"], pv["tabs"]))
    check("미리 보기 — 하단 탭 이름 4개", [t["n"] for t in pv["tabs"]] == ["오늘", "캘린더", "노트", "사진첩"],
          [t["n"] for t in pv["tabs"]])

    # 일정 색
    check("일정 색 — 소영 · 준영 · 공동 칩 3개",
          [c["n"] for c in s["schedChips"]] == ["소영", "준영", "공동"] and s["schedChips"][0]["sel"], s["schedChips"])
    check("일정 색 — 칩마다 그 사람 색 점", all(c["dot"] for c in s["schedChips"]),
          [c["dot"] for c in s["schedChips"]])
    check("일정 색 — 팔레트 10색", s["schedPal"]["n"] == 10, s["schedPal"]["n"])
    check("일정 색 — 5개씩 2줄 (5×2)", s["schedPal"]["rows"] == [5, 5] and s["schedPal"]["cols"] == 5,
          (s["schedPal"]["rows"], s["schedPal"]["cols"]))
    check("일정 색 — 동그라미 크기 고르게 (38~42px)",
          38 <= s["schedPal"]["w"] <= 42 and abs(s["schedPal"]["w"] - s["schedPal"]["h"]) <= 1,
          (s["schedPal"]["w"], s["schedPal"]["h"]))
    check("일정 색 — 팔레트 맨 끝 무지개 동그라미(가운데 · 마지막 줄)",
          s["schedRainbow"] is not None and "conic-gradient" in s["schedRainbow"]["grad"]
          and s["schedRainbow"]["y"] >= s["schedPal"]["maxBottom"]
          and abs(s["schedRainbow"]["cx"] - s["schedRainbow"]["pcx"]) <= 2, s["schedRainbow"])
    check("숨은 컬러 input 2개(두 팔레트 무지개)", s["rainbowInp"] == 2, s["rainbowInp"])

    # 포인트 색
    check("포인트 색 — 오늘 · 캘린더 · 노트 · 사진첩 칩 4개",
          [c["n"] for c in s["accChips"]] == ["오늘", "캘린더", "노트", "사진첩"] and s["accChips"][0]["sel"],
          s["accChips"])
    check("포인트 색 — 팔레트 12색", s["accPal"]["n"] == 12, s["accPal"]["n"])
    check("포인트 색 — 6개씩 2줄 (6×2)", s["accPal"]["rows"] == [6, 6] and s["accPal"]["cols"] == 6,
          (s["accPal"]["rows"], s["accPal"]["cols"]))
    check("포인트 색 — 맨 끝 무지개 동그라미(가운데 · 마지막 줄)",
          s["accRainbow"] is not None and s["accRainbow"]["y"] >= s["accPal"]["maxBottom"]
          and abs(s["accRainbow"]["cx"] - s["accRainbow"]["pcx"]) <= 2, s["accRainbow"])
    check("아주 연한 포인트 색 5개에 얇은 테두리",
          sorted(s["accPal"]["lts"]) == sorted(["#F2CFC9", "#EFD353", "#B8CAA5", "#B4D8D4", "#D2CBE3"]),
          s["accPal"]["lts"])
    check("얇은 테두리가 0.5px rgba(0,0,0,.15)",
          "0.5px" in s["accPal"]["ltShadow"] and "0, 0, 0" in s["accPal"]["ltShadow"], s["accPal"]["ltShadow"])
    check("포인트 색 — 「오늘 · 기본」 한 줄", s["legend"].strip() == "오늘 · 기본", s["legend"])
    check("포인트 색 — 「전체 기본값으로」 버튼", s["reset"].strip() == "전체 기본값으로", s["reset"])
    check("폰트 목록 그대로", s["fonts"] >= 13, s["fonts"])

    shot(page, os.path.join(SHOT, "v67-theme-light.png"), "top")

    # ------------------------------------------------------------------
    # 3. 일정 색 — 칩을 골라 그 사람 색만 바꾸기 (시트는 닫히지 않음)
    # ------------------------------------------------------------------
    page.click('#sheet [data-act="tmSchedWho"][data-who="you"]')
    page.wait_for_timeout(250)
    s = page.evaluate(SHEET_JS)
    check("준영 칩을 고르면 그 칩만 선택 표시",
          [c["sel"] for c in s["schedChips"]] == [False, True, False], [c["sel"] for c in s["schedChips"]])
    page.click('#sheet .tm-sched-pal .tm-sw[data-color="#A68C53"]')
    page.wait_for_timeout(350)
    st = page.evaluate("""() => ({sched: window.__app.state.couple.sched, colors: window.__app.state.couple.colors,
        open: document.getElementById('sheetWrap').classList.contains('open')})""")
    check("색을 고르면 준영 일정 색만 바뀜 (다른 사람 그대로)",
          st["sched"]["you"] == "#A68C53" and st["sched"]["me"] == "#9E636B" and st["sched"]["both"] == "#625A7F",
          st["sched"])
    check("프로필 색(colors.you)도 함께", st["colors"]["you"] == "#A68C53", st["colors"])
    check("색을 골라도 시트가 닫히지 않음", st["open"])
    s = page.evaluate(SHEET_JS)
    check("칩의 색 점·팔레트 표시가 바로 바뀜",
          s["schedChips"][1]["dot"] == "rgb(166, 140, 83)", s["schedChips"][1]["dot"])
    check("미리 보기 일정 바도 준영 색으로 바로 바뀜",
          s["prev"]["evs"][1]["bg"] == "rgb(166, 140, 83)", s["prev"]["evs"][1]["bg"])
    # 팔레트 끝 무지개 동그라미(직접 고르기 컬러 피커)도 그 사람 색
    page.evaluate("""() => { const i = document.querySelector('#sheet .tm-sched-pal input.js-tm-sched');
      i.value = '#123456'; i.dispatchEvent(new Event('input', {bubbles: true})); }""")
    page.wait_for_timeout(300)
    rw = page.evaluate("""() => ({you: window.__app.state.couple.sched.you,
      colors: window.__app.state.couple.colors.you,
      dot: getComputedStyle(document.querySelector('#sheet [data-act=\\"tmSchedWho\\"][data-who=\\"you\\"] .tm-dot')).backgroundColor,
      ev: getComputedStyle(document.querySelector('#sheet .tp-ev[data-who=\\"you\\"]')).backgroundColor})""")
    check("무지개 동그라미(직접 고르기)로도 그 사람 색이 바뀜",
          rw["you"] == "#123456" and rw["colors"] == "#123456" and rw["dot"] == "rgb(18, 52, 86)", rw)
    check("미리 보기 일정 바도 어두운 색으로 바로 바뀜 (글씨는 흰색)",
          rw["ev"] == "rgb(18, 52, 86)"
          and page.evaluate("""() => getComputedStyle(document.querySelector('#sheet .tp-ev[data-who="you"]')).color""")
          == "rgb(255, 255, 255)", rw["ev"])
    page.click('#sheet .tm-sched-pal .tm-sw[data-color="#A68C53"]')
    page.wait_for_timeout(250)
    page.evaluate("() => window.__app.go('cal')")
    page.wait_for_timeout(400)
    cal = page.evaluate("""() => [...document.querySelectorAll('#s-cal [style*="background"]')]
      .map(e => getComputedStyle(e).backgroundColor).filter(c => c === 'rgb(166, 140, 83)')""")
    check("캘린더에도 준영 일정 색이 바로 반영", len(cal) >= 1, cal)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    open_theme(page)

    # ------------------------------------------------------------------
    # 4. 포인트 색 — 탭마다 고르고 그 화면·미리 보기에 적용
    # ------------------------------------------------------------------
    page.click('#sheet [data-act="tmAccentTab"][data-tab="photo"]')
    page.wait_for_timeout(250)
    s = page.evaluate(SHEET_JS)
    check("포인트 색 탭을 고르면 미리 보기 이름표도 그 탭", s["prev"]["tag"] == "사진첩", s["prev"]["tag"])
    check("미리 보기 하단 탭 — 고른 탭만 활성", [t["on"] for t in s["prev"]["tabs"]] == [False, False, False, True],
          [t["on"] for t in s["prev"]["tabs"]])

    page.click('#sheet .tm-acc-pal .tm-sw[data-color="#B4D8D4"]')
    page.wait_for_timeout(350)
    st = page.evaluate("""() => ({ta: window.__app.state.theme.tabAccents,
      lt: JSON.parse(localStorage.getItem('twolog:v1:localTheme') || '{}').tabAccents,
      legend: (document.querySelector('#sheet .tm-cur') || {}).textContent,
      chip: document.querySelector('#sheet [data-act="tmAccentTab"][data-tab="photo"]').getAttribute('style'),
      chipBg: getComputedStyle(document.querySelector('#sheet [data-act="tmAccentTab"][data-tab="photo"]')).backgroundColor,
      chipColor: getComputedStyle(document.querySelector('#sheet [data-act="tmAccentTab"][data-tab="photo"]')).color,
      open: document.getElementById('sheetWrap').classList.contains('open')})""")
    check("사진첩 포인트 색이 tabAccents.photo 에 저장", st["ta"].get("photo") == "#B4D8D4", st["ta"])
    check("이 폰(localTheme)에도 저장", (st["lt"] or {}).get("photo") == "#B4D8D4", st["lt"])
    check("아래 한 줄 — 「사진첩 · #B4D8D4」", st["legend"].strip() == "사진첩 · #B4D8D4", st["legend"])
    check("선택된 칩이 그 색으로 채워지고 글씨는 검정 (밝은 색)",
          st["chipBg"] == "rgb(180, 216, 212)" and st["chipColor"] == "rgb(17, 17, 17)", (st["chipBg"], st["chipColor"]))
    check("색을 골라도 시트가 닫히지 않음", st["open"])
    s = page.evaluate(SHEET_JS)
    check("미리 보기 선택 칩·새 리스트·하단 탭이 그 탭 색으로",
          s["prev"]["chipOn"]["bg"] == "rgb(98, 119, 116)" and s["prev"]["card"]["color"] == "rgb(98, 119, 116)"
          and s["prev"]["tabs"][3]["color"] == "rgb(98, 119, 116)", (s["prev"]["chipOn"], s["prev"]["card"], s["prev"]["tabs"][3]))

    # 무지개 동그라미(직접 고르기)도 그 탭 색 — 어두운 색이면 칩 글씨가 흰색으로
    page.evaluate("""() => { const i = document.querySelector('#sheet .tm-acc-pal input.js-tm-acc');
      i.value = '#123456'; i.dispatchEvent(new Event('input', {bubbles: true})); }""")
    page.wait_for_timeout(300)
    rw = page.evaluate("""() => ({ta: window.__app.state.theme.tabAccents.photo,
      legend: (document.querySelector('#sheet .tm-cur') || {}).textContent,
      chipColor: getComputedStyle(document.querySelector('#sheet [data-act="tmAccentTab"][data-tab="photo"]')).color,
      chipBg: getComputedStyle(document.querySelector('#sheet [data-act="tmAccentTab"][data-tab="photo"]')).backgroundColor})""")
    check("무지개 동그라미(직접 고르기)로도 포인트 색이 바뀜",
          rw["ta"] == "#123456" and rw["legend"].strip() == "사진첩 · #123456", rw)
    check("어두운 색으로 채운 칩은 글씨가 흰색",
          rw["chipBg"] == "rgb(18, 52, 86)" and rw["chipColor"] == "rgb(255, 255, 255)", (rw["chipBg"], rw["chipColor"]))
    page.click('#sheet .tm-acc-pal .tm-sw[data-color="#B4D8D4"]')
    page.wait_for_timeout(250)

    page.keyboard.press("Escape")          # 시트를 닫고 탭으로 나가 봅니다
    page.wait_for_timeout(300)
    page.evaluate("() => window.__app.go('photo')")
    page.wait_for_timeout(500)
    v = page.evaluate("""() => ({accent: getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(),
      icon: getComputedStyle(document.querySelector('#tabbar .tab.active .ic')).color,
      tab: document.querySelector('#tabbar .tab.active').getAttribute('data-screen')})""")
    check("사진첩 화면 — 하단 탭 아이콘이 그 포인트 색", v["tab"] == "photo" and v["accent"] != "#111111"
          and v["icon"] == "rgb(98, 119, 116)", v)
    page.evaluate("() => window.__app.go('home')")
    page.wait_for_timeout(400)
    v2 = page.evaluate("""() => ({accent: getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(),
      icon: getComputedStyle(document.querySelector('#tabbar .tab.active .ic')).color})""")
    check("오늘 화면은 기본 색 그대로 (탭마다 따로)", v2["accent"] == "#111111" and v2["icon"] == "rgb(17, 17, 17)", v2)

    # 노트 탭에 색을 주면 그 화면의 선택 칩도 그 색
    open_theme(page)
    page.click('#sheet [data-act="tmAccentTab"][data-tab="diary"]')
    page.wait_for_timeout(200)
    page.click('#sheet .tm-acc-pal .tm-sw[data-color="#DEA2A6"]')
    page.wait_for_timeout(300)
    shot(page, os.path.join(SHOT, "v67-theme-accent.png"), "accent")
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    page.evaluate("() => window.__app.go('diary')")
    page.wait_for_timeout(600)
    nd = page.evaluate("""() => { const b = document.querySelector('#s-diary .segs .seg-btn.active');
      const ic = document.querySelector('#tabbar .tab.active .ic');
      return {bg: getComputedStyle(b).backgroundColor, color: getComputedStyle(b).color, icon: getComputedStyle(ic).color}; }""")
    check("노트 화면 — 선택 칩·탭 아이콘이 노트 포인트 색",
          nd["bg"] == "rgb(141, 103, 106)" and nd["icon"] == "rgb(141, 103, 106)", nd)

    # ------------------------------------------------------------------
    # 5. 전체 기본값으로
    # ------------------------------------------------------------------
    open_theme(page)
    page.click('#sheet [data-act="tmAccentReset"]')
    page.wait_for_timeout(350)
    st = page.evaluate("""() => ({ta: window.__app.state.theme.tabAccents,
      legend: (document.querySelector('#sheet .tm-cur') || {}).textContent,
      chipBg: getComputedStyle(document.querySelector('#sheet [data-act="tmAccentTab"][data-tab="diary"]')).backgroundColor,
      open: document.getElementById('sheetWrap').classList.contains('open')})""")
    check("「전체 기본값으로」 — 네 탭 포인트 색 모두 초기화",
          st["ta"] == {} and st["legend"].strip().endswith("· 기본"), st)
    check("초기화하면 선택 칩도 기본(검정 바탕)", st["chipBg"] == "rgb(17, 17, 17)", st["chipBg"])
    check("초기화 뒤에도 시트는 열려 있음", st["open"])
    s = page.evaluate(SHEET_JS)
    onTab = [t for t in s["prev"]["tabs"] if t["on"]]
    check("초기화하면 미리 보기도 기본색으로",
          len(onTab) == 1 and onTab[0]["color"] == "rgb(17, 17, 17)"
          and s["prev"]["chipOn"]["bg"] == "rgb(17, 17, 17)", (onTab, s["prev"]["chipOn"]))

    # ------------------------------------------------------------------
    # 6. 다크 — 시트 모양·스크린샷
    # ------------------------------------------------------------------
    page.click('#sheet [data-act="mode"][data-mode="dark"]')
    page.wait_for_timeout(450)
    dm = page.evaluate("""() => ({theme: document.documentElement.getAttribute('data-theme'),
      active: (document.querySelector('#sheet [data-group="mode"] .seg-btn.active') || {}).textContent,
      lt: JSON.parse(localStorage.getItem('twolog:v1:localTheme') || '{}').mode})""")
    check("테마 시트에서 다크를 고르면 바로 다크", dm["theme"] == "dark" and dm["active"] == "다크", dm)
    check("고른 다크가 이 폰에 저장", dm["lt"] == "dark", dm["lt"])
    page.evaluate("() => { document.getElementById('sheet').scrollTop = 0; }")
    page.wait_for_timeout(200)
    s = page.evaluate(SHEET_JS)
    check("다크에서도 제목·섹션 그대로, 캡션 색 없음",
          s["title"] == "테마 관리" and s["secs"] == ["화면 모드", "일정 색", "폰트", "포인트 색"] and not s["hasCap"],
          s["secs"])
    check("다크에서도 제목이 잘리지 않음", s["titleGap"] >= 16, s["titleGap"])
    check("다크에서도 팔레트 5×2 · 6×2 그대로",
          s["schedPal"]["rows"] == [5, 5] and s["accPal"]["rows"] == [6, 6],
          (s["schedPal"]["rows"], s["accPal"]["rows"]))
    page.wait_for_timeout(2600)      # 초기화 안내 토스트가 사라진 뒤
    shot(page, os.path.join(SHOT, "v67-theme-dark.png"), "top")

    # 다크에서 노트 색을 고르면 미리 보기도 다크 톤으로 칠해짐
    page.click('#sheet [data-act="tmAccentTab"][data-tab="diary"]')
    page.wait_for_timeout(200)
    page.click('#sheet .tm-acc-pal .tm-sw[data-color="#DEA2A6"]')
    page.wait_for_timeout(350)
    dark_tone = page.evaluate("""() => ({card: getComputedStyle(document.querySelector('#sheet .tp-card')).color,
      tab: [...document.querySelectorAll('#sheet .tp-tab')].filter(e => e.classList.contains('on'))[0].style.color,
      accent: getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()})""")
    check("다크 미리 보기 — 노트 색이 다크 톤으로", dark_tone["card"] != "rgb(141, 103, 106)", dark_tone)

    page.click('#sheet [data-act="mode"][data-mode="light"]')
    page.wait_for_timeout(400)
    light = page.evaluate("""() => ({theme: document.documentElement.getAttribute('data-theme'),
      lt: JSON.parse(localStorage.getItem('twolog:v1:localTheme') || '{}').mode,
      card: getComputedStyle(document.querySelector('#sheet .tp-card')).color})""")
    check("라이트로 되돌리면 바로 라이트", light["theme"] == "light" and light["lt"] == "light", light)
    check("화면 모드를 바꾸면 미리 보기도 그 톤으로 바로 (라이트는 진한 톤)",
          light["card"] == "rgb(141, 103, 106)", light["card"])

    check("콘솔·페이지 오류 없음", len(errs) == 0, errs[:3])

    browser.close()

print()
print("실패:", fails if fails else "없음")
print("스크린샷:", SHOT)
import sys
sys.exit(1 if fails else 0)
