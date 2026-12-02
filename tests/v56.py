"""투로그 v56 확인 — 홈 맨 위 왼쪽의 「투로그 (twolog)」 글씨를 지우고, 오른쪽 두 아이콘은 그대로.

1) 버전: sw.js 캐시 twolog-v60 · APP_VERSION v60 · My 탭 「버전 v60」 · 예전 v55 문자열 없음
2) 홈 맨 위 왼쪽에 「투로그」·「(twolog)」 글씨가 없음 (IMG_4786)
   · .brand b 0개 · .brand .bw 0개 · .brand 안 텍스트 비어 있음 · body 어디에도 브랜드 글씨 없음(홈 화면 안)
3) 오른쪽 두 아이콘은 자리·간격 그대로
   · toggleMode(왼쪽) → openTheme(오른쪽) 순서 · 둘 다 30×30 · 사이 7px
   · 마지막 아이콘 오른쪽 끝 = .brand 오른쪽 여백(20px) 안쪽 끝 — 화면 오른쪽에서 20px
   · 아이콘 svg 그대로 · aria-label/title 그대로 · 브랜드 줄 높이 30px(늘어나지 않음)
4) 아이콘이 실제로 동작 — toggleMode 로 다크 모드가 켜지고, 그때도 글씨 없이 같은 자리
   · openTheme 로 테마 관리 시트가 열림 (닫기)
5) 「컬러」 시트에서 페이지 캡션 색을 켠 홈(.brand.cap-tint)에서도 글씨 없이 아이콘만 오른쪽 끝
6) 스크린샷 home-v57-no-brand.png (라이트·다크) · 콘솔/페이지 오류 0건

    python3 tests/v56.py            # 스크린샷은 downloads/twolog-screens/ 에 저장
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


def watch(page, bucket):
    page.on("pageerror", lambda e: bucket.append("pageerror: " + str(e)))
    page.on("console", lambda m: bucket.append("console: " + m.text) if m.type == "error" else None)


def tab(page, idx, wait=560):
    if idx == 4:
        # v61: 설정은 하단 탭이 아니라 홈 오른쪽 위 프로필
        page.evaluate("() => window.__app.go('set')")
        page.wait_for_timeout(wait)
        return
    page.locator("#tabbar .tab").nth(idx).click()
    page.wait_for_timeout(wait)


def brand_state(page):
    """홈 맨 위 브랜드 줄 — 글씨·아이콘 자리"""
    return page.evaluate("""() => {
      const b = document.querySelector('#s-home .brand');
      const r = b.getBoundingClientRect();
      const cs = getComputedStyle(b);
      const btns = [...b.querySelectorAll('.icon-btn')];
      const rects = btns.map(x => {
        const q = x.getBoundingClientRect();
        const c = getComputedStyle(x);
        return {act: x.getAttribute('data-act'), left: Math.round(q.left), right: Math.round(q.right),
                w: Math.round(q.width), h: Math.round(q.height),
                svg: x.querySelectorAll('svg').length,
                aria: x.getAttribute('aria-label') || '', title: x.getAttribute('title') || '',
                border: c.borderTopWidth, color: c.color};
      });
      return {
        txt: b.innerText.replace(/\\s+/g, ' ').trim(),
        textContent: (b.textContent || '').replace(/\\s+/g, ' ').trim(),
        bCount: b.querySelectorAll('b').length,
        bwCount: b.querySelectorAll('.bw').length,
        markCount: b.querySelectorAll('.mark').length,
        childTags: [...b.children].map(c => c.tagName.toLowerCase()),
        btns: rects,
        gap: rects.length > 1 ? rects[1].left - rects[0].right : null,
        brand: {left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top),
                h: Math.round(r.height), padR: Math.round(parseFloat(cs.paddingRight)),
                padL: Math.round(parseFloat(cs.paddingLeft)), cls: b.className},
        vw: window.innerWidth
      };
    }""")


with sync_playwright() as p:
    browser = launch(p)

    # ==================================================================
    # 1. 버전
    # ==================================================================
    ctx = new_ctx(browser)
    ctx.add_init_script("window.__TWOLOG_MODE = 'local';")
    page = ctx.new_page()
    errs = []
    watch(page, errs)
    stub_route(page)

    sw = page.request.get(URL + "sw.js").text()
    app_js = page.request.get(URL + "app.js").text()
    check("sw.js 캐시 버전 twolog-v60", 'const VERSION = "twolog-v61"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v59", 'var APP_VERSION = "v61"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("예전 v55 문자열이 남아 있지 않음",
          "twolog-v55" not in sw and 'APP_VERSION = "v55"' not in app_js)
    check("app.js 홈 브랜드에 「투로그」 글씨 없음 (마크업)",
          '<b>투로그</b><span class="bw">(twolog)</span>' not in app_js
          and 'data-pg="home">' in app_js)

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(900)
    tab(page, 4, 620)
    ver = page.evaluate("(document.querySelector('#s-set .app-ver') || {}).textContent || ''")
    check("My 탭 맨 위에 「버전 v60」", ver.strip() == "버전 v61", ver)
    tab(page, 0, 620)

    # ==================================================================
    # 2. 홈 맨 위 — 글씨 없음
    # ==================================================================
    h1 = brand_state(page)
    check("홈 .brand 안에 「투로그」·「(twolog)」 글씨 없음",
          h1["txt"] == "" and h1["textContent"] == "", (h1["txt"], h1["textContent"]))
    check("홈 .brand 에 <b>·.bw·.mark 없음 (글씨·로고 모두 없음)",
          h1["bCount"] == 0 and h1["bwCount"] == 0 and h1["markCount"] == 0,
          (h1["bCount"], h1["bwCount"], h1["markCount"]))
    # v58: 컬러 아이콘 옆에 «홈 위젯 설정»(톱니바퀴)이 하나 더 붙어 세 개입니다
    check("홈 .brand 자식은 아이콘 버튼만 (v56 두 개 → v58 세 개)",
          h1["childTags"] == ["button", "button", "button"] and len(h1["btns"]) == 3, h1["childTags"])
    home_txt = page.evaluate("() => document.querySelector('#s-home').innerText")
    check("홈 화면 어디에도 「투로그」·「(twolog)」 없음",
          "투로그" not in home_txt and "(twolog)" not in home_txt,
          [l for l in home_txt.splitlines() if "투로그" in l or "twolog" in l][:3])
    page.screenshot(path=os.path.join(SHOT, "home-v57-no-brand.png"))

    # ==================================================================
    # 3. 오른쪽 두 아이콘 — 자리·간격 그대로
    # ==================================================================
    b0, b1, b2 = h1["btns"][0], h1["btns"][1], h1["btns"][2]
    check("아이콘 순서 — 다크/라이트(toggleMode) · 컬러(openTheme) · 홈 위젯 설정(openHomeWidgets)",
          b0["act"] == "toggleMode" and b1["act"] == "openTheme" and b2["act"] == "openHomeWidgets",
          (b0["act"], b1["act"], b2["act"]))
    check("두 아이콘 30×30 그대로",
          all(x["w"] == 30 and x["h"] == 30 for x in (b0, b1)), (b0["w"], b0["w"], b1["w"], b1["h"]))
    check("아이콘 사이 간격 16px 그대로 (줄 gap 9 + 아이콘 사이 7)", h1["gap"] == 16, h1["gap"])
    check("오른쪽 끝 아이콘(홈 위젯 설정)이 화면 오른쪽 20px 안쪽 (오른쪽 끝 정렬 그대로)",
          abs((h1["vw"] - b2["right"]) - h1["brand"]["padR"]) <= 1
          and h1["vw"] - b2["right"] == 20, (h1["vw"] - b2["right"], h1["brand"]["padR"]))
    check("왼쪽이 비어 아이콘이 줄 오른쪽에 붙음",
          b0["left"] > h1["brand"]["left"] + 100, (b0["left"], h1["brand"]["left"]))
    check("세 아이콘 svg·aria-label·title 그대로",
          all(x["svg"] == 1 and x["aria"] and x["title"] for x in (b0, b1, b2)),
          [(x["aria"], x["title"], x["svg"]) for x in (b0, b1, b2)])
    check("브랜드 줄 높이 36px (위 여백 6 + 아이콘 30) — 글씨를 지워도 줄이 줄지 않음",
          h1["brand"]["h"] == 36, h1["brand"])
    check("브랜드 줄은 화면 맨 위 그대로", 0 <= h1["brand"]["top"] <= 40, h1["brand"])
    page.screenshot(path=os.path.join(SHOT, "home-v57-top.png"),
                    clip={"x": 0, "y": 0, "width": 390, "height": 70})

    # ==================================================================
    # 4. 아이콘 동작 — 다크 모드에서도 글씨 없이 같은 자리
    # ==================================================================
    page.locator('#s-home .brand [data-act="toggleMode"]').click()
    page.wait_for_timeout(600)
    mode = page.evaluate("() => document.documentElement.getAttribute('data-mode')")
    check("toggleMode 로 다크 모드가 켜짐", mode == "dark", mode)
    h2 = brand_state(page)
    check("다크 모드에서도 글씨 없음", h2["txt"] == "" and h2["bCount"] == 0, h2["txt"])
    check("다크 모드에서도 아이콘 30×30 · 간격 16px",
          all(x["w"] == 30 and x["h"] == 30 for x in h2["btns"]) and h2["gap"] == 16,
          (h2["btns"], h2["gap"]))
    check("다크 모드에서도 오른쪽 끝 정렬 그대로", h2["vw"] - h2["btns"][-1]["right"] == 20,
          h2["vw"] - h2["btns"][-1]["right"])
    dark_bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    check("다크 모드 바탕이 어두움", sum(int(n) for n in re.findall(r"\d+", dark_bg)[:3]) < 90, dark_bg)
    page.screenshot(path=os.path.join(SHOT, "home-v57-dark.png"))

    page.locator('#s-home .brand [data-act="toggleMode"]').click()
    page.wait_for_timeout(600)
    mode = page.evaluate("() => document.documentElement.getAttribute('data-mode')")
    check("한 번 더 누르면 라이트로 돌아옴", mode in (None, "light"), mode)

    page.locator('#s-home .brand [data-act="openTheme"]').click()
    page.wait_for_timeout(500)
    sheet_open = page.evaluate("() => document.getElementById('sheetWrap').classList.contains('open')")
    check("openTheme 로 「컬러」 시트가 열림",
          sheet_open is True
          and page.evaluate("(document.querySelector('#sheet .sheet-hd h2') || {}).textContent || ''") == "컬러",
          sheet_open)
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)

    # ==================================================================
    # 5. 제목 줄 색(캡션 띠)을 켰을 때 — My 탭 «테마 관리»의 페이지 캡션 색으로 켜고 홈에서 확인
    # ==================================================================
    tab(page, 4, 620)
    page.locator('#s-set [data-act="openThemeManager"]').first.click()
    page.wait_for_timeout(600)
    cap_btns = page.locator('#sheet [data-act="pickCapAll"]')
    check("테마 관리 시트에 페이지 캡션 색 버튼이 있음", cap_btns.count() >= 2, cap_btns.count())
    page.locator('#sheet [data-act="pickCapAll"][data-color="#FAEDE8"]').first.click()
    page.wait_for_timeout(500)
    page.keyboard.press("Escape")
    page.wait_for_timeout(500)
    tab(page, 0, 700)
    h3 = brand_state(page)
    check("캡션 띠(.brand.cap-tint)가 켜짐", "cap-tint" in h3["brand"]["cls"], h3["brand"]["cls"])
    check("캡션 띠에서도 글씨 없음", h3["txt"] == "" and h3["bCount"] == 0, h3["txt"])
    check("캡션 띠에서도 아이콘들이 오른쪽 끝 (띠 안쪽 16px)",
          len(h3["btns"]) == 3
          and abs((h3["brand"]["right"] - h3["btns"][2]["right"]) - h3["brand"]["padR"]) <= 1
          and h3["brand"]["padR"] == 16,
          (h3["brand"], h3["btns"]))
    page.screenshot(path=os.path.join(SHOT, "home-v57-cap-tint.png"))

    check("콘솔·페이지 오류 없음", not errs, errs[:5])
    browser.close()

print("")
if fails:
    print("FAILED %d — %s" % (len(fails), fails))
    raise SystemExit(1)
print("ALL PASS — v57")
