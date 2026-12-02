"""투로그 v61 확인 — UI 규칙 여덟 가지 · 라이트/다크 가시성.

    python3 tests/v61.py

1) 색 — CSS 변수만 (--bg --surface --text --sub --line --accent --btn --btn-text
   --off --scrim --danger). styles.css 에 raw hex 없음. 활성 탭·토글·포커스는 --accent
2) 화면 모드 — 라이트 / 다크 / 시스템, html[data-theme], 이 기기에만 저장
3) 모든 하단 시트 — 손잡이 · 왼쪽 제목 · 오른쪽 × · 모서리 20px · 전체 폭 주 버튼 ·
   ESC · 배경 탭 · 닫기 · 아래에서 올라오는 애니메이션
4) 알림 설정 시트 — 행마다 제목·짧은 설명 + 오른쪽 토글(46x28, ON 은 --accent)
5) 화면 잠금 시트 — 4칸 PIN, 1/2 → 2/2, 틀리면 --danger 테두리 + 안내
6) 하단 탭 — 오늘 / 캘린더 / 노트 / 사진첩 (설정은 홈 오른쪽 위 프로필)
7) 홈 — 카드 4장, 0.5px --line 테두리, 모서리 12px, 그림자 없음
8) 이모지 → 라인 아이콘 · 글자 크기 20/15/13 세 단계
+ 라이트·다크 주요 화면의 «안 보이는 글자» 점검 (명도 대비 2.9 미만이면 실패)
"""
import functools, http.server, os, re, socketserver, threading, time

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


def new_ctx(browser, **kw):
    args = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                device_scale_factor=2)
    args.update(kw)
    return browser.new_context(**args)


def stub_route(page):
    page.route(ESM, lambda route: route.fulfill(status=200, content_type="application/javascript", body=STUB))


# ------------------------------------------------------------------ helpers
# 화면에 그려진 글자의 색과 바탕색을 재서 «안 보이는 글자»를 찾습니다.
AUDIT_JS = r"""
() => {
  const parse = c => {
    const m = String(c).match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(',').map(x => parseFloat(x));
    return { r:p[0], g:p[1], b:p[2], a: p.length>3 ? p[3] : 1 };
  };
  const lum = c => {
    const f = v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055,2.4); };
    return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b);
  };
  const mix = (top, bot) => ({ r: top.r*top.a + bot.r*(1-top.a), g: top.g*top.a + bot.g*(1-top.a),
                               b: top.b*top.a + bot.b*(1-top.a), a:1 });
  const bgOf = el => {
    let cur = el, acc = null;
    while (cur) {
      const cs = getComputedStyle(cur);
      const c = parse(cs.backgroundColor);
      if (c && c.a > 0) acc = acc ? mix(acc, c) : c;
      if (c && c.a >= 0.999) return acc;
      cur = cur.parentElement;
    }
    const body = parse(getComputedStyle(document.body).backgroundColor) || {r:255,g:255,b:255,a:1};
    return acc ? mix(acc, body) : body;
  };
  const out = [];
  const walk = el => {
    for (const ch of el.children) {
      const cs = getComputedStyle(ch);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
      const own = [...ch.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim())
        .map(n => n.textContent.trim()).join(' ');
      if (own) {
        const fg = parse(cs.color);
        if (fg) {
          let f = fg;
          if (fg.a < 1) f = mix(fg, bgOf(ch));
          const bg = bgOf(ch);
          const L1 = lum(f), L2 = lum(bg);
          const ratio = (Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05);
          out.push({ t: own.slice(0,24), ratio: Math.round(ratio*100)/100,
                     color: cs.color, bg: 'rgb(' + Math.round(bg.r) + ', ' + Math.round(bg.g) + ', ' + Math.round(bg.b) + ')',
                     fs: cs.fontSize });
        }
      }
      walk(ch);
    }
  };
  walk(document.querySelector('.phone'));
  return out;
}
"""


