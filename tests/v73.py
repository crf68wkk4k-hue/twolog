"""투로그 v73 확인 — 사진첩 상단 아이콘 줄 «한 칸 아래로» · 포인트 색 테두리 «전부» 없앰

    python3 tests/v73.py

1) 버전 — sw.js «twolog-v73» · app.js APP_VERSION "v73" · 설정 맨 위 「버전 v73」
2) 코드 — v72 가 붙이던 겉 테두리 코드가 사라졌는지
   · app.js 에 'inset 0 0 0 0.5px'(연한 색 인라인 테두리) 없음 · '--fill-edge' 를 «넣는» 코드 없음
   · styles.css 에 'box-shadow:var(--fill-edge' 도, '.tp-chip.on{border-width' 도 없음
3) 사진첩 머리줄 — 아이콘 줄(🔍 📅 +)이 v72(12px)보다 16~24px 아래(≈32px)에서 시작
   · 머리줄 높이 76 → 96px · 아이콘 아래 흰 여백은 그대로(24px)
   · 사진(첫 날짜)이 시작하는 자리는 v72 와 같음 (≈107px, 100~114) — 잘린 사진 0
   · 아이콘 줄 아래 위 여백 data-ptop = 12 · 아래 여백 20px 이상 · scroll-padding 96px
4) 사진 검색 모드 — 검색창이 아이콘 줄과 같은 높이(30px)에서 시작, 취소하면 아이콘 줄 복귀
5) 테두리 없음(라이트 · 레몬 #EFD353)
   · 테마 관리 미리 보기: 메모 칩 · 추가하기 버튼 · 화면 모드 「라이트」 칸 모두 box-shadow none
   · 앱: 노트 선택 칩 · 새 리스트 카드 · 새 다이어리(인라인) · 사진 추가 시트 버튼 ·
     일정 시트 저장하기(인라인) · 화면 잠금 토글 — box-shadow none · 테두리 색 투명/0
6) 테두리 없음(연한 파스텔 #F2CFC9 · 다크 포함)
7) 팔레트 동그라미는 그대로 — 연한 색 스와치 0.5px 구분선 · 고른 색 2.5px 선택 링
8) 스크린샷 → downloads/twolog-screens/v73-photo-header.png · v73-theme-yellow.png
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
PASTEL = "#F2CFC9"
INK = "rgb(17, 17, 17)"


def rgb(hexs):
    h = hexs.lstrip("#")
    return "rgb(%d, %d, %d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


PHOTO_JS = """() => {
  const scr = document.getElementById('screens');
  const sec = document.getElementById('s-photo');
  const hdr = sec.querySelector('.hdr');
  const hb = hdr.getBoundingClientRect();
  const icons = [...hdr.querySelectorAll('.hdr-acts .round-btn')].map(b => {
    const r = b.getBoundingClientRect();
    return {top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height)};
  });
  const days = [...sec.querySelectorAll('.pday')];
  const vis = days.filter(d => getComputedStyle(d).visibility !== 'hidden');
  const hid = days.filter(d => getComputedStyle(d).visibility === 'hidden');
  const first = vis[0] || null;
  const last = days[days.length - 1];
  return {
    pfit: sec.getAttribute('data-pfit'), ptop: sec.getAttribute('data-ptop'),
    days: days.length, vis: vis.length, hid: hid.length,
    hdrTop: Math.round(hb.top), hdrBottom: Math.round(hb.bottom), hdrH: Math.round(hb.height),
    iconTop: icons.length ? Math.min(...icons.map(i => i.top)) : null,
    iconBottom: icons.length ? Math.max(...icons.map(i => i.bottom)) : null,
    icons: icons,
    gapTop: first ? Math.round(first.getBoundingClientRect().top - hb.bottom) : null,
    firstTop: first ? Math.round(first.getBoundingClientRect().top) : null,
    firstIconGap: first ? Math.round(first.getBoundingClientRect().top - Math.max(...icons.map(i => i.bottom))) : null,
    firstLbl: first ? first.querySelector('.pday-hd').textContent.trim() : '',
    bottomGap: last ? Math.round(document.getElementById('tabbar').getBoundingClientRect().top
                                - last.getBoundingClientRect().bottom) : null,
    paintedAbove: days.filter(d => getComputedStyle(d).visibility !== 'hidden'
                                   && d.getBoundingClientRect().top < hb.bottom).length,
    snapPad: getComputedStyle(scr).scrollPaddingTop,
    scrollTop: Math.round(scr.scrollTop)
  };
}"""

SEARCH_JS = """() => {
  const sec = document.getElementById('s-photo');
  const hdr = sec.querySelector('.hdr');
  const hb = hdr.getBoundingClientRect();
  const psb = sec.querySelector('.psb');
  const r = psb ? psb.getBoundingClientRect() : null;
  return {
    cls: hdr.className, pad: getComputedStyle(hdr).paddingTop,
    hdrTop: Math.round(hb.top), hdrBottom: Math.round(hb.bottom), hdrH: Math.round(hb.height),
    psbTop: r ? Math.round(r.top) : null, psbBottom: r ? Math.round(r.bottom) : null,
    focused: !!document.activeElement && document.activeElement.classList.contains('psb-in'),
    days: sec.querySelectorAll('.pday').length
  };
}"""

PREVIEW_JS = """() => {
  const sh = document.getElementById('sheet');
  const pv = sh.querySelector('.tm-prev');
  const cs = e => e ? getComputedStyle(e) : null;
  const chip = pv.querySelector('.tp-chip.on');
  const card = pv.querySelector('.tp-card');
  const btn = pv.querySelector('.tp-btn');
  const seg = sh.querySelector('.seg .seg-btn.active');
  const sel = sh.querySelector('.tm-acc-pal .tm-sw.sel');
  const lt = sh.querySelector('.tm-acc-pal .tm-sw.tm-lt');
  const g = k => getComputedStyle(document.documentElement).getPropertyValue(k).trim();
  return {
    chipBg: cs(chip).backgroundColor, chipInk: cs(chip).color,
    chipW: cs(chip).borderTopWidth, chipC: cs(chip).borderTopColor, chipShadow: cs(chip).boxShadow,
    btnBg: cs(btn).backgroundColor, btnInk: cs(btn).color, btnShadow: cs(btn).boxShadow,
    btnBorderW: cs(btn).borderTopWidth,
    cardBg: cs(card).backgroundColor, cardBorder: cs(card).borderTopWidth, cardShadow: cs(card).boxShadow,
    segBg: seg ? cs(seg).backgroundColor : '', segInk: seg ? cs(seg).color : '',
    segShadow: seg ? cs(seg).boxShadow : '', segW: seg ? cs(seg).borderTopWidth : '',
    fillEdge: g('--fill-edge'), fill: g('--fill'), chipOn: g('--chip-on'),
    selRing: sel ? cs(sel).boxShadow : '', ltRing: lt ? cs(lt).boxShadow : '',
    cur: (sh.querySelector('.tm-cur') || {}).textContent || ''
  };
}"""

APP_JS = """() => {
  const cs = e => e ? getComputedStyle(e) : null;
  const out = {};
  const put = (k, el) => {
    if (!el) { out[k] = null; return; }
    const s = cs(el);
    out[k] = {shadow: s.boxShadow, bw: s.borderTopWidth, bc: s.borderTopColor,
              bg: s.backgroundColor, ink: s.color};
  };
  put('noteChip', document.querySelector('#s-diary .lchip.active, #s-diary .segs .seg-btn.active'));
  put('newCard', document.querySelector('#s-diary .ncard.new'));
  put('newDiary', document.querySelector('#s-diary .d41-new, #s-diary .dn-empty, #s-diary .d41-empty'));
  put('seg', document.querySelector('#s-diary .segs .seg-btn.active'));
  put('tab', document.querySelector('#tabbar .tab.active'));
  return out;
}"""


def no_edge(v):
    """겉 테두리 없음 — 그림자 none 이고, 테두리는 0 이거나 투명."""
    if not v:
        return False
    shadow = (v.get("shadow") or "none").replace("inset ", "")
    w = float((v.get("bw") or "0px").replace("px", ""))
    c = (v.get("bc") or "").replace(" ", "")
    transparent = c in ("rgba(0,0,0,0)", "transparent") or c == v.get("bg", "").replace(" ", "")
    return shadow == "none" and (w == 0 or transparent)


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
    css = p0.request.get(URL + "styles.css").text()
    check("sw.js 캐시 twolog-v73", 'const VERSION = "twolog-v73"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v73", 'var APP_VERSION = "v73"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("연한 색 인라인 테두리(inset 0 0 0 0.5px)가 app.js 에 없음",
          "inset 0 0 0 0.5px" not in app_js)
    check("app.js 가 --fill-edge 를 «넣지» 않음",
          'setProperty("--fill-edge"' not in app_js)
    check("styles.css 에 box-shadow:var(--fill-edge 없음",
          "box-shadow:var(--fill-edge" not in css)
    check("styles.css 의 .tp-chip.on{border-width 강제 없음",
          ".tp-chip.on{border-width" not in css)
    check("사진첩 머리줄 96px · 위 여백 30px",
          re.search(r"#s-photo \.hdr\.hdr-min:not\(\.hdr-cal\)\{height:96px; padding:30px 20px 24px\}", css) is not None)
    check("사진첩 위 여백 상수 PHOTO_TOP_GAP = 12", "PHOTO_TOP_GAP = 12" in app_js)
    p0.close()
    c0.close()

    # ==================================================================
    # 3. 사진첩 머리줄 — 아이콘 줄 한 칸(20px) 아래로 · 사진 자리는 그대로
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
    check("설정 맨 위 「버전 v73」",
          pg.evaluate("() => { window.__app.go('set'); return (document.querySelector('#s-set .app-ver') || {}).textContent || ''; }").strip() == "버전 v73")
    pg.evaluate("() => window.__app.go('photo')")
    pg.wait_for_timeout(800)
    check("사진첩 머리줄 높이 96px (v72 76px)", ph["hdrH"] == 96, ph["hdrH"])
    check("아이콘 줄이 v72(12px)보다 16~24px 아래 (지금 %spx)" % ph["iconTop"],
          ph["iconTop"] is not None and 28 <= ph["iconTop"] <= 36, ph["iconTop"])
    check("아이콘 아래 흰 여백 20px 이상 (머리줄 끝 96px)",
          ph["hdrBottom"] - ph["iconBottom"] >= 20, (ph["iconBottom"], ph["hdrBottom"]))
    check("사진(첫 날짜)이 시작하는 자리는 v72 그대로 (100~114px)",
          ph["firstTop"] is not None and 100 <= ph["firstTop"] <= 114, ph["firstTop"])
    check("아이콘 줄 아래 위 여백 data-ptop = 12", ph["ptop"] == "12", ph["ptop"])
    check("첫 날짜가 아이콘 줄 아래에서 시작 (잘린 사진 없음)", ph["paintedAbove"] == 0, ph)
    check("위로 스크롤해도 가려지는 띠 높이 = 96px (scroll-padding)",
          ph["snapPad"] == "96px", ph["snapPad"])
    check("아래 여백 20px 이상", ph["bottomGap"] is not None and ph["bottomGap"] >= 20, ph["bottomGap"])

    # ---------- 4. 사진 검색 모드 — 같은 높이에서 검색창 ----------
    pg.evaluate("() => document.querySelector('#s-photo .hdr .photo-search').click()")
    pg.wait_for_timeout(800)
    sr = pg.evaluate(SEARCH_JS)
    check("검색 모드 — 머리줄 위 여백 30px", sr["pad"] == "30px", sr["pad"])
    check("검색 모드 — 검색창이 아이콘 줄과 같은 높이(28~36px)에서 시작",
          sr["psbTop"] is not None and 28 <= sr["psbTop"] <= 36, sr["psbTop"])
    check("검색 모드 — 검색창 높이 40px (아이콘 줄 38px 와 나란히)",
          sr["psbBottom"] - sr["psbTop"] == 40, (sr["psbTop"], sr["psbBottom"]))
    check("검색 모드 — 입력칸에 커서", sr["focused"] is True, sr["focused"])
    pg.screenshot(path=os.path.join(SHOT, "v73-photo-search.png"))
    pg.evaluate("() => document.querySelector('#s-photo .hdr .psb-cancel').click()")
    pg.wait_for_timeout(800)
    ph2 = pg.evaluate(PHOTO_JS)
    check("검색 취소하면 아이콘 줄이 같은 자리로 돌아옴", ph2["iconTop"] == ph["iconTop"], (ph2["iconTop"], ph["iconTop"]))

    # ---------- 긴 목록 — 이전 날짜 숨김 → 올리면 드러남 ----------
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
    ph3 = pg.evaluate(PHOTO_JS)
    check("긴 목록 — 아이콘 줄 아래 위 여백 8~20px", ph3["gapTop"] is not None and 8 <= ph3["gapTop"] <= 20, ph3["gapTop"])
    check("긴 목록 — 위쪽 이전 날짜는 숨김(잘린 조각 없음)",
          ph3["hid"] >= 1 and ph3["paintedAbove"] == 0, ph3)
    check("긴 목록 — 아래 여백 20px 이상", ph3["bottomGap"] is not None and ph3["bottomGap"] >= 20, ph3["bottomGap"])
    pg.evaluate("() => { const s = document.getElementById('screens'); s.scrollTop -= 420; }")
    pg.wait_for_timeout(900)
    ph4 = pg.evaluate(PHOTO_JS)
    check("위로 스크롤하면 이전 날짜가 드러남", ph4["hid"] == 0, ph4["hid"])
    check("드러난 뒤에도 날짜가 잘리지 않고 이어짐", ph4["vis"] == ph4["days"], (ph4["vis"], ph4["days"]))

    # 스크린샷 (기본 화면)
    pg.evaluate("() => window.__app.go('home')")
    pg.wait_for_timeout(200)
    pg.evaluate("() => window.__app.go('photo')")
    pg.wait_for_timeout(1500)
    pg.screenshot(path=os.path.join(SHOT, "v73-photo-header.png"))
    check("사진첩 콘솔 오류 없음", len(errs) == 0, errs[:4])
    ctx.close()

    # ==================================================================
    # 5~6. 테두리 없음 — 라이트/다크 · 레몬/파스텔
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

        for color in (LEMON, PASTEL):
            csuf = sfx + (" · 레몬" if color == LEMON else " · 파스텔")
            open_theme(pg)
            pick(pg, color)
            pv = pg.evaluate(PREVIEW_JS)
            check("--fill-edge 가 비어 있음" + csuf, pv["fillEdge"] == "", pv["fillEdge"])
            check("미리 보기 「메모」 칩 — box-shadow none" + csuf, pv["chipShadow"] == "none", pv["chipShadow"])
            check("미리 보기 「메모」 칩 — 테두리 투명/0" + csuf,
                  float(pv["chipW"].replace("px", "")) == 0 or pv["chipC"].replace(" ", "") in ("rgba(0,0,0,0)", "transparent"),
                  (pv["chipW"], pv["chipC"]))
            check("미리 보기 「추가하기」 버튼 — box-shadow none · 테두리 0" + csuf,
                  pv["btnShadow"] == "none" and float(pv["btnBorderW"].replace("px", "")) == 0,
                  (pv["btnShadow"], pv["btnBorderW"]))
            check("화면 모드 활성 칸 — box-shadow none" + csuf, pv["segShadow"] == "none", pv["segShadow"])
            check("미리 보기 「새 리스트」 카드 — 테두리 0px · 그림자 none" + csuf,
                  float(pv["cardBorder"].replace("px", "")) == 0 and pv["cardShadow"] == "none",
                  (pv["cardBorder"], pv["cardShadow"]))
            check("칩 바탕은 고른 색 그대로 · 글씨는 밝기에 맞춤" + csuf,
                  pv["chipBg"] == (LEMON_RGB if color == LEMON else rgb(PASTEL)),
                  pv["chipBg"])
            if color == LEMON and mode == "light":
                check("레몬 칩 글씨 = 검정", pv["chipInk"] == INK, pv["chipInk"])
            # 팔레트 동그라미는 그대로 — 연한 스와치 구분선 · 고른 색 선택 링
            if mode == "light" and color == LEMON:
                check("팔레트 연한 스와치 구분선(0.5px)은 유지",
                      "0.5px" in pv["ltRing"] or "inset" in pv["ltRing"], pv["ltRing"])
                check("팔레트 고른 동그라미 선택 링(2.5px / 2px)은 유지",
                      "2.5px" in pv["selRing"] and "2px" in pv["selRing"], pv["selRing"])
            pg.evaluate("() => document.querySelector('#sheet [data-close]').click()")
            pg.wait_for_timeout(450)

        # ---------- 앱 화면 — 노트 칩 · 새 리스트 · 새 다이어리 ----------
        pick_color = LEMON
        open_theme(pg)
        pick(pg, pick_color)
        pg.evaluate("() => document.querySelector('#sheet [data-close]').click()")
        pg.wait_for_timeout(450)
        pg.evaluate("() => window.__app.go('diary')")
        pg.wait_for_timeout(900)
        ap = pg.evaluate(APP_JS)
        check("노트 선택 칩 — 테두리·그림자 없음" + sfx, no_edge(ap["noteChip"]), ap["noteChip"])
        check("새 리스트 카드 — 테두리 0 · 그림자 none" + sfx,
              ap["newCard"] and float(ap["newCard"]["bw"].replace("px", "")) == 0
              and ap["newCard"]["shadow"] == "none", ap["newCard"])
        if ap["newDiary"]:
            check("「새 다이어리」 인라인 버튼 — 그림자 none" + sfx,
                  ap["newDiary"]["shadow"] == "none", ap["newDiary"])
        check("노트 속지 탭(.seg-btn.active) — 그림자 none" + sfx,
              (ap["seg"] is None) or ap["seg"]["shadow"] == "none", ap["seg"])

        # ---------- 일정 시트 저장하기(인라인 배경) ----------
        pg.evaluate("() => window.__app.go('cal')")
        pg.wait_for_timeout(700)
        pg.evaluate("""() => { const b = document.querySelector('#s-cal [data-act="addEvent"]'); if (b) b.click(); }""")
        pg.wait_for_timeout(700)
        ev = pg.evaluate("""() => {
          const b = document.querySelector('#sheet .ev-save');
          if (!b) return null;
          const s = getComputedStyle(b);
          return {shadow: s.boxShadow, bw: s.borderTopWidth, bg: s.backgroundColor, ink: s.color};
        }""")
        check("일정 시트 「추가하기」 — 그림자 none (연한 색 인라인 테두리 없음)" + sfx,
              ev is not None and ev["shadow"] == "none", ev)
        wh = pg.evaluate("""() => {
          const a = document.querySelector('#sheet .wopt.active');
          const n = document.querySelector('#sheet .wopt:not(.active)');
          const st = e => { const s = getComputedStyle(e); return {t: e.textContent.trim(), bw: s.borderTopWidth,
            bc: s.borderTopColor, bg: s.backgroundColor, shadow: s.boxShadow}; };
          return {on: a ? st(a) : null, off: n ? st(n) : null};
        }""")
        check("일정 시트 「함께/소영/준영」 선택 칩 — 포인트 색 테두리 없음" + sfx,
              wh["on"] is not None and wh["on"]["shadow"] == "none"
              and wh["on"]["bc"].replace(" ", "") in ("rgba(0,0,0,0)", "transparent"), wh["on"])
        check("일정 시트 선택 칩은 바탕색으로만 구분(투명 테두리)" + sfx,
              wh["on"] is not None and wh["on"]["bg"] != (wh["off"] or {}).get("bg"),
              (wh["on"] or {}).get("bg"))
        pg.evaluate("() => document.querySelector('#sheet [data-close]').click()")
        pg.wait_for_timeout(450)

        # ---------- 속지 카드(카테고리 관리) — 고른 속지에 테두리 없음 ----------
        pg.evaluate("() => window.__app.go('diary')")
        pg.wait_for_timeout(600)
        pg.evaluate("() => { const b = [...document.querySelectorAll('#s-diary [data-act]')].find(e => e.dataset.act === 'newList'); if (b) b.click(); }")
        pg.wait_for_timeout(800)
        kd = pg.evaluate("""() => {
          const a = document.querySelector('#sheet .nk-card.active');
          const n = document.querySelector('#sheet .nk-card:not(.active)');
          const st = e => { const s = getComputedStyle(e); return {bw: s.borderTopWidth, bc: s.borderTopColor,
            bg: s.backgroundColor, shadow: s.boxShadow}; };
          return {on: a ? st(a) : null, off: n ? st(n) : null, n: document.querySelectorAll('#sheet .nk-card').length};
        }""")
        check("속지 카드 — 고른 칸에 포인트 색 테두리 없음" + sfx,
              kd["on"] is None or (kd["on"]["shadow"] == "none"
                                   and kd["on"]["bc"].replace(" ", "") in ("rgba(0,0,0,0)", "transparent")), kd["on"])
        pg.evaluate("() => document.querySelector('#sheet [data-close]').click()")
        pg.wait_for_timeout(450)

        # ---------- 사진 추가 시트 저장하기 ----------
        pg.evaluate("() => window.__app.go('photo')")
        pg.wait_for_timeout(900)
        pg.evaluate("""() => { const b = document.querySelector('#s-photo .hdr [data-act="addPhoto"]'); if (b) b.click(); }""")
        pg.wait_for_timeout(900)
        ps = pg.evaluate("""() => {
          const b = document.querySelector('#sheet .btn-primary');
          if (!b) return null;
          const s = getComputedStyle(b);
          return {shadow: s.boxShadow, bw: s.borderTopWidth, bg: s.backgroundColor};
        }""")
        check("사진 추가 시트 버튼 — 그림자 none · 테두리 0" + sfx,
              ps is not None and ps["shadow"] == "none" and float(ps["bw"].replace("px", "")) == 0, ps)
        pg.evaluate("() => document.querySelector('#sheet [data-close]').click()")
        pg.wait_for_timeout(450)

        # ---------- 화면 잠금 토글 ----------
        pg.evaluate("() => window.__app.go('set')")
        pg.wait_for_timeout(400)
        pg.evaluate("""() => { const b = document.querySelector('[data-act="lockArchiveSheet"]'); if (b) b.click(); }""")
        pg.wait_for_timeout(700)
        tg = pg.evaluate("""() => {
          const t = document.querySelector('#sheet .lock-row .tgl') || document.querySelector('#sheet .tgl');
          if (!t) return null;
          t.classList.add('on');
          const s = getComputedStyle(t);
          const i = getComputedStyle(t.querySelector('i'));
          return {shadow: s.boxShadow, bw: s.borderTopWidth, bg: s.backgroundColor, knob: i.boxShadow};
        }""")
        check("화면 잠금 토글(ON) — 그림자 none · 테두리 0" + sfx,
              tg is not None and tg["shadow"] == "none" and float(tg["bw"].replace("px", "")) == 0, tg)
        pg.evaluate("() => document.querySelector('#sheet [data-close]').click()")
        pg.wait_for_timeout(400)

        check("테두리 확인 중 콘솔 오류 없음" + sfx, len(errs) == 0, errs[:4])
        ctx.close()

    # ==================================================================
    # 8. 스크린샷 — 레몬 테마 관리
    # ==================================================================
    errs = []
    ctx = new_ctx(browser, color_scheme="light")
    pg = ctx.new_page()
    watch(pg, errs)
    stub_route(pg)
    pg.goto(URL + "?demo=1", wait_until="networkidle")
    pg.wait_for_timeout(1400)
    pg.evaluate("() => window.__app.setMode('light')")
    open_theme(pg)
    pick(pg, LEMON)
    pg.wait_for_timeout(2600)
    pg.screenshot(path=os.path.join(SHOT, "v73-theme-yellow.png"))
    check("테마 스크린샷 콘솔 오류 없음", len(errs) == 0, errs[:4])
    ctx.close()
    browser.close()

print("")
if fails:
    print("실패 %d건:" % len(fails))
    for f in fails:
        print(" - " + f)
    sys.exit(1)
print("v73 전 항목 PASS")
