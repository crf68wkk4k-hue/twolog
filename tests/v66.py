"""투로그 v66 확인 — 테마 관리 화면 개편

    python3 tests/v66.py

1) 버전 — sw.js «twolog-v66» · app.js APP_VERSION "v66"
2) 화면 모드 — 설정 카드·테마 시트 모두 라이트/다크 2칸 (시스템 없음)
   · 이 폰에 저장된 테마가 없을 때만 폰 OS 설정을 따라 초기값 (다크 OS → 다크)
   · 한 번 고른 값은 폰 설정이 바뀌어도 그대로
3) 테마 관리 시트 — 섹션 순서 화면 모드 → 일정 색 → 폰트 → 포인트 색
   · 페이지 캡션 색 없음 · 컬러 버튼/동그라미/현재 색 네모/하단 컬러·기본 버튼 없음
   · 제목이 위에서 잘리지 않고, 시트 아래는 홈바 안전 영역만큼 띄움
4) 일정 색 — 소영·준영·공동 칩 3개(각자 색 점) + 팔레트 10색 2줄 + 무지개(직접 고르기)
   · 칩을 고르면 그 사람 색만 바뀌고 시트는 닫히지 않음
5) 포인트 색 — 오늘·캘린더·노트·사진첩 칩 4개 + 팔레트 12색 2줄 + 무지개
   · 「탭 이름 · #HEX」(기본이면 「· 기본」) · 「전체 기본값으로」
   · 고른 탭 색이 그 화면의 --accent · 선택 칩 · 하단 탭 아이콘에 반영, localTheme 에 저장
6) 라이트·다크 스크린샷 v66-theme-light.png · v66-theme-dark.png (+ 포인트 색 부분)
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
  const rows = sel => {
    const ys = [...sh.querySelectorAll(sel)].map(e => Math.round(e.getBoundingClientRect().top));
    return [...new Set(ys)].length;
  };
  return {
    open: document.getElementById('sheetWrap').classList.contains('open'),
    cls: sh.className,
    sheetTop: Math.round(sr.top), sheetH: Math.round(sr.height),
    padTop: getComputedStyle(sh).paddingTop, padBottom: getComputedStyle(sh).paddingBottom,
    title: h2 ? h2.textContent.trim() : '',
    titleTop: hr ? Math.round(hr.top) : null, titleH: hr ? Math.round(hr.height) : null,
    titleGap: hr ? Math.round(hr.top - sr.top) : null,
    secs: [...sh.querySelectorAll('.cp > .cp-hd > span:first-child')].map(s => s.textContent.trim()),
    modeBtns: [...sh.querySelectorAll('[data-group="mode"] .seg-btn')].map(b => b.textContent.trim()),
    schedChips: [...sh.querySelectorAll('[data-act="tmSchedWho"]')].map(b => ({
      who: b.getAttribute('data-who'), n: b.textContent.trim(), sel: b.classList.contains('sel'),
      dot: b.querySelector('.tm-dot') ? getComputedStyle(b.querySelector('.tm-dot')).backgroundColor : ''})),
    schedRows: rows('.tm-sched-pal > *'),
    schedSw: sh.querySelectorAll('.tm-sched-pal .tm-sw').length,
    schedRainbow: sh.querySelectorAll('.tm-sched-pal .tm-rainbow').length,
    accChips: [...sh.querySelectorAll('[data-act="tmAccentTab"]')].map(b => ({
      tab: b.getAttribute('data-tab'), n: b.textContent.trim(), sel: b.classList.contains('sel'),
      bg: getComputedStyle(b).backgroundColor, color: getComputedStyle(b).color})),
    accRows: rows('.tm-acc-pal > *'),
    accSw: sh.querySelectorAll('.tm-acc-pal .tm-sw').length,
    accRainbow: sh.querySelectorAll('.tm-acc-pal .tm-rainbow').length,
    rainbowGrad: (() => { const r = sh.querySelector('.tm-rainbow'); return r ? getComputedStyle(r).backgroundImage.slice(0, 40) : ''; })(),
    rainbowInp: sh.querySelectorAll('.tm-rainbow input[type=color]').length,
    rainbowInpOpacity: (() => { const i = sh.querySelector('.tm-rainbow input'); return i ? getComputedStyle(i).opacity : ''; })(),
    legend: (sh.querySelector('.tm-cur') || {}).textContent || '',
    reset: (sh.querySelector('.tm-reset') || {}).textContent || '',
    lastSec: (() => { const s = [...sh.querySelectorAll('.cp > .cp-hd > span:first-child')]; return s.length ? s[s.length - 1].textContent.trim() : ''; })(),
    fonts: sh.querySelectorAll('.font-list .font-row').length,
    hasCap: !!sh.querySelector('[data-act="pickCapAll"]') || !!sh.querySelector('.cap-all'),
    leftover: sh.querySelectorAll('.cp-foot, .cp-pick, .cp-reset, .own-pick, .own-chip, .own-block').length,
    bodyText: sh.innerText.replace(/\s+/g, ' ').slice(0, 400)
  };
}"""


