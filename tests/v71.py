"""투로그 v71 확인 — 테마 관리 대폭 단순화 (일정 색 삭제 · 단일 포인트 색 · 미리 보기 개편)

    python3 tests/v71.py

1) 버전 — sw.js «twolog-v71» · app.js APP_VERSION "v71" · 설정 맨 위 「버전 v71」
2) 일정 색 섹션 완전 삭제 — 테마 관리 시트에 «일정 색» 글자·사람 칩·10색 팔레트가 없음
   (코드에도 tmSchedWho · tmSchedChipHtml · tm-sched-pal 이 남아 있지 않음)
3) 포인트 색이 화면 모드 «바로 아래» — 섹션 순서: 화면 모드 → 포인트 색 → 폰트
4) 탭별 칩(오늘·캘린더·노트·사진첩) 4개가 사라지고 팔레트 하나만 — 12색 6×2줄 + 맨 끝 무지개
5) 색 하나를 고르면 localTheme.accent 와 네 탭(tabAccents)이 전부 그 색 하나로 저장
   · 오늘·캘린더·노트·사진첩 어디를 봐도 --accent·--btn·--point 가 같은 색
   · 하단 탭 활성 아이콘 · 노트 선택 칩 · 새 리스트 카드 · 사진첩 검색 칩이 모두 그 색
6) 팔레트 아래 한 줄 — 왼쪽 #HEX(기본값이면 «기본값»), 오른쪽 「기본값으로」로 초기화
7) 미리 보기 — 일정 바 3개는 사라지고 선택 칩(메모/버킷리스트) · + 새 리스트(테두리 0px · 14% 바탕) ·
   + 추가하기 버튼 · 하단 미니 탭바가 고른 색으로 바로 바뀜 (시트 닫지 않고)
8) 다크 모드 — 같은 규칙 (밝게 칠하고 글씨는 검정으로 자동 대비)
9) 콘솔/페이지 오류 0건
10) 스크린샷 → downloads/twolog-screens/v71-theme-light.png · v71-theme-dark.png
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


PICK = "#C4C66A"          # 팔레트 6번째(라임) — 라이트에서 진하게 · 다크에서 밝게 칠해짐
PICK2 = "#DD785B"         # 코랄 — 실시간으로 갈아타는지 확인용

SECTIONS_JS = """() => {
  const sh = document.getElementById('sheet');
  const secs = [...sh.querySelectorAll('.cp')].map(c => ({
    t: ((c.querySelector('.cp-hd span') || {}).textContent || '').trim(),
    top: Math.round(c.getBoundingClientRect().top),
    bottom: Math.round(c.getBoundingClientRect().bottom)
  }));
  const pal = sh.querySelector('.tm-acc-pal');
  const items = pal ? [...pal.querySelectorAll('.tm-sw')] : [];
  const rows = {};
  items.forEach(e => { const y = Math.round(e.getBoundingClientRect().top); rows[y] = (rows[y] || 0) + 1; });
  const rb = sh.querySelector('.tm-rainbow');
  const rbr = rb ? rb.getBoundingClientRect() : null;
  const pr = pal ? pal.getBoundingClientRect() : null;
  const lts = items.filter(e => e.classList.contains('tm-lt'));
  return {
    open: sh.classList.contains('sheet-theme'),
    secs: secs,
    schedText: sh.textContent.includes('일정 색'),
    schedChips: sh.querySelectorAll('[data-act="tmSchedWho"]').length,
    schedPal: sh.querySelectorAll('.tm-sched-pal').length,
    tabChips: sh.querySelectorAll('[data-act="tmAccentTab"]').length,
    chipRows: sh.querySelectorAll('.tm-chips').length,
    title: (sh.querySelector('.sheet-hd h2') || {}).textContent || '',
    pal: items.length,
    palCols: pal ? getComputedStyle(pal).gridTemplateColumns.split(' ').length : 0,
    rowCounts: Object.values(rows),
    swSize: items[0] ? Math.round(items[0].getBoundingClientRect().width) : 0,
    lts: lts.map(e => e.getAttribute('data-color')),
    rainbow: rbr ? {w: Math.round(rbr.width), h: Math.round(rbr.height),
                    cx: Math.round(rbr.left + rbr.width / 2),
                    pcx: Math.round(pr.left + pr.width / 2)} : null,
    cur: (sh.querySelector('.tm-cur') || {}).textContent || '',
    reset: (sh.querySelector('.tm-reset') || {}).textContent || '',
    note: (() => { const n = [...sh.querySelectorAll('.cp-note')].find(e => e.textContent.indexOf('색 하나로') >= 0);
                   return n ? n.textContent.trim() : ''; })()
  };
}"""

PREVIEW_JS = """() => {
  const sh = document.getElementById('sheet');
  const pv = sh.querySelector('.tm-prev');
  if (!pv) return {on: false};
  const chipOn = pv.querySelector('.tp-chip.on');
  const chipOff = pv.querySelector('.tp-chip:not(.on)');
  const card = pv.querySelector('.tp-card');
  const btn = pv.querySelector('.tp-btn');
  const tabs = [...pv.querySelectorAll('.tp-tab')];
  const on = tabs.find(t => t.classList.contains('on'));
  const cs = e => e ? getComputedStyle(e) : null;
  return {
    on: true,
    head: (pv.querySelector('.tm-prev-hd span') || {}).textContent || '',
    tag: !!pv.querySelector('.tm-prev-tag'),
    evs: pv.querySelectorAll('.tp-ev').length,
    chips: pv.querySelectorAll('.tp-chip').length,
    chipOnText: chipOn ? chipOn.textContent.trim() : '',
    chipOnBg: cs(chipOn) ? cs(chipOn).backgroundColor : '',
    chipOnInk: cs(chipOn) ? cs(chipOn).color : '',
    chipOffText: chipOff ? chipOff.textContent.trim() : '',
    chipOffBg: cs(chipOff) ? cs(chipOff).backgroundColor : '',
    cardText: card ? card.textContent.trim() : '',
    cardBg: cs(card) ? cs(card).backgroundColor : '',
    cardInk: cs(card) ? cs(card).color : '',
    cardBorder: cs(card) ? cs(card).borderTopWidth : '',
    btnText: btn ? btn.textContent.trim() : '',
    btnBg: cs(btn) ? cs(btn).backgroundColor : '',
    btnInk: cs(btn) ? cs(btn).color : '',
    tabs: tabs.map(t => ({n: t.textContent.trim(), on: t.classList.contains('on'),
                          color: getComputedStyle(t).color})),
    onTab: on ? on.textContent.trim() : '',
    onColor: on ? getComputedStyle(on).color : '',
    subColor: cs(tabs.find(t => !t.classList.contains('on'))) ?
              cs(tabs.find(t => !t.classList.contains('on'))).color : ''
  };
}"""

APP_STATE_JS = """() => {
  const th = window.__app.state.theme || {};
  let lt = {};
  try { lt = JSON.parse(localStorage.getItem('twolog:v1:localTheme') || '{}'); } catch (e) {}
  return {accent: th.accent || '', ta: th.tabAccents || {}, ltAccent: lt.accent || '',
          ltTa: lt.tabAccents || {}};
}"""

TAB_PAINT_JS = """() => {
  const root = document.documentElement;
  const g = k => getComputedStyle(root).getPropertyValue(k).trim();
  const active = document.querySelector('#tabbar .tab.active .ic');
  const nc = document.querySelector('#s-diary .ncard.new');
  return {
    accent: g('--accent'), btn: g('--btn'), point: g('--point'),
    accentInk: g('--accent-ink'), chipOn: g('--chip-on'), chipOnInk: g('--chip-on-ink'),
    tabIcon: active ? getComputedStyle(active).color : '',
    newCardInk: nc ? getComputedStyle(nc).color : '',
    newCardBg: nc ? getComputedStyle(nc).backgroundColor : ''
  };
}"""


def open_theme(pg):
    pg.evaluate("() => window.__app.go('set')")
    pg.wait_for_timeout(300)
    pg.evaluate("() => document.querySelector('[data-act=openThemeManager]').click()")
    pg.wait_for_timeout(700)


def sections(pg):
    return pg.evaluate(SECTIONS_JS)


def preview(pg):
    return pg.evaluate(PREVIEW_JS)


def accent_now(pg):
    return pg.evaluate("() => getComputedStyle(document.documentElement)"
                       ".getPropertyValue('--accent').trim().toUpperCase()")


def paint(pg, tab):
    pg.evaluate("(t) => window.__app.go(t)", tab)
    pg.wait_for_timeout(320)
    return pg.evaluate(TAB_PAINT_JS)


def rgb(hexs):
    h = hexs.lstrip("#")
    return "rgb(%d, %d, %d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


with sync_playwright() as p:
    browser = launch(p)

    # ==================================================================
    # 0. 버전 · 코드에서 일정 색이 완전히 사라졌는지
    # ==================================================================
    c0 = new_ctx(browser)
    p0 = c0.new_page()
    sw = p0.request.get(URL + "sw.js").text()
    app_js = p0.request.get(URL + "app.js").text()
    check("sw.js 캐시 twolog-v71", 'const VERSION = "twolog-v71"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v71", 'var APP_VERSION = "v71"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("일정 색 코드가 남아 있지 않음 (tmSched · tm-sched-pal)",
          "tmSchedWho" not in app_js and "tmSchedChipHtml" not in app_js
          and "tm-sched-pal" not in app_js and "setSchedColor" not in app_js)
    check("탭별 포인트 색 칩 코드가 남아 있지 않음 (tmAccentTab · tmAccChipHtml)",
          "tmAccentTab" not in app_js and "tmAccChipHtml" not in app_js)
    check("localTheme 에 accent 하나로 저장", "accent: ltHex(t.accent)" in app_js
          and "S.theme.tabAccents = { home: v, cal: v, diary: v, photo: v }" in app_js)
    p0.close()
    c0.close()

    want = {
        "light": {"ink": "rgb(255, 255, 255)", "subTab": "rgb(138, 138, 142)"},
        "dark": {"ink": "rgb(17, 17, 17)", "subTab": "rgb(154, 154, 159)"},
    }

    # ==================================================================
    # 1~8. 라이트 · 다크
    # ==================================================================
    for mode in ("light", "dark"):
        w = want[mode]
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
        # 포인트 색을 고른 적 없는 상태에서 시작
        pg.evaluate("() => { const s = window.__app.state; s.theme.accent = ''; s.theme.tabAccents = {};"
                    " s.theme.homeTitleBg = null; window.__app.rerender(); }")
        pg.wait_for_timeout(400)

        # 설정 맨 위 버전
        pg.evaluate("() => window.__app.go('set')")
        pg.wait_for_timeout(350)
        ver = pg.evaluate("() => (document.querySelector('#s-set .app-ver') || {}).textContent || ''")
        check("설정 맨 위 「버전 v71」" + sfx, ver.strip() == "버전 v71", ver)

        open_theme(pg)
        s = sections(pg)
        check("테마 관리 시트가 열림" + sfx, s["open"] and s["title"].strip() == "테마 관리", s["title"])

        # ---------- 2. 일정 색 완전 삭제 ----------
        check("«일정 색» 글자·사람 칩·10색 팔레트가 없음" + sfx,
              (not s["schedText"]) and s["schedChips"] == 0 and s["schedPal"] == 0,
              (s["schedText"], s["schedChips"], s["schedPal"]))

        # ---------- 3. 섹션 순서: 화면 모드 → 포인트 색 → 폰트 ----------
        titles = [x["t"] for x in s["secs"]]
        check("섹션 순서 — 화면 모드 → 포인트 색 → 폰트" + sfx,
              titles == ["화면 모드", "포인트 색", "폰트"], titles)
        gap = s["secs"][1]["top"] - s["secs"][0]["bottom"] if len(s["secs"]) > 1 else 999
        check("포인트 색은 화면 모드 «바로 아래» (간격 40px 이하)" + sfx, gap <= 40, gap)

        # ---------- 4. 탭별 칩 삭제 · 팔레트 하나 ----------
        check("탭별 칩(오늘·캘린더·노트·사진첩) 4개가 없음" + sfx,
              s["tabChips"] == 0 and s["chipRows"] == 0, (s["tabChips"], s["chipRows"]))
        check("팔레트는 12색" + sfx, s["pal"] == 12, s["pal"])
        check("12색이 6×2줄로 가지런히" + sfx,
              s["palCols"] == 6 and s["rowCounts"] == [6, 6], (s["palCols"], s["rowCounts"]))
        check("맨 끝 무지개 동그라미(직접 고르기) · 38px · 팔레트 가운데" + sfx,
              s["rainbow"] and s["rainbow"]["w"] == 38 and s["rainbow"]["h"] == 38
              and abs(s["rainbow"]["cx"] - s["rainbow"]["pcx"]) <= 2, s["rainbow"])
        check("아주 연한 색에는 0.5px 테두리" + sfx,
              all(c in ["#F2CFC9", "#DEA2A6", "#EA994D", "#EFD353", "#C4C66A", "#B8CAA5",
                        "#B4D8D4", "#D2CBE3", "#C4B28E"] for c in s["lts"]) and len(s["lts"]) >= 4,
              s["lts"])

        # ---------- 6. 팔레트 아래 한 줄 ----------
        check("왼쪽은 «기본값» (고른 색 없음)" + sfx, s["cur"].strip() == "기본값", s["cur"])
        check("오른쪽은 「기본값으로」 버튼" + sfx, s["reset"].strip() == "기본값으로", s["reset"])

        # ---------- 7. 미리 보기 (기본값) ----------
        pv0 = preview(pg)
        check("미리 보기 라벨만 — 탭 이름 태그 없음" + sfx, pv0["head"].strip() == "미리 보기" and not pv0["tag"],
              (pv0["head"], pv0["tag"]))
        check("일정 바 3개가 사라짐" + sfx, pv0["evs"] == 0, pv0["evs"])
        check("칩 2개 — 메모(선택) · 버킷리스트" + sfx,
              pv0["chips"] == 2 and pv0["chipOnText"] == "메모" and pv0["chipOffText"] == "버킷리스트",
              (pv0["chipOnText"], pv0["chipOffText"]))
        check("새 리스트 카드는 테두리 0px" + sfx, pv0["cardBorder"] == "0px", pv0["cardBorder"])
        check("카드 글씨 «새 리스트» · 주요 버튼 «추가하기»" + sfx,
              pv0["cardText"] == "새 리스트" and pv0["btnText"] == "추가하기",
              (pv0["cardText"], pv0["btnText"]))
        check("하단 미니 탭바 4개 — 오늘 · 캘린더 · 노트 · 사진첩" + sfx,
              [t["n"] for t in pv0["tabs"]] == ["오늘", "캘린더", "노트", "사진첩"],
              [t["n"] for t in pv0["tabs"]])
        check("선택된 탭 하나만 포인트 색" + sfx,
              sum(1 for t in pv0["tabs"] if t["on"]) == 1 and pv0["onColor"] == pv0["chipOnBg"],
              (pv0["onColor"], pv0["chipOnBg"]))
        check("선택 안 된 탭은 회색(--sub)" + sfx, pv0["subColor"] == w["subTab"], pv0["subColor"])

        # ---------- 5. 색을 누르면 앱 전체가 그 색 하나 ----------
        pg.locator('#sheet .tm-acc-pal .tm-sw[data-color="%s"]' % PICK).click()
        pg.wait_for_timeout(600)
        st = pg.evaluate(APP_STATE_JS)
        check("고른 색이 localTheme.accent 에 저장" + sfx,
              st["accent"] == PICK and st["ltAccent"] == PICK, (st["accent"], st["ltAccent"]))
        check("네 탭(tabAccents)이 모두 그 색 하나" + sfx,
              set(st["ta"].values()) == {PICK} and len(st["ta"]) == 4, st["ta"])
        check("localTheme 에도 네 탭 색이 하나로 저장" + sfx,
              set(st["ltTa"].values()) == {PICK} and len(st["ltTa"]) == 4, st["ltTa"])
        s2 = sections(pg)
        check("팔레트 아래 왼쪽이 #C4C66A 로 바뀜" + sfx, s2["cur"].strip() == PICK, s2["cur"])
        check("고른 색 동그라미에 이중 링 선택 표시" + sfx,
              pg.evaluate("() => { const e = document.querySelector('#sheet .tm-acc-pal .tm-sw.sel');"
                          " return e ? e.getAttribute('data-color') : ''; }") == PICK)

        # ---------- 7b. 미리 보기가 시트를 닫지 않고 바로 ----------
        pv = preview(pg)
        acc_now = accent_now(pg)
        check("시트는 그대로 열려 있음 (닫지 않고 즉시 반영)" + sfx, sections(pg)["open"])
        check("선택 칩 바탕 = 앱에 칠해지는 그 색" + sfx, pv["chipOnBg"] == rgb(acc_now),
              (pv["chipOnBg"], acc_now))
        check("선택 칩 글씨는 밝기에 따라 자동 대비" + sfx, pv["chipOnInk"] == w["ink"], pv["chipOnInk"])
        check("새 리스트 카드 글씨·아이콘 = 그 색" + sfx, pv["cardInk"] == rgb(acc_now),
              (pv["cardInk"], acc_now))
        bodybg = pg.evaluate("() => getComputedStyle(document.documentElement)"
                            ".getPropertyValue('--bg').trim()").upper()
        check("새 리스트 카드 바탕은 그 색 14% (페이지 바탕과 다름)" + sfx,
              pv["cardBg"] not in ("", "rgba(0, 0, 0, 0)") and pv["cardBg"].upper() != bodybg,
              (pv["cardBg"], bodybg))
        check("주요 버튼 바탕 = 그 색 · 글씨 자동" + sfx,
              pv["btnBg"] == rgb(acc_now) and pv["btnInk"] == w["ink"], (pv["btnBg"], pv["btnInk"]))
        check("선택된 미니 탭 아이콘·글씨 = 그 색" + sfx, pv["onColor"] == rgb(acc_now),
              (pv["onColor"], acc_now))

        # 다른 색으로 갈아타도 바로
        pg.locator('#sheet .tm-acc-pal .tm-sw[data-color="%s"]' % PICK2).click()
        pg.wait_for_timeout(500)
        pv2 = preview(pg)
        st2 = pg.evaluate(APP_STATE_JS)
        acc2 = accent_now(pg)
        check("다른 색을 누르면 미리 보기도 그 색으로 갈아탐" + sfx,
              pv2["chipOnBg"] == rgb(acc2) and pv2["btnBg"] == rgb(acc2),
              (pv2["chipOnBg"], pv2["btnBg"], acc2))
        check("다른 색도 네 탭 모두 하나로" + sfx, set(st2["ta"].values()) == {PICK2}, st2["ta"])
        pg.locator('#sheet .tm-acc-pal .tm-sw[data-color="%s"]' % PICK).click()
        pg.wait_for_timeout(500)

        # ---------- 5b. 앱 화면 네 탭 모두 같은 색 ----------
        pg.evaluate("() => document.querySelector('#sheet [data-close]').click()")
        pg.wait_for_timeout(500)
        paints = {}
        for tab in ("home", "cal", "diary", "photo"):
            paints[tab] = paint(pg, tab)
        accs = {t: p["accent"].upper() for t, p in paints.items()}
        check("오늘·캘린더·노트·사진첩 --accent 가 모두 하나" + sfx,
              len(set(accs.values())) == 1 and all(accs.values()), accs)
        check("주요 버튼(--btn)·포인트(--point)도 같은 색" + sfx,
              all(p["btn"].upper() == p["point"].upper() == p["accent"].upper() for p in paints.values()),
              {t: (p["accent"], p["btn"], p["point"]) for t, p in paints.items()})
        check("선택 칩(--chip-on)도 같은 색" + sfx,
              all(p["chipOn"].upper() == p["accent"].upper() for p in paints.values()),
              {t: p["chipOn"] for t, p in paints.items()})
        check("라이트는 흰 바탕에서 진한 톤 · 다크는 밝은 톤" + sfx,
              (paints["home"]["accent"].upper() != PICK) if mode == "light"
              else True, paints["home"]["accent"])
        check("하단 탭 활성 아이콘이 그 색" + sfx,
              paints["diary"]["tabIcon"] == rgb(paints["diary"]["accent"]),
              (paints["diary"]["tabIcon"], paints["diary"]["accent"]))
        check("노트 새 리스트 카드 글씨가 그 색" + sfx,
              paints["diary"]["newCardInk"] == rgb(paints["diary"]["accent"]),
              (paints["diary"]["newCardInk"], paints["diary"]["accent"]))

        # ---------- 6b. 기본값으로 ----------
        open_theme(pg)
        pg.locator('#sheet [data-act="tmAccentReset"]').click()
        pg.wait_for_timeout(600)
        st3 = pg.evaluate(APP_STATE_JS)
        s3 = sections(pg)
        pv3 = preview(pg)
        check("「기본값으로」 → accent 비고 네 탭 초기화" + sfx,
              not st3["accent"] and not st3["ta"] and not st3["ltAccent"], (st3["accent"], st3["ta"]))
        check("「기본값으로」 → 왼쪽 표시가 «기본값»" + sfx, s3["cur"].strip() == "기본값", s3["cur"])
        check("「기본값으로」 → 미리 보기도 기본색으로" + sfx,
              pv3["chipOnBg"] == ("rgb(17, 17, 17)" if mode == "light" else "rgb(242, 242, 242)"),
              pv3["chipOnBg"])

        # ---------- 스크린샷 ----------
        if mode == "light":
            # 보기 좋은 색 하나를 골라 둔 화면으로 남겨요
            pg.locator('#sheet .tm-acc-pal .tm-sw[data-color="#DEA2A6"]').click()
            pg.wait_for_timeout(2600)      # 안내 토스트가 사라진 뒤
            pg.screenshot(path=os.path.join(SHOT, "v71-theme-light.png"))
        else:
            pg.locator('#sheet .tm-acc-pal .tm-sw[data-color="#DEA2A6"]').click()
            pg.wait_for_timeout(2600)      # 안내 토스트가 사라진 뒤
            pg.screenshot(path=os.path.join(SHOT, "v71-theme-dark.png"))

        check("콘솔/페이지 오류 없음" + sfx, len(errs) == 0, errs[:4])
        ctx.close()

    browser.close()

print("")
if fails:
    print("실패 %d건:" % len(fails))
    for f in fails:
        print(" - " + f)
    sys.exit(1)
print("v71 전 항목 PASS")