def audit(page, label):
    rows = page.evaluate(AUDIT_JS)
    bad = [r for r in rows if r["ratio"] < 2.9]
    check("가시성 · %s — 글자 %d개 모두 읽힘" % (label, len(rows)), not bad,
          [(r["t"], r["ratio"], r["color"], r["bg"]) for r in bad[:5]])
    return bad


def close_sheet(page):
    if page.locator("#sheetWrap.open").count():
        page.keyboard.press("Escape")
        page.wait_for_timeout(350)


with sync_playwright() as p:
    browser = launch(p)

    ctx = new_ctx(browser)
    ctx.add_init_script("window.__TWOLOG_MODE = 'local';")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    stub_route(page)

    # ==================================================================
    # 0. 버전
    # ==================================================================
    sw = page.request.get(URL + "sw.js").text()
    app_js = page.request.get(URL + "app.js").text()
    css = page.request.get(URL + "styles.css").text()
    check("sw.js 캐시 twolog-v61", 'const VERSION = "twolog-v61"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v61", 'var APP_VERSION = "v61"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(1100)

    # ==================================================================
    # 1. 색 — 변수만 · 포인트 색 하나
    # ==================================================================
    # 변수 선언부(:root / html[data-theme] / @media print)만 hex 를 허용
    def cut_block(text, start):
        i = text.find(start)
        if i < 0:
            return text
        j = text.find("{", i)
        depth = 0
        k = j
        while k < len(text):
            if text[k] == "{":
                depth += 1
            elif text[k] == "}":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        return text[:i] + text[k + 1:]

    rest = css
    for head in (":root{", 'html[data-theme="light"]', 'html[data-theme="dark"]', "@media print{"):
        rest = cut_block(rest, head)
    hexes = re.findall(r"#[0-9a-fA-F]{3,8}\b", rest)
    check("CSS 에 raw hex 가 남아 있지 않음 (변수 선언부 제외)", not hexes, hexes[:5])
    check("예전 주황빨강(#D96B52 · #C25C45)과 연보라(#5F6F65)가 CSS 에 없음",
          not any(h in css.upper() for h in ("#D96B52", "#C25C45", "#5F6F65", "#FAEDE8")))

    vars_need = ["--bg", "--surface", "--text", "--sub", "--line", "--accent", "--btn",
                 "--btn-text", "--off", "--scrim", "--danger"]
    root_block = re.search(r":root\{.*?\n\}", css, re.S).group(0)
    check("변수 11개가 :root 에 모두 있음", all(v + ":" in root_block for v in vars_need),
          [v for v in vars_need if v + ":" not in root_block])
    check("라이트 값이 규칙과 같음 (bg #FFFFFF · surface #F4F4F5 · text #111111 · sub #8A8A8E · line #EEEEEF · btn #111111 · btn-text #FFFFFF · off #E4E4E6)",
          all(s in root_block for s in ["--bg:#FFFFFF", "--surface:#F4F4F5", "--text:#111111",
                                        "--sub:#8A8A8E", "--line:#EEEEEF", "--btn:#111111",
                                        "--btn-text:#FFFFFF", "--off:#E4E4E6"]))
    dark_block = re.search(r'html\[data-theme="dark"\][^{]*\{.*?\n\}', css, re.S).group(0)
    check("다크 값이 규칙과 같음 (bg #1C1C1E · surface #2A2A2C · text #F2F2F2 · sub #9A9A9F · line #2C2C2E · btn #F2F2F2 · btn-text #111111 · off #3A3A3C)",
          all(s in dark_block for s in ["--bg:#1C1C1E", "--surface:#2A2A2C", "--text:#F2F2F2",
                                        "--sub:#9A9A9F", "--line:#2C2C2E", "--btn:#F2F2F2",
                                        "--btn-text:#111111", "--off:#3A3A3C"]))

    base = page.evaluate("""() => {
      const cs = getComputedStyle(document.documentElement), b = getComputedStyle(document.body);
      const tabs = [...document.querySelectorAll('#tabbar .tab')];
      const act = tabs.find(t => t.classList.contains('active'));
      const off = tabs.find(t => !t.classList.contains('active'));
      return {
        bg: cs.getPropertyValue('--bg').trim(), surface: cs.getPropertyValue('--surface').trim(),
        text: cs.getPropertyValue('--text').trim(), sub: cs.getPropertyValue('--sub').trim(),
        line: cs.getPropertyValue('--line').trim(), btn: cs.getPropertyValue('--btn').trim(),
        btnText: cs.getPropertyValue('--btn-text').trim(), off: cs.getPropertyValue('--off').trim(),
        scrim: cs.getPropertyValue('--scrim').trim(), danger: cs.getPropertyValue('--danger').trim(),
        bodyBg: b.backgroundColor, bodyColor: b.color,
        actColor: act ? getComputedStyle(act).color : '',
        offColor: off ? getComputedStyle(off).color : ''
      };
    }""")
    check("라이트 계산값 — 바탕 rgb(255,255,255) · 글자 rgb(17,17,17)",
          base["bodyBg"] == "rgb(255, 255, 255)" and base["bodyColor"] == "rgb(17, 17, 17)", base)
    check("활성 탭은 --accent 색, 비활성 탭은 --sub 색",
          base["actColor"] == "rgb(17, 17, 17)" and base["offColor"] == "rgb(138, 138, 142)",
          (base["actColor"], base["offColor"]))

    # 꾸미기에서 고른 색이 --accent 로
    page.evaluate("() => { window.__app.state.theme.homeTitleBg = '#3B6E4F'; window.__app.rerender(); }")
    page.wait_for_timeout(300)
    acc_light = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()")
    tab_col = page.evaluate("() => getComputedStyle(document.querySelector('#tabbar .tab.active')).color")
    check("꾸미기에서 고른 색이 --accent 로 (라이트 #3B6E4F)", acc_light.lower() == "#3b6e4f", acc_light)
    check("활성 탭도 그 색을 따름", tab_col == "rgb(59, 110, 79)", tab_col)

    # ==================================================================
    # 2. 화면 모드 — 라이트 / 다크 / 시스템
    # ==================================================================
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(500)
    segs = page.evaluate("""() => [...document.querySelectorAll('#s-set .mode-card .seg-btn')]
        .map(b => ({ k: b.getAttribute('data-mode'), t: b.textContent.trim() }))""")
    check("설정에 라이트 · 다크 · 시스템 세 가지 선택", [s["t"] for s in segs] == ["라이트", "다크", "시스템"]
          and [s["k"] for s in segs] == ["light", "dark", "system"], segs)

    page.click('#s-set .mode-card .seg-btn[data-mode="dark"]')
    page.wait_for_timeout(500)
    dk = page.evaluate("""() => ({
      theme: document.documentElement.getAttribute('data-theme'),
      bg: getComputedStyle(document.body).backgroundColor,
      stored: localStorage.getItem('twolog:v1:localTheme')
    })""")
    check("다크를 고르면 html[data-theme=dark] · 바탕 rgb(28,28,30)",
          dk["theme"] == "dark" and dk["bg"] == "rgb(28, 28, 30)", dk)
    check("이 기기에만 저장 (localTheme.mode = dark)", dk["stored"] and '"mode":"dark"' in dk["stored"].replace(" ", ""), dk["stored"])
    acc_dark = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()")
    check("다크에서는 고른 색을 더 밝게 보정 (#7B9D89)", acc_dark.lower() == "#7b9d89", acc_dark)

    page.click('#s-set .mode-card .seg-btn[data-mode="system"]')
    page.emulate_media(color_scheme="dark")
    page.wait_for_timeout(500)
    s1 = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    page.emulate_media(color_scheme="light")
    page.wait_for_timeout(500)
    s2 = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    check("시스템을 고르면 폰 설정을 따라 바로 바뀜 (다크 → 라이트)", s1 == "dark" and s2 == "light", (s1, s2))
    page.click('#s-set .mode-card .seg-btn[data-mode="light"]')
    page.wait_for_timeout(400)

    # ==================================================================
    # 3. 모든 하단 시트 공통 모양
    # ==================================================================
    page.locator('#s-set [data-act="openNotifSheet"]').click()
    page.wait_for_timeout(700)
    sheet = page.evaluate("""() => {
      const sh = document.getElementById('sheet'), hd = sh.querySelector('.sheet-hd');
      const h2 = hd.querySelector('h2'), x = hd.querySelector('[data-close]');
      const cs = getComputedStyle(sh);
      const r = sh.getBoundingClientRect(), hr = h2.getBoundingClientRect(), xr = x.getBoundingClientRect();
      return {
        grab: !!sh.querySelector('.grab'),
        title: h2.textContent.trim(),
        align: getComputedStyle(h2).textAlign,
        titleLeft: hr.left, closeRight: xr.right, sheetRight: r.right,
        closeSvg: !!x.querySelector('svg'),
        radius: cs.borderTopLeftRadius,
        transition: cs.transitionProperty,
        open: document.getElementById('sheetWrap').classList.contains('open')
      };
    }""")
    check("시트 손잡이 · 제목(왼쪽) · 오른쪽 × 닫기",
          sheet["grab"] and sheet["title"] == "알림 설정" and sheet["align"] == "left"
          and sheet["closeSvg"] and sheet["titleLeft"] < 60 and abs(sheet["sheetRight"] - sheet["closeRight"]) < 24, sheet)
    check("시트 위 모서리 20px", sheet["radius"] == "20px", sheet["radius"])
    check("아래에서 올라오는 애니메이션 (transform 전환)", "transform" in (sheet["transition"] or ""), sheet["transition"])
    btns = page.evaluate("""() => {
      const b = document.getElementById('sheet').querySelector('.btn-primary');
      const sh = document.getElementById('sheet');
      const r = b.getBoundingClientRect(), sr = sh.getBoundingClientRect();
      const cs = getComputedStyle(sh);
      return { w: r.width, inner: sr.width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight),
               bg: getComputedStyle(b).backgroundColor, color: getComputedStyle(b).color };
    }""")
    check("주 버튼은 시트 전체 폭 · 배경 --btn · 글자 --btn-text",
          abs(btns["w"] - btns["inner"]) < 2 and btns["bg"] == "rgb(17, 17, 17)" and btns["color"] == "rgb(255, 255, 255)", btns)
    page.keyboard.press("Escape")
    page.wait_for_timeout(450)
    check("ESC 로 시트가 닫힘", not page.evaluate("() => document.getElementById('sheetWrap').classList.contains('open')"))
    page.locator('#s-set [data-act="openNotifSheet"]').click()
    page.wait_for_timeout(600)
    page.locator("#sheetWrap .backdrop").click(position={"x": 20, "y": 20})
    page.wait_for_timeout(450)
    check("배경을 눌러도 닫힘", not page.evaluate("() => document.getElementById('sheetWrap').classList.contains('open')"))
    page.locator('#s-set [data-act="openNotifSheet"]').click()
    page.wait_for_timeout(600)
    page.locator("#sheet .sheet-hd [data-close]").click()
    page.wait_for_timeout(450)
    check("오른쪽 × 로도 닫힘", not page.evaluate("() => document.getElementById('sheetWrap').classList.contains('open')"))

    # ==================================================================
    # 4. 알림 설정 시트
    # ==================================================================
    page.locator('#s-set [data-act="openNotifSheet"]').click()
    page.wait_for_timeout(650)
    nr = page.evaluate("""() => [...document.querySelectorAll('#sheet .notif-row')].map(r => {
      const t = r.querySelector('.nt'), d = r.querySelector('.nd'), g = r.querySelector('.tgl');
      const rr = r.getBoundingClientRect(), gr = g.getBoundingClientRect();
      return { title: t.textContent.trim(), desc: d.textContent.trim(),
               titleLeft: t.getBoundingClientRect().left,
               gap: Math.round(rr.right - gr.right),
               w: Math.round(gr.width), h: Math.round(gr.height),
               on: g.classList.contains('on'), bg: getComputedStyle(g).backgroundColor,
               role: r.getAttribute('role'), checked: r.getAttribute('aria-checked') };
    })""")
    check("알림 행 3개 — 왼쪽 제목·설명, 오른쪽 끝 토글",
          len(nr) == 3 and all(x["gap"] < 24 for x in nr) and all(x["titleLeft"] < 60 for x in nr), nr)
    check("토글 46x28", all(x["w"] == 46 and x["h"] == 28 for x in nr), [(x["w"], x["h"]) for x in nr])
    acc_now = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()")
    check("켜진 토글은 --accent 색", nr[0]["on"] and nr[0]["bg"] == tab_col, (nr[0], acc_now))
    check("설명은 짧게 (14자 이내)", all(len(x["desc"]) <= 14 for x in nr), [x["desc"] for x in nr])
    check("토글은 role=switch · aria-checked", all(x["role"] == "switch" and x["checked"] in ("true", "false") for x in nr),
          [(x["role"], x["checked"]) for x in nr])
    page.screenshot(path=os.path.join(SHOT, "v61-notif-sheet-light.png"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)

    # ==================================================================
    # 5. 화면 잠금 — 4칸 PIN · 1/2 → 2/2 · 틀리면 danger
    # ==================================================================
    page.locator('#s-set [data-act="lockArchiveSheet"]').click()
    page.wait_for_timeout(600)
    page.locator('#sheet [data-act="lockToggle"]').click()
    page.wait_for_timeout(650)
    pin = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      const boxes = [...sh.querySelectorAll('#pinFlow .pin-box')];
      return {
        head: (sh.querySelector('.sheet-hd h2') || {}).textContent || '',
        n: boxes.length,
        cur: boxes.filter(b => b.classList.contains('cur')).length,
        curBorder: boxes[0] ? getComputedStyle(boxes[0]).borderColor : '',
        fields: sh.querySelectorAll('#lockForm input').length,
        step: (sh.querySelector('.pin-step') || {}).textContent || '',
        hint: (sh.querySelector('.pin-hint') || {}).textContent || ''
      };
    }""")
    check("밑줄 입력창 대신 4칸 PIN", pin["n"] == 4 and pin["fields"] == 0, pin)
    check("지금 입력할 칸만 --accent 테두리", pin["cur"] == 1 and pin["curBorder"] == tab_col, pin)
    check("1단계 「1/2」", pin["step"].strip() == "1/2", pin["step"])
    for k in "1234":
        page.locator('#sheet [data-act="pinKey"][data-k="%s"]' % k).click()
        page.wait_for_timeout(90)
    pin2 = page.evaluate("""() => ({
      step: document.querySelector('#pinFlow .pin-step').textContent.trim(),
      hint: document.querySelector('#pinFlow .pin-hint').textContent.trim()
    })""")
    check("네 자리를 넣으면 2단계 「2/2」 · 「한 번 더 입력하세요」",
          pin2["step"] == "2/2" and pin2["hint"] == "한 번 더 입력하세요", pin2)
    for k in "9999":
        page.locator('#sheet [data-act="pinKey"][data-k="%s"]' % k).click()
        page.wait_for_timeout(90)
    bad = page.evaluate("""() => {
      const boxes = [...document.querySelectorAll('#pinFlow .pin-box')];
      return { msg: document.querySelector('#pinFlow .pin-msg').textContent.trim(),
               bad: document.querySelector('#pinFlow .pin-boxes').classList.contains('bad'),
               color: getComputedStyle(boxes[0]).borderColor,
               step: document.querySelector('#pinFlow .pin-step').textContent.trim(),
               saved: localStorage.getItem('twolog:v1:lock') };
    }""")
    check("숫자가 다르면 --danger 테두리와 안내",
          bad["bad"] and bad["color"] == "rgb(217, 72, 59)" and bad["msg"] == "숫자가 달라요. 다시 입력하세요.", bad)
    check("틀린 뒤 다시 입력할 수 있음 (1/2 로 돌아감)", bad["step"] == "1/2", bad["step"])
    page.screenshot(path=os.path.join(SHOT, "v61-lock-pin-light.png"))
    for k in "1234":
        page.locator('#sheet [data-act="pinKey"][data-k="%s"]' % k).click()
        page.wait_for_timeout(80)
    for k in "1234":
        page.locator('#sheet [data-act="pinKey"][data-k="%s"]' % k).click()
        page.wait_for_timeout(80)
    page.wait_for_timeout(700)
    saved = page.evaluate("() => localStorage.getItem('twolog:v1:lock')")
    check("같은 숫자를 두 번 넣으면 잠금이 켜지고 이 기기에만 저장",
          saved and '"on":true' in saved.replace(" ", "") and "1234" in saved, saved)
    page.evaluate("() => { localStorage.removeItem('twolog:v1:lock'); }")
    close_sheet(page)

    # ==================================================================
    # 6. 하단 탭 — 오늘 / 캘린더 / 노트 / 사진첩
    # ==================================================================
    page.evaluate("() => window.__app.go('home')")
    page.wait_for_timeout(500)
    tb = page.evaluate("""() => ({
      labels: [...document.querySelectorAll('#tabbar .tab .lb')].map(e => e.textContent.trim()),
      setTab: [...document.querySelectorAll('#tabbar .tab')].some(t => t.textContent.includes('설정')),
      profile: !!document.querySelector('#s-home .home-profile')
    })""")
    check("하단 탭은 오늘 · 캘린더 · 노트 · 사진첩 네 개", tb["labels"] == ["오늘", "캘린더", "노트", "사진첩"], tb)
    check("설정 탭은 없어지고 홈 오른쪽 위 프로필로 옮겨짐", not tb["setTab"] and tb["profile"], tb)
    page.click("#s-home .home-profile")
    page.wait_for_timeout(500)
    check("프로필 아이콘을 누르면 설정 화면이 열림",
          page.evaluate("() => document.getElementById('s-set').classList.contains('active')"))
    page.evaluate("() => window.__app.go('home')")
    page.wait_for_timeout(400)

    # ==================================================================
    # 7. 홈 — 카드 4장
    # ==================================================================
    cards = page.evaluate("""() => [...document.querySelectorAll('#s-home .hm-card')].map(c => {
      const cs = getComputedStyle(c), r = c.getBoundingClientRect();
      return { title: c.querySelector('.hm-hd h2').textContent.trim(),
               border: cs.borderTopWidth + ' ' + cs.borderTopStyle + ' ' + cs.borderTopColor,
               radius: cs.borderTopLeftRadius, shadow: cs.boxShadow,
               width: Math.round(r.width) };
    })""")
    check("홈 카드 4장 — 함께한 날 · 오늘 일정 · 같이 할 일 · 이번 달 지출",
          [c["title"] for c in cards] == ["함께한 날", "오늘 일정", "같이 할 일", "이번 달 지출"],
          [c["title"] for c in cards])
    decl = re.search(r"\.hm-card\{[^}]*border:0\.5px solid var\(--line\)[^}]*\}", css, re.S)
    check("카드 테두리 0.5px solid var(--line) (rgb(238,238,239))",
          bool(decl) and all(c["border"].endswith("rgb(238, 238, 239)") for c in cards),
          [c["border"] for c in cards])
    check("카드 모서리 12px · 그림자 없음", all(c["radius"] == "12px" and c["shadow"] == "none" for c in cards),
          [(c["radius"], c["shadow"]) for c in cards])

    # ==================================================================
    # 8. 이모지 → 라인 아이콘 · 글자 크기 3단계
    # ==================================================================
    emoji = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
    chrome = ""
    for tab in ("home", "cal", "diary", "photo"):
        page.evaluate("(t) => window.__app.go(t)", tab)
        page.wait_for_timeout(350)
        chrome += page.evaluate("() => document.querySelector('#tabbar').innerText")
        chrome += page.evaluate("() => document.querySelector('.screen.active').innerText")
    found = sorted(set(c for c in chrome if emoji.match(c)))
    # 🤎 는 커플 카드의 기능 아이콘, 🎈·🧳 는 사용자가 만든 노트 카테고리 이름 — 그대로 둡니다
    leftovers = [c for c in found if c not in ("🤎", "🎈", "🧳")]
    check("앱 화면에 장식 이모지가 남아 있지 않음 (커플 하트·사용자 카테고리 제외)", not leftovers, leftovers)
    check("하단 탭 아이콘은 라인 SVG", page.evaluate("""() => [...document.querySelectorAll('#tabbar .tab .ic svg')].length""") == 4)

    sizes = sorted(set(re.findall(r"font-size:([0-9.]+px)", css)))
    check("CSS 글자 크기는 20px · 15px · 13px 세 단계만", sizes == ["13px", "15px", "20px"], sizes)
    sample = page.evaluate("""() => {
      const out = [];
      document.querySelectorAll('.phone *').forEach(e => {
        if (!e.textContent || !e.textContent.trim()) return;
        if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return;
        out.push(getComputedStyle(e).fontSize);
      });
      return [...new Set(out)];
    }""")
    check("화면에 그려진 글자 크기도 세 단계 안에 있음", set(sample) <= {"13px", "15px", "20px"}, sample)

    # ==================================================================
    # 9. 라이트 · 다크 가시성 (주요 화면 + 시트)
    # ==================================================================
    shots = []
    for mode in ("light", "dark"):
        page.evaluate("(m) => window.__app.setMode(m)", mode)
        page.wait_for_timeout(350)
        for tab, name in (("home", "home"), ("cal", "cal"), ("diary", "note"), ("photo", "photo"), ("set", "set")):
            page.evaluate("(t) => window.__app.go(t)", tab)
            page.wait_for_timeout(500)
            audit(page, "%s/%s" % (mode, name))
            path = os.path.join(SHOT, "v61-%s-%s.png" % (name, mode))
            page.screenshot(path=path)
            shots.append(path)
        # 시트도 같은 기준으로
        page.locator('#s-set [data-act="openNotifSheet"]').click()
        page.wait_for_timeout(600)
        audit(page, "%s/notif" % mode)
        page.screenshot(path=os.path.join(SHOT, "v61-notif-sheet-%s.png" % mode))
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        page.locator('#s-set [data-act="lockArchiveSheet"]').click()
        page.wait_for_timeout(500)
        page.locator('#sheet [data-act="lockToggle"]').click()
        page.wait_for_timeout(550)
        audit(page, "%s/pin" % mode)
        page.screenshot(path=os.path.join(SHOT, "v61-lock-pin-%s.png" % mode))
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        page.evaluate("() => { localStorage.removeItem('twolog:v1:lock'); }")

    check("라이트·다크 스크린샷 저장 (10장)", len(shots) == 10, len(shots))
    check("콘솔/페이지 오류 0건", not errs, errs[:4])
    ctx.close()
    browser.close()

print()
print("실패:", fails if fails else "없음")
import sys
sys.exit(1 if fails else 0)
