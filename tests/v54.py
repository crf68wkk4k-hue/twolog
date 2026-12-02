"""투로그 v54 확인 — 캘린더 «연속 달력» + 일정 글씨 얇게 + 지출·정산 달력 탭 정리.

1) 버전: sw.js 캐시 twolog-v58 · APP_VERSION v58 · My 탭 「버전 v60」
2) 헤더 — 돋보기 «왼쪽» 에 달력 모양 아이콘(.cal-cont-btn)
   · aria-label 「연속 달력 보기」 · svg 아이콘 · aria-pressed=false (처음엔 꺼짐)
   · 돋보기는 그대로 맨 오른쪽(오른쪽 여백 20px), ‹ › 화살표도 그대로
3) 아이콘을 누르면 연속 달력 — .cal-scroll-wrap 안에 여러 달(25달)이 세로로 이어짐
   · 요일 줄은 스크롤 영역 위에 붙어 있음(position:sticky)
   · 달마다 이름이 그 달 첫 주 위에(11월 · 12월 · 2027년 1월)
   · 처음 열면 지금 보던 달(11월) 위치로 스크롤 · 헤더 「11월」
   · 스크롤해서 12월·2027년 1월이 위로 오면 헤더도 12월 · 1월 2027 로 따라감
   · 바깥 #screens 는 잠겨(overflow hidden) 안쪽만 스크롤
4) 날짜를 누르면 — 다시 그리지 않고 고른 표시 + 아래 패널만 바뀜(보던 자리 그대로)
   · 아래 패널: 오늘 날짜(예시 일정이 있는 날)와 그 요일 · 일정 줄(얇은 글씨 400) · 「+ 일정 추가」(그 날짜로 시트)
5) 다시 누르면 기존 한 달 보기로 — .cal-scroll-wrap 없음 · .daypanel · 화살표 · 스크롤 잠금 풀림
6) 일정 글씨 얇게 — 달력 막대 .ebar font-weight 400 (10px/16px 유지)
   · 달력 아래 일정 목록 .daylist .ev .t 400 · 일정 검색 결과 .sres .st 400
7) 지출·정산 «달력» 탭 — 소영/준영 입금 두 칸(.exp-people)과 「함께 넣은 돈」이 사라지고
   「11월 함께 쓰는 돈」 카드·달력은 그대로 · 「내역」 탭에는 두 칸이 다시 나옴
8) 다크 모드 · 콘솔/페이지 오류 0건

    python3 tests/v54.py            # 스크린샷은 downloads/twolog-screens/ 에 저장
"""
import functools, http.server, os, re, socketserver, threading, time
from datetime import date

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOT = os.path.abspath(os.path.join(ROOT, "..", "downloads", "twolog-screens"))
os.makedirs(SHOT, exist_ok=True)

STUB = open(os.path.join(HERE, "stub-supabase.js"), encoding="utf-8").read()
ESM = re.compile(r"https://esm\.sh/.*")

fails = []

DOW = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]


def md_label(iso):
    """'2026-12-06' → '12월 6일'"""
    y, m, d = map(int, iso.split("-"))
    return "%d월 %d일" % (m, d)


def dow_label(iso):
    y, m, d = map(int, iso.split("-"))
    return DOW[date(y, m, d).weekday()]


def short_label(iso):
    """'2026-12-06' → '26.12.06'"""
    y, m, d = map(int, iso.split("-"))
    return "%02d.%02d.%02d" % (y % 100, m, d)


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


def cal_open(page):
    tab(page, 1, 700)


def scroll_to_month(page, ym):
    """연속 달력에서 그 달이 화면 위쪽에 오도록 스크롤"""
    page.evaluate("""(ym) => {
      const w = document.getElementById('calScrollWrap');
      const s = document.querySelector('.cal-m[data-ym="' + ym + '"]');
      const wk = w.querySelector('.cal-week-stick');
      w.scrollTop = s.offsetTop - wk.offsetHeight;
    }""", ym)
    page.wait_for_timeout(320)


