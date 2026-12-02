"""투로그 v72 확인 — 포인트 색 «원색 그대로» · 사진첩 진입 «한 칸 위로»

    python3 tests/v72.py

1) 버전 — sw.js «twolog-v72» · app.js APP_VERSION "v72" · 설정 맨 위 「버전 v72」
2) 코드 — deepenForLight(색을 깎던 함수)가 사라지고, 칠하는 자리는 원색(raw) 그대로
3) 라이트에서 #EFD353(레몬)을 고르면
   · 미리 보기 선택 칩 · 추가하기 버튼 · 화면 모드 «라이트» 칸 바탕 = rgb(239,211,83) 그대로
   · 그 위 글씨는 검정 rgb(17,17,17) (자동 대비)
   · 아주 연한 색이므로 얇은 테두리(1px rgba(0,0,0,.12)) — 새 리스트 카드는 테두리 0px 유지
   · 흰 바탕에 직접 쓰는 글씨(하단 탭 활성 아이콘·글씨, 새 리스트 글씨)만 «읽히는 만큼» 보정
     (색조는 노랑 그대로 · 흰 바탕 대비 2.4:1 이상 · 예전 황토색처럼 어둡지 않음)
4) 앱 화면 — 노트 탭 선택 칩 · 주요 버튼(--btn·--point·--chip-on)이 모두 원색 그대로
5) 연한 파스텔(#F2CFC9)도 원색 그대로 + 테두리
6) 다크 모드 — 같은 색이 뭉개지지 않고, 채운 자리 위 글씨는 검정
7) 사진첩 진입 — 아이콘 줄(🔍 📅 +) 아래 위 여백이 «한 칸 위로» (25~50px)
   · 위쪽에 이전 날짜 사진 조각이 비치지 않고(숨김), 위로 스크롤하면 드러남 (긴 목록)
   · 아래 여백 20px 이상 · 콘솔 오류 0
8) 스크린샷 → downloads/twolog-screens/v72-theme-yellow.png · v72-photo-entry.png
"""
import functools, http.server, json, os, re, socketserver, sys, threading, time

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
    page.route(ESM, lambda route: route.fulfill(status=200,
                                                content_type="application/javascript", body=STUB))


LEMON = "#EFD353"
LEMON_RGB = "rgb(239, 211, 83)"
PASTEL = "#F2CFC9"          # 블러시 — 아주 연한 파스텔
INK = "rgb(17, 17, 17)"


def rgb(hexs):
    h = hexs.lstrip("#")
    return "rgb(%d, %d, %d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_of(css):
    m = re.findall(r"\d+(?:\.\d+)?", css or "")
    return tuple(int(float(x)) for x in m[:3]) if len(m) >= 3 else None


def lum_of(rgbv):
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgbv
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(rgb1, rgb2):
    a, b = lum_of(rgb1) + 0.05, lum_of(rgb2) + 0.05
    return max(a, b) / min(a, b)


PAGE_BG = {"light": (255, 255, 255), "dark": (28, 28, 30)}


PREVIEW_JS = """() => {
  const sh = document.getElementById('sheet');
  const pv = sh.querySelector('.tm-prev');
  const cs = e => e ? getComputedStyle(e) : null;
  const chip = pv.querySelector('.tp-chip.on');
  const card = pv.querySelector('.tp-card');
  const btn = pv.querySelector('.tp-btn');
  const tab = pv.querySelector('.tp-tab.on');
  const seg = sh.querySelector('.seg .seg-btn.active');
  const g = k => getComputedStyle(document.documentElement).getPropertyValue(k).trim();
  return {
    chipBg: cs(chip).backgroundColor, chipInk: cs(chip).color,
    chipBorderW: cs(chip).borderTopWidth, chipBorderC: cs(chip).borderTopColor,
    cardBg: cs(card).backgroundColor, cardInk: cs(card).color,
    cardBorder: cs(card).borderTopWidth,
    btnBg: cs(btn).backgroundColor, btnInk: cs(btn).color, btnShadow: cs(btn).boxShadow,
    segBg: seg ? cs(seg).backgroundColor : '', segInk: seg ? cs(seg).color : '',
    segShadow: seg ? cs(seg).boxShadow : '',
    tabInk: cs(tab).color,
    accent: g('--accent'), fill: g('--fill'), fillInk: g('--fill-ink'),
    chipOn: g('--chip-on'), btn: g('--btn'), point: g('--point'),
    cur: (sh.querySelector('.tm-cur') || {}).textContent || ''
  };
}"""