def open_theme(page):
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(300)
    page.click('#s-set [data-act="openThemeManager"]')
    page.wait_for_timeout(450)


def shot_top(page, path):
    page.evaluate("() => { const s = document.getElementById('sheet'); s.scrollTop = 0; }")
    page.wait_for_timeout(250)
    page.screenshot(path=path)


def shot_accent(page, path):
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
    check("sw.js 캐시 twolog-v66", 'const VERSION = "twolog-v66"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v66", 'var APP_VERSION = "v66"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    page0.close()
    ctx0.close()

    # ------------------------------------------------------------------
    # 1. 이 폰에 테마가 없을 때만 폰 OS 설정을 따라 시작
    # ------------------------------------------------------------------
    for os_mode, want in [("dark", "dark"), ("light", "light")]:
        c = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                has_touch=True, device_scale_factor=2, color_scheme=os_mode)
        c.add_init_script("window.__TWOLOG_MODE = 'local';")
        pg = c.new_page()
        pg.route(ESM, lambda r: r.fulfill(status=200, content_type="application/javascript", body=STUB))
        pg.goto(URL + "?demo=1", wait_until="networkidle")
        pg.wait_for_timeout(900)
        got = pg.evaluate("() => [window.__app.mode, document.documentElement.getAttribute('data-theme'),"
                          " JSON.parse(localStorage.getItem('twolog:v1:localTheme') || '{}').mode]")
        check("처음 켠 기기 — 폰이 %s면 %s로 시작" % (os_mode, want), got == [want, want, want], got)
        c.close()

    # 예전 «시스템» 저장값 → 지금 폰 설정으로 한 번 정하고, 고른 값은 폰 설정이 바뀌어도 유지
    c = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                            has_touch=True, device_scale_factor=2, color_scheme="dark")
    c.add_init_script("window.__TWOLOG_MODE = 'local';"
                      "try{localStorage.setItem('twolog:v1:localTheme','{\"v\":1,\"mode\":\"system\",\"font\":\"base\"}');}catch(e){}")
    pg = c.new_page()
    pg.route(ESM, lambda r: r.fulfill(status=200, content_type="application/javascript", body=STUB))
    pg.goto(URL + "?demo=1", wait_until="networkidle")
    pg.wait_for_timeout(900)
    got = pg.evaluate("() => [window.__app.mode, JSON.parse(localStorage.getItem('twolog:v1:localTheme')).mode]")
    check("예전 「시스템」 저장값 — 폰 설정(다크)으로 한 번 정함", got == ["dark", "dark"], got)
    pg.evaluate("() => window.__app.setMode('light')")
    pg.wait_for_timeout(350)
    got = pg.evaluate("() => [window.__app.mode, JSON.parse(localStorage.getItem('twolog:v1:localTheme')).mode]")
    check("고른 라이트가 그 폰에 저장 (폰이 다크여도 유지)", got == ["light", "light"], got)
    c.close()

    # ------------------------------------------------------------------
    # 2. 테마 관리 시트 — 라이트
    # ------------------------------------------------------------------
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                              has_touch=True, device_scale_factor=2)
    ctx.add_init_script("window.__TWOLOG_MODE = 'local';")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    page.route(ESM, lambda r: r.fulfill(status=200, content_type="application/javascript", body=STUB))
    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(1100)

    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(350)
    segs = page.evaluate("""() => [...document.querySelectorAll('#s-set .mode-card .seg-btn')]
      .map(b => [b.textContent.trim(), b.getAttribute('data-mode')])""")
    check("설정 화면 모드 카드 — 라이트 · 다크 2칸", segs == [["라이트", "light"], ["다크", "dark"]], segs)
    summ = page.evaluate("""() => (document.querySelector('#s-set [data-act="openThemeManager"] .ms') || {}).textContent || ''""")
    check("설정 테마 관리 줄 — 「캡션 색」 표기 없음", "캡션 색" not in summ and "라이트" in summ, summ)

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
    check("시트 아래 — 홈바 안전 영역만큼 띄움 (>= 30px)", float(s["padBottom"].replace("px", "")) >= 30, s["padBottom"])

    # 일정 색
    check("일정 색 — 소영 · 준영 · 공동 칩 3개",
          [c["n"] for c in s["schedChips"]] == ["소영", "준영", "공동"] and s["schedChips"][0]["sel"], s["schedChips"])
    check("일정 색 — 칩마다 그 사람 색 점", all(c["dot"] for c in s["schedChips"]),
          [c["dot"] for c in s["schedChips"]])
    check("일정 색 — 팔레트 10색 · 2줄", s["schedSw"] == 10 and s["schedRows"] == 2,
          (s["schedSw"], s["schedRows"]))
    check("일정 색 — 팔레트 맨 끝 무지개 동그라미 + 숨은 컬러 input",
          s["schedRainbow"] == 1 and s["rainbowInp"] == 2 and "conic-gradient" in s["rainbowGrad"],
          (s["schedRainbow"], s["rainbowGrad"]))

    # 포인트 색
    check("포인트 색 — 오늘 · 캘린더 · 노트 · 사진첩 칩 4개",
          [c["n"] for c in s["accChips"]] == ["오늘", "캘린더", "노트", "사진첩"] and s["accChips"][0]["sel"], s["accChips"])
    check("포인트 색 — 팔레트 12색 · 2줄", s["accSw"] == 12 and s["accRows"] == 2, (s["accSw"], s["accRows"]))
    check("포인트 색 — 맨 끝 무지개 동그라미", s["accRainbow"] == 1, s["accRainbow"])
    check("포인트 색 — 「오늘 · 기본」 한 줄", s["legend"].strip() == "오늘 · 기본", s["legend"])
    check("포인트 색 — 「전체 기본값으로」 버튼", s["reset"].strip() == "전체 기본값으로", s["reset"])
    check("폰트 목록 그대로", s["fonts"] >= 13, s["fonts"])

    shot_top(page, os.path.join(SHOT, "v66-theme-light.png"))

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
          st["sched"]["you"] == "#A68C53" and st["sched"]["me"] == "#9E636B" and st["sched"]["both"] == "#625A7F", st["sched"])
    check("프로필 색(colors.you)도 함께", st["colors"]["you"] == "#A68C53", st["colors"])
    check("색을 골라도 시트가 닫히지 않음", st["open"])
    s = page.evaluate(SHEET_JS)
    check("칩의 색 점·팔레트 표시가 바로 바뀜",
          s["schedChips"][1]["dot"] == "rgb(166, 140, 83)", s["schedChips"][1]["dot"])
    # 팔레트 끝 무지개 동그라미(직접 고르기 컬러 피커)도 같은 자리에 칠해집니다
    page.evaluate("""() => { const i = document.querySelector('#sheet .tm-sched-pal input.js-tm-sched');
      i.value = '#123456'; i.dispatchEvent(new Event('input', {bubbles: true})); }""")
    page.wait_for_timeout(300)
    rw = page.evaluate("""() => ({you: window.__app.state.couple.sched.you, colors: window.__app.state.couple.colors.you,
      dot: getComputedStyle(document.querySelector('#sheet [data-act=\"tmSchedWho\"][data-who=\"you\"] .tm-dot')).backgroundColor})""")
    check("무지개 동그라미(직접 고르기)로도 그 사람 색이 바뀜",
          rw["you"] == "#123456" and rw["colors"] == "#123456" and rw["dot"] == "rgb(18, 52, 86)", rw)
    page.click('#sheet .tm-sched-pal .tm-sw[data-color="#A68C53"]')
    page.wait_for_timeout(250)
    page.evaluate("() => window.__app.go('cal')")
    page.wait_for_timeout(400)
    cal = page.evaluate("""() => [...document.querySelectorAll('#s-cal [style*="background"]')]
      .map(e => getComputedStyle(e).backgroundColor).filter(c => c === 'rgb(166, 140, 83)')""")
    check("캘린더에도 준영 일정 색이 바로 반영", len(cal) >= 1, cal)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(300)
    page.click('#s-set [data-act="openThemeManager"]')
    page.wait_for_timeout(450)

    # ------------------------------------------------------------------
    # 4. 포인트 색 — 탭마다 고르고 그 화면에 적용
    # ------------------------------------------------------------------
    page.click('#sheet [data-act="tmAccentTab"][data-tab="photo"]')
    page.wait_for_timeout(250)
    page.click('#sheet .tm-acc-pal .tm-sw[data-color="#B4D8D4"]')
    page.wait_for_timeout(350)
    st = page.evaluate("""() => ({ta: window.__app.state.theme.tabAccents,
      lt: JSON.parse(localStorage.getItem('twolog:v1:localTheme') || '{}').tabAccents,
      legend: (document.querySelector('#sheet .tm-cur') || {}).textContent,
      chip: document.querySelector('#sheet [data-act="tmAccentTab"][data-tab="photo"]').getAttribute('style'),
      open: document.getElementById('sheetWrap').classList.contains('open')})""")
    check("사진첩 포인트 색이 tabAccents.photo 에 저장", st["ta"].get("photo") == "#B4D8D4", st["ta"])
    check("이 폰(localTheme)에도 저장", (st["lt"] or {}).get("photo") == "#B4D8D4", st["lt"])
    check("아래 한 줄 — 「사진첩 · #B4D8D4」", st["legend"].strip() == "사진첩 · #B4D8D4", st["legend"])
    check("선택된 칩이 그 색으로 채워지고 글씨는 검정 (밝은 색)",
          "#B4D8D4" in (st["chip"] or "") and "color:#111111" in (st["chip"] or ""), st["chip"])
    check("색을 골라도 시트가 닫히지 않음", st["open"])

    # 무지개 동그라미(직접 고르기)도 그 탭 색
    page.evaluate("""() => { const i = document.querySelector('#sheet .tm-acc-pal input.js-tm-acc');
      i.value = '#123456'; i.dispatchEvent(new Event('input', {bubbles: true})); }""")
    page.wait_for_timeout(300)
    rw = page.evaluate("""() => ({ta: window.__app.state.theme.tabAccents.photo,
      legend: (document.querySelector('#sheet .tm-cur') || {}).textContent})""")
    check("무지개 동그라미(직접 고르기)로도 포인트 색이 바뀜",
          rw["ta"] == "#123456" and rw["legend"].strip() == "사진첩 · #123456", rw)
    page.click('#sheet .tm-acc-pal .tm-sw[data-color="#B4D8D4"]')
    page.wait_for_timeout(250)

    page.keyboard.press("Escape")          # 완료처럼 시트를 닫고 탭으로 나가 봅니다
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
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(300)
    page.click('#s-set [data-act="openThemeManager"]')
    page.wait_for_timeout(450)
    page.click('#sheet [data-act="tmAccentTab"][data-tab="diary"]')
    page.wait_for_timeout(200)
    page.click('#sheet .tm-acc-pal .tm-sw[data-color="#DEA2A6"]')
    page.wait_for_timeout(300)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    page.evaluate("() => window.__app.go('diary')")
    page.wait_for_timeout(600)
    nd = page.evaluate("""() => { const b = document.querySelector('#s-diary .segs .seg-btn.active');
      const ic = document.querySelector('#tabbar .tab.active .ic');
      return {bg: getComputedStyle(b).backgroundColor, color: getComputedStyle(b).color, icon: getComputedStyle(ic).color}; }""")
    check("노트 화면 — 선택 칩·탭 아이콘이 노트 포인트 색",
          nd["bg"] == "rgb(141, 103, 106)" and nd["icon"] == "rgb(141, 103, 106)", nd)

    # 라이트 — 포인트 색 부분 스크린샷 (색을 고른 상태로)
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(300)
    page.click('#s-set [data-act="openThemeManager"]')
    page.wait_for_timeout(450)
    shot_accent(page, os.path.join(SHOT, "v66-theme-light-accent.png"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)

    # ------------------------------------------------------------------
    # 5. 전체 기본값으로
    # ------------------------------------------------------------------
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(300)
    page.click('#s-set [data-act="openThemeManager"]')
    page.wait_for_timeout(450)
    page.click('#sheet [data-act="tmAccentReset"]')
    page.wait_for_timeout(350)
    st = page.evaluate("""() => ({ta: window.__app.state.theme.tabAccents, legend: (document.querySelector('#sheet .tm-cur') || {}).textContent,
      open: document.getElementById('sheetWrap').classList.contains('open')})""")
    check("「전체 기본값으로」 — 네 탭 포인트 색 모두 초기화",
          st["ta"] == {} and st["legend"].strip().endswith("· 기본"), st)
    check("초기화 뒤에도 시트는 열려 있음", st["open"])
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    page.evaluate("() => window.__app.go('diary')")
    page.wait_for_timeout(500)
    nd = page.evaluate("""() => { const b = document.querySelector('#s-diary .segs .seg-btn.active');
      return getComputedStyle(b).backgroundColor; }""")
    check("초기화하면 선택 칩도 기본(검정)으로", nd == "rgb(17, 17, 17)", nd)

    # ------------------------------------------------------------------
    # 6. 다크 — 시트 모양·스크린샷
    # ------------------------------------------------------------------
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(300)
    page.click('#s-set [data-act="openThemeManager"]')
    page.wait_for_timeout(400)
    page.click('#sheet [data-act="mode"][data-mode="dark"]')
    page.wait_for_timeout(450)
    dm = page.evaluate("""() => ({theme: document.documentElement.getAttribute('data-theme'),
      active: (document.querySelector('#sheet [data-group="mode"] .seg-btn.active') || {}).textContent,
      lt: JSON.parse(localStorage.getItem('twolog:v1:localTheme') || '{}').mode})""")
    check("테마 시트에서 다크를 고르면 바로 다크", dm["theme"] == "dark" and dm["active"] == "다크", dm)
    check("고른 다크가 이 폰에 저장", dm["lt"] == "dark", dm["lt"])
    s = page.evaluate(SHEET_JS)
    check("다크에서도 제목·섹션 그대로, 캡션 색 없음",
          s["title"] == "테마 관리" and s["secs"] == ["화면 모드", "일정 색", "폰트", "포인트 색"] and not s["hasCap"], s["secs"])
    shot_top(page, os.path.join(SHOT, "v66-theme-dark.png"))
    # 다크에서도 색을 골라 둔 모습으로 포인트 색 부분을 남깁니다
    page.click('#sheet [data-act="tmAccentTab"][data-tab="diary"]')
    page.wait_for_timeout(200)
    page.click('#sheet .tm-acc-pal .tm-sw[data-color="#DEA2A6"]')
    page.wait_for_timeout(300)
    shot_accent(page, os.path.join(SHOT, "v66-theme-dark-accent.png"))

    page.click('#sheet [data-act="mode"][data-mode="light"]')
    page.wait_for_timeout(400)
    light = page.evaluate("""() => ({theme: document.documentElement.getAttribute('data-theme'),
      lt: JSON.parse(localStorage.getItem('twolog:v1:localTheme') || '{}').mode})""")
    check("라이트로 되돌리면 바로 라이트", light["theme"] == "light" and light["lt"] == "light", light)

    check("콘솔·페이지 오류 없음", len(errs) == 0, errs[:3])

    browser.close()

print()
print("실패:", fails if fails else "없음")
print("스크린샷:", SHOT)
import sys
sys.exit(1 if fails else 0)