def cont_state(page):
    return page.evaluate("""() => {
      const q = s => document.querySelector('#s-cal ' + s);
      const qa = s => [...document.querySelectorAll('#s-cal ' + s)];
      const w = document.getElementById('calScrollWrap');
      const btn = q('.cal-cont-btn');
      const search = q('.cal-search');
      const secs = qa('.cal-m');
      const wk = q('.cal-week-stick');
      return {
        btn: btn ? {aria: btn.getAttribute('aria-label'), act: btn.getAttribute('data-act'),
                    pressed: btn.getAttribute('aria-pressed'), on: btn.classList.contains('on'),
                    svg: !!btn.querySelector('svg'),
                    x: btn.getBoundingClientRect().left, color: getComputedStyle(btn).color} : null,
        searchX: search ? search.getBoundingClientRect().left : null,
        searchRight: search ? window.innerWidth - search.getBoundingClientRect().right : null,
        arrows: qa('.cal-arrow').length,
        screenCls: document.getElementById('s-cal').className,
        wrap: w ? {top: w.scrollTop, sh: w.scrollHeight, ch: w.clientHeight,
                   ov: getComputedStyle(w).overflowY,
                   h: Math.round(w.getBoundingClientRect().height)} : null,
        screensOv: getComputedStyle(document.getElementById('screens')).overflowY,
        month: (q('.cal-month') || {}).textContent || '',
        year: q('.cal-year') ? {t: q('.cal-year').textContent, hidden: q('.cal-year').hidden} : null,
        title: (q('.cal-title') || {}).getAttribute ? q('.cal-title').getAttribute('title') : '',
        n: secs.length,
        yms: secs.map(s => s.getAttribute('data-ym')),
        heads: secs.map(s => (s.querySelector('.cal-m-hd') || {}).textContent || ''),
        stick: wk ? {pos: getComputedStyle(wk).position, top: wk.getBoundingClientRect().top,
                     bg: getComputedStyle(wk).backgroundColor} : null,
        topYm: w ? w.getAttribute('data-topym') : null,
        rows: qa('.cal-row').length,
        bars: qa('.ebar').map(b => ({t: b.textContent.trim(), fw: getComputedStyle(b).fontWeight,
                                     fs: getComputedStyle(b).fontSize, h: getComputedStyle(b).height})),
        ovf: qa('.dovf').map(o => o.textContent),
        sel: qa('.day.sel').map(d => d.getAttribute('data-date')),
        panel: q('.cal-daypick') ? {
          date: (q('.cdp-date b') || {}).textContent || '',
          dow: (q('.cdp-date em') || {}).textContent || '',
          add: (q('.cdp-add') || {}).textContent || '',
          empty: qa('.cdp-empty').length,
          rows: qa('.cdp-ev').map(r => ({
            who: (r.querySelector('.who') || {}).textContent || '',
            t: (r.querySelector('.t') || {}).textContent || '',
            fw: getComputedStyle(r.querySelector('.t')).fontWeight,
            bar: getComputedStyle(r.querySelector('.bar')).backgroundColor
          })),
          h: Math.round(q('.cal-daypick').getBoundingClientRect().height)
        } : null,
        daypanel: qa('.daypanel').length,
        firstChild: document.getElementById('s-cal').firstElementChild
            ? document.getElementById('s-cal').firstElementChild.className : '',
        pageY: document.getElementById('s-cal').getBoundingClientRect().height
      };
    }""")


def single_state(page):
    return page.evaluate("""() => {
      const q = s => document.querySelector('#s-cal ' + s);
      const qa = s => [...document.querySelectorAll('#s-cal ' + s)];
      const t = q('.daylist .ev .t');
      const bar = q('.ebar');
      return {
        cls: document.getElementById('s-cal').className,
        wrap: qa('#calScrollWrap').length,
        daypanel: qa('.daypanel').length,
        dayhd: (q('.daypanel-hd .d') || {}).textContent || '',
        rows: qa('.cal-row').length,
        month: (q('.cal-month') || {}).textContent || '',
        btnOn: q('.cal-cont-btn').classList.contains('on'),
        pressed: q('.cal-cont-btn').getAttribute('aria-pressed'),
        screensOv: getComputedStyle(document.getElementById('screens')).overflowY,
        titles: qa('.daylist .ev .t').map(e => [e.textContent, getComputedStyle(e).fontWeight,
                                               getComputedStyle(e).fontSize]),
        bar: bar ? {fw: getComputedStyle(bar).fontWeight, fs: getComputedStyle(bar).fontSize,
                    h: getComputedStyle(bar).height, color: getComputedStyle(bar).color} : null,
        firstChild: document.getElementById('s-cal').firstElementChild.className
      };
    }""")


def search_state(page):
    return page.evaluate("""() => [...document.querySelectorAll('#sheet .sres')].map(r => ({
      t: (r.querySelector('.st') || {}).textContent || '',
      fw: getComputedStyle(r.querySelector('.st')).fontWeight,
      fs: getComputedStyle(r.querySelector('.st')).fontSize }))""")