PHOTO_JS = """() => {
  const scr = document.getElementById('screens');
  const sec = document.getElementById('s-photo');
  const hdr = sec.querySelector('.hdr');
  const hb = hdr.getBoundingClientRect().bottom;
  const days = [...sec.querySelectorAll('.pday')];
  const vis = days.filter(d => getComputedStyle(d).visibility !== 'hidden');
  const hid = days.filter(d => getComputedStyle(d).visibility === 'hidden');
  const first = vis[0] || null;
  const last = days[days.length - 1];
  const vpTop = scr.getBoundingClientRect().top;
  return {
    pfit: sec.getAttribute('data-pfit'), ptop: sec.getAttribute('data-ptop'),
    days: days.length, vis: vis.length, hid: hid.length,
    hdrH: Math.round(hdr.getBoundingClientRect().height),
    gapTop: first ? Math.round(first.getBoundingClientRect().top - hb) : null,
    firstLbl: first ? first.querySelector('.pday-hd').textContent.trim() : '',
    bottomGap: last ? Math.round(document.getElementById('tabbar').getBoundingClientRect().top
                                - last.getBoundingClientRect().bottom) : null,
    /* 위쪽(아이콘 줄 아래 ~ 첫 날짜)에 보이는 사진·글자가 있는지 — 숨김 처리 확인 */
    paintedAbove: days.filter(d => getComputedStyle(d).visibility !== 'hidden'
                                   && d.getBoundingClientRect().top < hb).length,
    scrollTop: Math.round(scr.scrollTop)
  };
}"""


def open_theme(pg):
    pg.evaluate("() => window.__app.go('set')")
    pg.wait_for_timeout(300)
    pg.evaluate("() => document.querySelector('[data-act=openThemeManager]').click()")
    pg.wait_for_timeout(700)


def pick(pg, color):
    pg.locator('#sheet .tm-acc-pal .tm-sw[data-color="%s"]' % color).click()
    pg.wait_for_timeout(600)