def exp_state(page):
    return page.evaluate("""() => {
      const qa = s => [...document.querySelectorAll('#s-diary ' + s)];
      return {
        people: qa('.exp-people').length,
        ppl: qa('.exp-p .k').map(x => x.textContent),
        both: qa('.exp-both').length,
        fund: qa('.exp-fund').length,
        fundTotal: (document.querySelector('#s-diary .exp-fund-total') || {}).textContent || '',
        fundK: (document.querySelector('#s-diary .exp-fund-k') || {}).textContent || '',
        cells: qa('.exp-cell').length,
        tabOn: qa('.exp-tab.on').map(b => b.textContent.trim()),
        rows: qa('.exp-row').length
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
    check("sw.js 캐시 버전 twolog-v58", 'const VERSION = "twolog-v61"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v58", 'var APP_VERSION = "v61"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("예전 v53 문자열이 남아 있지 않음",
          "twolog-v53" not in sw and 'APP_VERSION = "v53"' not in app_js)

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(900)
    # v56: 예시 일정은 «오늘» 을 기준으로 만들어집니다 — 날짜를 고정값으로 두면 날이 바뀔 때 깨지므로
    #       화면의 예시 데이터에서 날짜를 읽어 그날/그다음 일정의 날짜로 확인합니다
    D = page.evaluate("""() => {
      const ev = (window.__app.state || {}).events || [];
      const g = t => (ev.find(e => e.title === t) || {}).date || '';
      return {today: g('성수 데이트'), movie: g('영화 보는 날')};
    }""")
    check("예시 데이터에서 오늘·영화 날짜를 읽음", bool(D.get("today")) and bool(D.get("movie")), D)
    TODAY, MOVIE = D["today"], D["movie"]
    tab(page, 4, 620)
    ver = page.evaluate("(document.querySelector('#s-set .app-ver') || {}).textContent || ''")
    check("My 탭 맨 위에 「버전 v60」", ver.strip() == "버전 v61", ver)

    # ==================================================================
    # 2. 헤더 — 돋보기 왼쪽에 달력 아이콘
    # ==================================================================
    cal_open(page)
    s0 = cont_state(page)
    check("헤더에 연속 달력 아이콘 (.cal-cont-btn)", s0["btn"] is not None, s0["btn"])
    check("aria-label 「연속 달력 보기」 · data-act calScrollToggle · svg 아이콘",
          s0["btn"] and s0["btn"]["aria"] == "연속 달력 보기" and s0["btn"]["act"] == "calScrollToggle"
          and s0["btn"]["svg"], s0["btn"])
    check("처음엔 꺼져 있음 (aria-pressed false · 활성 표시 없음)",
          s0["btn"] and s0["btn"]["pressed"] == "false" and s0["btn"]["on"] is False, s0["btn"])
    check("돋보기 «바로 왼쪽» 에 나란히 (아이콘 x < 돋보기 x)",
          s0["btn"] and s0["searchX"] is not None and s0["btn"]["x"] < s0["searchX"],
          (s0["btn"] and s0["btn"]["x"], s0["searchX"]))
    check("돋보기는 그대로 맨 오른쪽 (오른쪽 여백 20px)", abs(s0["searchRight"] - 20) <= 2, s0["searchRight"])
    check("‹ › 달 이동 화살표도 그대로", s0["arrows"] == 2, s0["arrows"])
    check("처음 화면은 기존 한 달 보기 (.cal-scroll-wrap 없음 · .daypanel 있음)",
          s0["wrap"] is None and s0["daypanel"] == 1 and s0["firstChild"] == "cal-top", (s0["wrap"], s0["daypanel"]))
    page.screenshot(path=os.path.join(SHOT, "cal-v54-normal.png"))

    # ==================================================================
    # 3. 아이콘을 누르면 연속 달력
    # ==================================================================
    page.locator("#s-cal .cal-cont-btn").click()
    page.wait_for_timeout(4200)      # 안내(toast)가 사라질 때까지
    c1 = cont_state(page)
    check("누르면 연속 달력이 켜짐 (#s-cal.cal-cont · aria-pressed true · 아이콘 활성)",
          "cal-cont" in c1["screenCls"] and c1["btn"]["pressed"] == "true" and c1["btn"]["on"] is True,
          (c1["screenCls"], c1["btn"]))
    check("스크롤 영역 .cal-scroll-wrap 이 생김 (overflow-y auto)",
          c1["wrap"] and c1["wrap"]["ov"] == "auto", c1["wrap"])
    check("여러 달이 이어짐 (25달 · 2025-11 ~ 2027-11)",
          c1["n"] == 25 and c1["yms"][0] == "2025-11" and c1["yms"][-1] == "2027-11",
          (c1["n"], c1["yms"][:2], c1["yms"][-2:]))
    check("11월 · 12월 · 2027년 1월이 한 흐름에 있음",
          "2026-11" in c1["yms"] and "2026-12" in c1["yms"] and "2027-01" in c1["yms"],
          [y for y in c1["yms"] if y in ("2026-11", "2026-12", "2027-01")])
    heads = dict(zip(c1["yms"], c1["heads"]))
    check("달 이름이 그 달 첫 주 위에 — 「11월」·「12월」·「2027년 1월」",
          heads.get("2026-11") == "11월" and heads.get("2026-12") == "12월"
          and heads.get("2027-01") == "2027년 1월",
          (heads.get("2026-11"), heads.get("2026-12"), heads.get("2027-01")))
    check("요일 줄은 스크롤 영역 위에 붙어 있음 (sticky)",
          c1["stick"] and c1["stick"]["pos"] == "sticky", c1["stick"])
    check("바깥 화면 스크롤은 잠금 (overflow hidden)",
          c1["screensOv"] == "hidden", c1["screensOv"])
    check("처음 열면 지금 보던 달(11월) 위치로 스크롤",
          c1["wrap"]["top"] > 0 and c1["month"] == "11월" and c1["topYm"] == "2026-11",
          (c1["wrap"]["top"], c1["month"], c1["topYm"]))
    check("헤더 연도는 올해라 숨김", c1["year"] and c1["year"]["hidden"] is True, c1["year"])
    check("일정 막대가 연속 보기에도 그대로 (한 날 두 줄 + 「+2」)",
          len(c1["bars"]) >= 2 and all(b["h"] == "16px" for b in c1["bars"]) and "+2" in c1["ovf"],
          (len(c1["bars"]), c1["ovf"]))
    check("아래에 고른 날 패널 — 「%s」 %s · 일정 4개 · 「+ 일정 추가」" % (md_label(TODAY), dow_label(TODAY)),
          c1["panel"] and c1["panel"]["date"] == md_label(TODAY) and c1["panel"]["dow"] == dow_label(TODAY)
          and len(c1["panel"]["rows"]) == 4 and "일정 추가" in c1["panel"]["add"], c1["panel"])
    page.screenshot(path=os.path.join(SHOT, "cal-v54-continuous.png"))

    # ==================================================================
    # 4. 스크롤하면 헤더 달/연도가 따라감
    # ==================================================================
    scroll_to_month(page, "2026-12")
    c2 = cont_state(page)
    check("12월로 스크롤 — 헤더가 「12월」 로 따라감",
          c2["month"] == "12월" and c2["topYm"] == "2026-12", (c2["month"], c2["topYm"]))
    scroll_to_month(page, "2027-01")
    c3 = cont_state(page)
    check("2027년 1월로 스크롤 — 헤더 「1월」 + 연도 2027 표시",
          c3["month"] == "1월" and c3["year"] and c3["year"]["t"] == "2027" and c3["year"]["hidden"] is False
          and c3["title"] == "2027년 1월", (c3["month"], c3["year"], c3["title"]))
    scroll_to_month(page, "2026-11")
    c4 = cont_state(page)
    check("다시 11월로 — 연도는 다시 숨김", c4["month"] == "11월" and c4["year"]["hidden"] is True, c4["year"])

    # ==================================================================
    # 5. 날짜 고르기 — 보던 자리 그대로, 아래 패널만 바뀜
    # ==================================================================
    scroll_to_month(page, "2026-12")
    before = page.evaluate("() => document.getElementById('calScrollWrap').scrollTop")
    page.locator("#s-cal .day[data-date='%s']" % MOVIE).click()
    page.wait_for_timeout(420)
    after = page.evaluate("() => document.getElementById('calScrollWrap').scrollTop")
    p1 = cont_state(page)
    check("날짜를 누르면 다시 그리지 않고 보던 자리 그대로",
          before == after and "cal-cont" in p1["screenCls"], (before, after))
    check("고른 날 표시가 그 날짜로 (하나만)",
          p1["sel"] == [MOVIE], p1["sel"])
    check("아래 패널이 그날로 — 「%s %s」 · 「영화 보는 날」" % (md_label(MOVIE), dow_label(MOVIE)),
          p1["panel"]["date"] == md_label(MOVIE) and p1["panel"]["dow"] == dow_label(MOVIE)
          and [r["t"] for r in p1["panel"]["rows"]] == ["영화 보는 날"], p1["panel"])
    check("패널 일정 글씨는 얇게 (400)", all(r["fw"] == "400" for r in p1["panel"]["rows"]),
          [(r["t"], r["fw"]) for r in p1["panel"]["rows"]])

    # 패널의 「+ 일정 추가」 → 그 날짜로 일정 시트
    page.locator("#s-cal .cdp-add").click()
    page.wait_for_timeout(720)
    sheet = page.evaluate("""() => ({
      open: document.getElementById('sheetWrap').classList.contains('open'),
      start: (document.querySelector('#sheet input[name=start]') || {}).value,
      dbig: (document.querySelector('#sheet .ev-dbig') || {}).textContent,
      hd: (document.querySelector('#sheet .sheet-hd h2') || {}).textContent
    })""")
    check("「+ 일정 추가」 로 그 날짜(%s)의 일정 시트가 열림" % short_label(MOVIE)[3:],
          sheet["open"] and sheet["start"] == MOVIE and sheet["hd"] == "일정 추가"
          and sheet["dbig"] == short_label(MOVIE), sheet)
    page.locator("#sheet [data-close]").first.click()
    page.wait_for_timeout(420)

    # ==================================================================
    # 6. 다시 누르면 기존 한 달 보기로
    # ==================================================================
    page.locator("#s-cal .cal-cont-btn").click()
    page.wait_for_timeout(900)
    b1 = single_state(page)
    check("다시 누르면 한 달 보기로 — .cal-scroll-wrap 없음 · 화살표·일정 패널 그대로",
          "cal-cont" not in b1["cls"] and b1["wrap"] == 0 and b1["daypanel"] == 1 and b1["firstChild"] == "cal-top",
          (b1["cls"], b1["wrap"], b1["daypanel"]))
    check("아이콘 비활성 · aria-pressed false · 화면 스크롤 잠금 풀림",
          b1["btnOn"] is False and b1["pressed"] == "false" and b1["screensOv"] != "hidden",
          (b1["btnOn"], b1["pressed"], b1["screensOv"]))
    check("고른 날(%s)이 아래 목록에 그대로" % md_label(MOVIE),
          b1["dayhd"] == "%d년 %s" % (int(MOVIE[:4]), md_label(MOVIE))
          and [t[0] for t in b1["titles"]] == ["영화 보는 날"],
          (b1["dayhd"], b1["titles"]))

    # ==================================================================
    # 7. 일정 글씨 얇게 — 막대 · 아래 목록 · 검색 결과
    # ==================================================================
    check("달력 막대 일정 글씨가 얇아짐 (font-weight 400 · 10px/16px 유지)",
          b1["bar"] and b1["bar"]["fw"] == "400" and b1["bar"]["fs"] == "10px" and b1["bar"]["h"] == "16px"
          and b1["bar"]["color"] == "rgb(255, 255, 255)", b1["bar"])
    check("달력 아래 일정 목록 제목도 얇아짐 (16px · 400)",
          b1["titles"] and all(t[1] == "400" and t[2] == "16px" for t in b1["titles"]), b1["titles"])

    page.locator("#s-cal [data-act='calSearch']").click()
    page.wait_for_timeout(620)
    page.locator("#sheet #calSearchIn").fill("데이트")
    page.wait_for_timeout(520)
    sres = search_state(page)
    check("일정 검색 결과 제목도 얇아짐 (400 · 14.5px)",
          len(sres) >= 1 and all(r["fw"] == "400" and r["fs"] == "14.5px" for r in sres), sres)
    page.locator("#sheet [data-close]").first.click()
    page.wait_for_timeout(420)

    # 다시 연속 보기에서도 막대 글씨는 얇게
    page.locator("#s-cal .cal-cont-btn").click()
    page.wait_for_timeout(700)
    c5 = cont_state(page)
    check("연속 보기의 일정 막대도 같은 얇은 글씨",
          len(c5["bars"]) >= 2 and all(b["fw"] == "400" for b in c5["bars"]),
          [(b["t"], b["fw"]) for b in c5["bars"]][:4])

    # ==================================================================
    # 8. 다크 모드
    # ==================================================================
    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'dark'); }")
    page.wait_for_timeout(4200)      # 안내(toast)가 사라진 뒤 다크 화면을 찍어요
    dk = page.evaluate("""() => {
      const g = s => getComputedStyle(document.querySelector(s));
      return { phone: g('.phone').backgroundColor, stick: g('#calScrollWrap .cal-week-stick').backgroundColor,
               panel: g('.cal-daypick').backgroundColor, month: g('#s-cal .cal-month').color,
               bar: g('#s-cal .ebar').fontWeight, btn: g('#s-cal .cal-cont-btn.on').color };
    }""")
    check("다크 모드 — 요일 줄·아래 패널이 어두운 바탕 · 막대 글씨 그대로 얇게",
          dk["stick"] == "rgb(17, 17, 17)" and dk["panel"] == "rgb(17, 17, 17)"
          and dk["month"] in ("rgb(245, 245, 245)", "rgb(242, 242, 244)")
          and dk["bar"] == "400", dk)
    page.screenshot(path=os.path.join(SHOT, "cal-v54-continuous-dark.png"))
    page.evaluate("() => { document.documentElement.removeAttribute('data-mode'); }")
    page.wait_for_timeout(260)
    page.locator("#s-cal .cal-cont-btn").click()     # 한 달 보기로 돌려 두기
    page.wait_for_timeout(600)

    # ==================================================================
    # 9. 지출·정산 «달력» 탭 — 입금 두 칸을 지움
    # ==================================================================
    page.evaluate("""() => {
      const st = JSON.parse(JSON.stringify(window.__app.state));
      st.lists = (st.lists || []).concat([{
        id: 'Lexp', title: '우리 통장', emoji: '', kind: 'expense',
        items: [
          {id:'e1', text:'입금', cat:'입금', txType:'deposit', who:'me', amount:1000000, date:'2026-11-01', memo:'11월 월급'},
          {id:'e2', text:'입금', cat:'입금', txType:'deposit', who:'you', amount:1000000, date:'2026-11-02', memo:''},
          {id:'e3', text:'식비', cat:'식비', txType:'expense', who:'me', amount:45000, date:'2026-11-21', memo:'한강 라면'}
        ]
      }]);
      st.noteOrder = (st.noteOrder || []).filter(k => k !== 'list:Lexp').concat(['list:Lexp']);
      localStorage.setItem('twolog:v1:state', JSON.stringify(st));
    }""")
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(1000)
    tab(page, 2, 700)
    page.locator("#s-diary .lchip", has_text="우리 통장").first.click()
    page.wait_for_timeout(620)
    e1 = exp_state(page)
    check("내역 탭에는 소영·준영 입금 두 칸이 그대로",
          e1["people"] == 1 and e1["ppl"] == ["소영 입금", "준영 입금"] and e1["tabOn"] == ["내역"],
          (e1["people"], e1["ppl"], e1["tabOn"]))
    page.locator("#s-diary .exp-tab[data-v='cal']").click()
    page.wait_for_timeout(560)
    e2 = exp_state(page)
    check("달력 탭에서는 입금 두 칸·함께 넣은 돈이 사라짐",
          e2["people"] == 0 and e2["both"] == 0 and e2["ppl"] == [], (e2["people"], e2["both"], e2["ppl"]))
    check("「11월 함께 쓰는 돈」 카드와 달력은 그대로",
          e2["fund"] == 1 and "함께 쓰는 돈" in e2["fundK"] and e2["fundTotal"] == "₩2,000,000"
          and e2["cells"] == 30 and e2["tabOn"] == ["달력"],
          (e2["fund"], e2["fundK"], e2["fundTotal"], e2["cells"], e2["tabOn"]))
    page.screenshot(path=os.path.join(SHOT, "cal-v54-exp-cal-tab.png"))
    page.locator("#s-diary .exp-tab[data-v='list']").click()
    page.wait_for_timeout(520)
    e3 = exp_state(page)
    check("내역 탭으로 돌아오면 두 칸이 다시 나옴",
          e3["people"] == 1 and e3["ppl"] == ["소영 입금", "준영 입금"], (e3["people"], e3["ppl"]))

    check("콘솔·페이지 오류 없음", not errs, errs[:5])
    browser.close()

print("")
if fails:
    print("FAILED %d — %s" % (len(fails), fails))
    raise SystemExit(1)
print("ALL PASS — v54")