with sync_playwright() as p:
    browser = launch(p)

    # ==================================================================
    # 1~2. 버전 · 코드
    # ==================================================================
    c0 = new_ctx(browser)
    p0 = c0.new_page()
    sw = p0.request.get(URL + "sw.js").text()
    app_js = p0.request.get(URL + "app.js").text()
    check("sw.js 캐시 twolog-v72", 'const VERSION = "twolog-v72"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v72", 'var APP_VERSION = "v72"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("색을 깎던 deepenForLight 가 사라짐", "deepenForLight" not in app_js)
    check("tabPaint 이 채운 바탕을 원색 그대로 (dark ? brightenForDark(raw) : raw)",
          "var main = raw ? (dark ? brightenForDark(raw) : raw) : base;" in app_js)
    check("글씨만 읽히게 보정하는 tintForLight · fillInk 가 있음",
          "function tintForLight(" in app_js and "function fillInk(" in app_js)
    check("사진첩 위 여백 상수 PHOTO_TOP_GAP", "PHOTO_TOP_GAP = 32" in app_js)
    p0.close()
    c0.close()

    # ==================================================================
    # 3~7. 라이트 / 다크
    # ==================================================================
    for mode in ("light", "dark"):
        sfx = "" if mode == "light" else " (다크)"
        errs = []
        ctx = new_ctx(browser, color_scheme=mode)
        pg = ctx.new_page()
        watch(pg, errs)
        stub_route(pg)
        pg.goto(URL + "?demo=1", wait_until="networkidle")
        pg.wait_for_timeout(1400)
        pg.evaluate("(m) => window.__app.setMode(m)", mode)
        pg.wait_for_timeout(250)

        # 설정 맨 위 버전
        pg.evaluate("() => window.__app.go('set')")
        pg.wait_for_timeout(350)
        ver = pg.evaluate("() => (document.querySelector('#s-set .app-ver') || {}).textContent || ''")
        check("설정 맨 위 「버전 v72」" + sfx, ver.strip() == "버전 v72", ver)

        open_theme(pg)
        pick(pg, LEMON)
        pv = pg.evaluate(PREVIEW_JS)
        bg = PAGE_BG[mode]
        # 다크에서는 얇은 테두리를 두르지 않아도 바탕과 구분됩니다 (라이트만 테두리)
        want_ring = (mode == "light")

        # ---------- 3. 레몬(#EFD353)이 «그대로» 칠해지는지 ----------
        check("미리 보기 선택 칩 바탕 = #EFD353 그대로" + sfx, pv["chipBg"] == LEMON_RGB, pv["chipBg"])
        check("선택 칩 글씨는 검정 (밝은 바탕 자동 대비)" + sfx, pv["chipInk"] == INK, pv["chipInk"])
        check("추가하기 버튼 바탕 = #EFD353 그대로 · 글씨 검정" + sfx,
              pv["btnBg"] == LEMON_RGB and pv["btnInk"] == INK, (pv["btnBg"], pv["btnInk"]))
        check("화면 모드 «라이트» 칸 바탕 = #EFD353 그대로 · 글씨 검정" + sfx,
              pv["segBg"] == LEMON_RGB and pv["segInk"] == INK, (pv["segBg"], pv["segInk"]))
        check("아주 연한 색 — 선택 칩에 얇은 테두리 1px rgba(0,0,0,.12)" + sfx,
              (pv["chipBorderW"] in ("0.5px", "1px") and "0, 0, 0, 0.12" in pv["chipBorderC"])
              if want_ring else pv["chipBorderW"] in ("0px", "0.5px", "1px"),
              (pv["chipBorderW"], pv["chipBorderC"]))
        check("추가하기 버튼·화면 모드 칸에도 같은 얇은 테두리" + sfx,
              ("0, 0, 0, 0.12" in pv["btnShadow"] and "0, 0, 0, 0.12" in pv["segShadow"])
              if want_ring else True,
              (pv["btnShadow"], pv["segShadow"]))
        check("「새 리스트」 카드는 테두리 0px 그대로" + sfx, pv["cardBorder"] == "0px", pv["cardBorder"])

        card_ink = rgb_of(pv["cardInk"])
        check("새 리스트 글씨는 바탕에서 읽히는 포인트 톤" + sfx,
              card_ink is not None and contrast(card_ink, bg) >= 2.4,
              (pv["cardInk"], contrast(card_ink, bg) if card_ink else None))
        tab_ink = rgb_of(pv["tabInk"])
        check("하단 탭 활성 아이콘·글씨도 읽히는 톤 (2.4:1 이상)" + sfx,
              tab_ink is not None and contrast(tab_ink, bg) >= 2.4,
              (pv["tabInk"], contrast(tab_ink, bg) if tab_ink else None))

        # 예전처럼 칙칙한 황토색으로 깎이지 않았는지 — 노랑기가 살아 있는지
        if mode == "light":
            r, g, b = tab_ink
            check("탭 글씨가 «노란 기운»을 유지 (예전 황토색처럼 어둡지 않음)",
                  r >= 150 and r - b >= 100 and r > g > b, tab_ink)
            check("--accent 는 글씨용 보정 톤 · --fill 은 원색 그대로",
                  pv["accent"].upper() != LEMON and pv["fill"].upper() == LEMON,
                  (pv["accent"], pv["fill"]))
        else:
            check("다크에서도 채운 자리는 밝은 톤 + 검정 글씨" + sfx,
                  lum_of(rgb_of(pv["chipBg"])) > 0.5 and pv["chipInk"] == INK,
                  (pv["chipBg"], pv["chipInk"]))

        check("포인트 색 하나 — --fill · --chip-on 이 고른 색 그대로" + sfx,
              pv["fill"].upper() == LEMON and pv["chipOn"].upper() == LEMON,
              (pv["fill"], pv["chipOn"]))
        check("팔레트 아래 «#EFD353» 표시" + sfx, pv["cur"].strip() == LEMON, pv["cur"])

        # ---------- 4. 앱 화면(노트)도 원색 그대로 ----------
        pg.evaluate("() => document.querySelector('#sheet [data-close]').click()")
        pg.wait_for_timeout(450)
        pg.evaluate("() => window.__app.go('diary')")
        pg.wait_for_timeout(600)
        note = pg.evaluate("""() => {
          const cs = e => e ? getComputedStyle(e) : null;
          const chip = document.querySelector('#s-diary .lchip.active, #s-diary .segs .seg-btn.active');
          const card = document.querySelector('#s-diary .ncard.new');
          const tab = document.querySelector('#tabbar .tab.active');
          const g = k => getComputedStyle(document.documentElement).getPropertyValue(k).trim();
          return {
            chipText: chip ? chip.textContent.trim() : '',
            chipBg: chip ? cs(chip).backgroundColor : '',
            chipInk: chip ? cs(chip).color : '',
            chipShadow: chip ? cs(chip).boxShadow : '',
            cardBg: card ? cs(card).backgroundColor : '',
            cardInk: card ? cs(card).color : '',
            cardBorder: card ? cs(card).borderTopWidth : '',
            tabInk: tab ? cs(tab).color : '',
            tabIc: tab ? cs(tab.querySelector('.ic')).color : '',
            btn: g('--btn'), point: g('--point'), btnInk: g('--btn-text'), pointInk: g('--point-ink')
          };
        }""")
        check("노트 선택 칩(메모) 바탕 = #EFD353 그대로 · 글씨 검정" + sfx,
              note["chipBg"] == LEMON_RGB and note["chipInk"] == INK,
              (note["chipText"], note["chipBg"], note["chipInk"]))
        check("노트 선택 칩에도 얇은 테두리" + sfx,
              ("0, 0, 0, 0.12" in note["chipShadow"]) if want_ring else True, note["chipShadow"])
        check("앱 화면 주요 버튼(--btn·--point)도 고른 색 그대로 · 글씨 검정" + sfx,
              note["btn"].upper() == LEMON and note["point"].upper() == LEMON
              and note["btnInk"].upper() == "#111111" and note["pointInk"].upper() == "#111111",
              (note["btn"], note["point"], note["btnInk"], note["pointInk"]))
        check("새 리스트 카드 — 테두리 0px 유지 · 글씨는 읽히는 톤" + sfx,
              note["cardBorder"] == "0px"
              and (rgb_of(note["cardInk"]) and contrast(rgb_of(note["cardInk"]), bg) >= 2.4),
              (note["cardBorder"], note["cardInk"]))
        check("하단 탭 활성 아이콘·글씨가 같은 톤" + sfx,
              note["tabInk"] == note["tabIc"]
              and (rgb_of(note["tabIc"]) and contrast(rgb_of(note["tabIc"]), bg) >= 2.4),
              (note["tabInk"], note["tabIc"]))

        # ---------- 5. 연한 파스텔도 원색 그대로 + 테두리 ----------
        open_theme(pg)
        pick(pg, PASTEL)
        pv2 = pg.evaluate(PREVIEW_JS)
        check("파스텔 #F2CFC9 도 칩·버튼 바탕이 원색 그대로" + sfx,
              pv2["chipBg"] == rgb(PASTEL) and pv2["btnBg"] == rgb(PASTEL),
              (pv2["chipBg"], pv2["btnBg"]))
        check("파스텔 칩 글씨 = 검정 · 테두리 1px" + sfx,
              pv2["chipInk"] == INK and (("0, 0, 0, 0.12" in pv2["chipBorderC"]) if want_ring else True),
              (pv2["chipInk"], pv2["chipBorderC"]))
        if mode == "light":
            check("파스텔도 팔레트 표시는 고른 원색 그대로", pv2["cur"].strip() == PASTEL, pv2["cur"])

        # 스크린샷 (라이트 · 레몬)
        if mode == "light":
            pick(pg, LEMON)
            pg.wait_for_timeout(2600)          # 안내 토스트가 사라진 뒤
            pg.screenshot(path=os.path.join(SHOT, "v72-theme-yellow.png"))

        check("콘솔/페이지 오류 없음" + sfx, len(errs) == 0, errs[:4])
        ctx.close()

    # ==================================================================
    # 7. 사진첩 진입 — 위 여백 «한 칸 위로» (라이트)
    # ==================================================================
    errs = []
    ctx = new_ctx(browser, color_scheme="light")
    pg = ctx.new_page()
    watch(pg, errs)
    stub_route(pg)
    pg.goto(URL + "?demo=1", wait_until="networkidle")
    pg.wait_for_timeout(1400)
    pg.evaluate("() => window.__app.setMode('light')")
    pg.evaluate("() => window.__app.go('photo')")
    pg.wait_for_timeout(1500)
    ph = pg.evaluate(PHOTO_JS)
    check("사진첩 진입 — 아이콘 줄 아래 위 여백이 25~50px (한 칸 위로)",
          ph["gapTop"] is not None and 25 <= ph["gapTop"] <= 50, ph)
    check("위 여백 값 data-ptop = 32", ph["ptop"] == "32", ph["ptop"])
    check("첫 날짜가 아이콘 줄 아래에서 시작 (잘린 사진 없음)", ph["paintedAbove"] == 0, ph)
    check("아래 여백 20px 이상", ph["bottomGap"] is not None and ph["bottomGap"] >= 20, ph)
    check("예전의 큰 위 여백(100px 이상)이 아님",
          ph["gapTop"] is not None and ph["gapTop"] < 100, ph["gapTop"])
    pg.screenshot(path=os.path.join(SHOT, "v72-photo-entry.png"))

    # ---------- 긴 목록 — 이전 날짜는 숨김 → 스크롤하면 드러남 ----------
    pg.evaluate("() => window.__app.go('home')")
    pg.wait_for_timeout(300)
    pg.evaluate("""() => {
      const S = window.__app.state;
      const d = n => { const t = new Date(); t.setDate(t.getDate() - n); return t.toISOString().slice(0, 10); };
      for (let n = 40; n <= 80; n += 8) {
        S.photos.push({ id: 'extra' + n, date: d(n), album: '지난 기록', title: '지난 사진', art: 0 });
      }
      window.__app.go('photo');
    }""")
    pg.wait_for_timeout(1600)
    ph2 = pg.evaluate(PHOTO_JS)
    check("긴 목록에서도 위 여백 25~50px", ph2["gapTop"] is not None and 25 <= ph2["gapTop"] <= 50, ph2)
    check("긴 목록 — 위쪽 이전 날짜는 숨김(잘린 조각 없음)",
          ph2["hid"] >= 1 and ph2["paintedAbove"] == 0, ph2)
    check("긴 목록 — 아래 여백 20px 이상", ph2["bottomGap"] is not None and ph2["bottomGap"] >= 20, ph2)

    # 위로 스크롤하면 이전 날짜가 드러남 (숨김 유지 동작은 그대로)
    pg.evaluate("() => { const s = document.getElementById('screens'); s.scrollTop -= 420; }")
    pg.wait_for_timeout(900)
    ph3 = pg.evaluate(PHOTO_JS)
    check("위로 스크롤하면 이전 날짜가 드러남", ph3["hid"] == 0, ph3)
    check("드러난 뒤에도 날짜가 잘리지 않고 이어짐", ph3["vis"] == ph3["days"], (ph3["vis"], ph3["days"]))

    check("사진첩 콘솔 오류 없음", len(errs) == 0, errs[:4])
    ctx.close()
    browser.close()

print("")
if fails:
    print("실패 %d건:" % len(fails))
    for f in fails:
        print(" - " + f)
    sys.exit(1)
print("v72 전 항목 PASS")
