"""투로그 v55 확인 — 연속 달력 하단 패널의 «×」 삭제 버튼 제거 + 탭을 옮겨도 달력이 남지 않게.

1) 버전: sw.js 캐시 twolog-v58 · APP_VERSION v58 · My 탭 「버전 v60」
2) 연속 달력(달력 아이콘)을 켜면 화면 아래 «고른 날» 패널에 그날 일정이 그대로 보임
   · 오늘 날짜 일정 4개 · 제목·이름·색띠 그대로
3) 그 패널의 일정 줄에는 «×» 삭제 버튼이 없음 (IMG_4783)
   · .cdp-ev .x 0개 · .cal-daypick 안 [data-act=delEvent] 0개 · 줄 안 svg 0개
   · 줄 폭을 다 쓰고 오른쪽에 빈 자리(삭제 버튼 자리)가 남지 않음
4) 일정 줄을 누르면 지금처럼 수정 시트가 열림 (제목·날짜가 그 일정으로) — 삭제는 시트 밖에서 하지 않음
5) 다른 날짜를 골라도 패널에 × 없음 (예시의 「영화 보는 날」 날)
6) 한 달 보기의 .daypanel 은 그대로 — 줄마다 × 가 있고, × 를 누르면 그 일정이 지워짐
7) 연속 달력을 켠 채로 «노트» 탭으로 옮기면 달력이 남지 않음 (IMG_4784 버그)
   · #s-cal display none · 높이 0 · #s-diary 가 화면 위쪽부터 정상으로 보임 · #screens 스크롤 잠금 풀림
   · 홈·사진첩·My 탭도 마찬가지 · v57 부터는 하단 「캘린더」 탭으로 돌아오면 한 달 보기로
8) 다크 모드 · 콘솔/페이지 오류 0건

    python3 tests/v55.py            # 스크린샷은 downloads/twolog-screens/ 에 저장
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


def panel_state(page):
    """연속 달력 아래 «고른 날» 패널 상태"""
    return page.evaluate("""() => {
      const p = document.querySelector('#s-cal .cal-daypick');
      const qa = s => [...document.querySelectorAll('#s-cal ' + s)];
      const rows = qa('.cdp-ev');
      const r0 = rows[0];
      const t0 = r0 ? r0.querySelector('.t') : null;
      const pr = p ? p.getBoundingClientRect() : null;
      return {
        exists: !!p,
        date: (p && p.querySelector('.cdp-date b') ? p.querySelector('.cdp-date b').textContent : ''),
        dow: (p && p.querySelector('.cdp-date em') ? p.querySelector('.cdp-date em').textContent : ''),
        add: (p && p.querySelector('.cdp-add') ? p.querySelector('.cdp-add').textContent : ''),
        n: rows.length,
        texts: rows.map(r => (r.querySelector('.t') || {}).textContent || ''),
        who: rows.map(r => (r.querySelector('.who') || {}).textContent || ''),
        bars: rows.map(r => (r.querySelector('.bar') ? getComputedStyle(r.querySelector('.bar')).backgroundColor : '')),
        rowH: r0 ? Math.round(r0.getBoundingClientRect().height) : 0,
        xBtns: qa('.cdp-ev .x').length,
        xSvgs: qa('.cdp-ev .x svg').length,
        xAny: p ? p.querySelectorAll('[class*=x], [aria-label=삭제]').length : -1,
        delAct: p ? p.querySelectorAll('[data-act=delEvent]').length : -1,
        acts: p ? [...p.querySelectorAll('[data-act]')].map(e => e.getAttribute('data-act')) : [],
        rowActs: rows.map(r => r.getAttribute('data-act')),
        rowDelBtn: rows.reduce((a, r) => a + r.querySelectorAll('button').length, 0),
        titleRight: t0 && pr ? Math.round(pr.right - t0.getBoundingClientRect().right) : null,
        tText: t0 ? t0.textContent : ''
      };
    }""")


def panel_cls_state(page):
    return page.evaluate("""() => {
      const r = document.querySelector('#s-cal .cdp-ev');
      return r ? {cls: r.className, html: r.innerHTML.length} : null;
    }""")


def screen_state(page):
    """탭을 옮겼을 때 어느 화면이 보이는지"""
    return page.evaluate("""() => {
      const g = n => {
        const el = document.getElementById('s-' + n);
        if (!el) return null;
        const cs = getComputedStyle(el);
        const r = el.getBoundingClientRect();
        return {cls: el.className, display: cs.display, h: Math.round(r.height), top: Math.round(r.top)};
      };
      const scr = document.getElementById('screens');
      const hit = document.elementFromPoint(195, 300);
      return {
        cal: g('cal'), diary: g('diary'), home: g('home'), photo: g('photo'), set: g('set'),
        screensOv: getComputedStyle(scr).overflowY,
        screensCls: scr.className,
        hitIn: hit ? (hit.closest('.screen') ? hit.closest('.screen').id : hit.tagName) : '',
        diaryTitle: (document.querySelector('#s-diary .note-hd h1, #s-diary .note-title, #s-diary h1')
                     || {}).textContent || '',
        noteBody: document.body.innerText.includes('노트')
      };
    }""")


def cal_cont_state(page):
    return page.evaluate("""() => {
      const q = s => document.querySelector('#s-cal ' + s);
      const w = document.getElementById('calScrollWrap');
      return {
        cls: document.getElementById('s-cal').className,
        cont: !!w, top: w ? w.scrollTop : null,
        month: (q('.cal-month') || {}).textContent || '',
        btnOn: q('.cal-cont-btn') ? q('.cal-cont-btn').classList.contains('on') : null,
        rows: document.querySelectorAll('#s-cal .cal-row').length
      };
    }""")


def daypanel_state(page):
    return page.evaluate("""() => {
      const rows = [...document.querySelectorAll('#s-cal .daypanel .ev')];
      const x = [...document.querySelectorAll('#s-cal .daypanel .ev .x')];
      return {
        daypanel: document.querySelectorAll('#s-cal .daypanel').length,
        n: rows.length,
        texts: rows.map(r => (r.querySelector('.t') || {}).textContent || ''),
        xs: x.length,
        xDel: x.filter(b => b.getAttribute('data-act') === 'delEvent').length,
        rowActs: rows.map(r => r.getAttribute('data-act')),
        wrap: document.querySelectorAll('#calScrollWrap').length
      };
    }""")


def sheet_state(page):
    return page.evaluate("""() => ({
      open: document.getElementById('sheetWrap').classList.contains('open'),
      hd: (document.querySelector('#sheet .sheet-hd h2') || {}).textContent || '',
      title: (document.querySelector('#sheet input[name=title]') || {}).value,
      start: (document.querySelector('#sheet input[name=start]') || {}).value
    })""")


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
    css = page.request.get(URL + "styles.css").text()
    check("sw.js 캐시 버전 twolog-v58", 'const VERSION = "twolog-v61"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v58", 'var APP_VERSION = "v61"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("예전 v54 문자열이 남아 있지 않음",
          "twolog-v54" not in sw and 'APP_VERSION = "v54"' not in app_js)
    check("CSS — 연속 보기 display:flex 는 .active 일 때만",
          "#s-cal.cal-cont.active{display:flex" in css.replace(" ", "")
          or "#s-cal.cal-cont.active {display:flex" in css)

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(900)
    # v56: 예시 일정은 «오늘» 을 기준으로 만들어집니다 — 날이 바뀌어도 깨지지 않게 날짜를 화면에서 읽습니다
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
    # 2. 연속 달력 — 아래 패널에 일정은 그대로
    # ==================================================================
    tab(page, 1, 700)
    page.locator("#s-cal .cal-cont-btn").click()
    page.wait_for_timeout(4200)      # 안내(toast)가 사라질 때까지
    c1 = cal_cont_state(page)
    check("연속 달력이 켜짐 (달력 아이콘 활성 · 스크롤 영역 있음)",
          c1["cont"] and c1["btnOn"] is True and c1["month"] == "11월", c1)
    p1 = panel_state(page)
    check("아래 패널이 그날(%s %s)로 — 일정 4개가 그대로 보임" % (md_label(TODAY), dow_label(TODAY)),
          p1["exists"] and p1["date"] == md_label(TODAY) and p1["dow"] == dow_label(TODAY)
          and p1["n"] == 4, p1)
    check("일정 줄마다 이름·제목·색띠가 그대로",
          sorted(p1["texts"]) == sorted(["성수 데이트", "치과 예약", "청모모임!", "만난 지 1주년"])
          and sorted(p1["who"]) == sorted(["소영", "소영", "함께", "함께"])
          and all(b not in ("", "rgba(0, 0, 0, 0)") for b in p1["bars"]),
          (p1["who"], p1["texts"], p1["bars"]))
    check("「+ 일정 추가」 버튼은 그대로", "일정 추가" in p1["add"], p1["add"])

    # ==================================================================
    # 3. 그 패널에는 «×» 삭제 버튼이 없음 (IMG_4783)
    # ==================================================================
    check("일정 줄에 × 삭제 버튼 없음 (.cdp-ev .x 0개)", p1["xBtns"] == 0, p1["xBtns"])
    check("패널 안에 삭제 동작(delEvent)이 하나도 없음", p1["delAct"] == 0, p1["delAct"])
    check("줄 안에 아이콘(svg)도 없음 — 글자만", p1["xSvgs"] == 0, p1["xSvgs"])
    check("줄 안 버튼은 0개 (줄 전체가 «탭하면 수정»)", p1["rowDelBtn"] == 0, p1["rowDelBtn"])
    check("패널의 동작은 「일정 수정」·「일정 추가」 뿐",
          sorted(set(p1["acts"])) == ["addEvent", "editEvent"], p1["acts"])
    check("줄을 누르면 수정 시트가 열리도록 data-act=editEvent 그대로",
          p1["rowActs"] == ["editEvent"] * 4, p1["rowActs"])
    check("제목이 줄 오른쪽 끝까지 이어짐 — 삭제 버튼 자리가 비어 있지 않음",
          p1["titleRight"] is not None and p1["titleRight"] <= 20, p1["titleRight"])
    page.screenshot(path=os.path.join(SHOT, "cal-v55-no-x.png"))

    # ==================================================================
    # 4. 줄을 누르면 수정 시트 — 그 일정으로
    # ==================================================================
    page.locator("#s-cal .cdp-ev", has_text="성수 데이트").first.click()
    page.wait_for_timeout(720)
    sh = sheet_state(page)
    check("일정 줄을 누르면 수정 시트가 그 일정으로 열림 (「일정 저장」·제목·날짜)",
          sh["open"] and sh["hd"] == "일정 저장" and sh["title"] == "성수 데이트"
          and sh["start"] == TODAY, sh)
    page.locator("#sheet [data-close]").first.click()
    page.wait_for_timeout(420)

    # ==================================================================
    # 5. 다른 날짜를 골라도 × 없음
    # ==================================================================
    page.evaluate("""(ym) => {
      const w = document.getElementById('calScrollWrap');
      const s = document.querySelector('.cal-m[data-ym="' + ym + '"]');
      const wk = w.querySelector('.cal-week-stick');
      w.scrollTop = s.offsetTop - wk.offsetHeight;
    }""", MOVIE[:7])
    page.wait_for_timeout(320)
    page.locator("#s-cal .day[data-date='%s']" % MOVIE).click()
    page.wait_for_timeout(460)
    p2 = panel_state(page)
    check("%s(%s)를 고르면 패널이 그날로 — 「영화 보는 날」 · × 없음" % (md_label(MOVIE), dow_label(MOVIE)),
          p2["date"] == md_label(MOVIE) and p2["texts"] == ["영화 보는 날"]
          and p2["xBtns"] == 0 and p2["delAct"] == 0, p2)

    # ==================================================================
    # 6. 한 달 보기의 .daypanel 은 그대로 (× 로 삭제)
    # ==================================================================
    page.locator("#s-cal .cal-cont-btn").click()
    page.wait_for_timeout(900)
    d1 = daypanel_state(page)
    check("한 달 보기로 돌아오면 .daypanel 은 그대로 — 연속 스크롤 없음",
          d1["daypanel"] == 1 and d1["wrap"] == 0 and d1["n"] == 1, d1)    # 오늘(일정 4개짜리 날)로 돌아가 × 확인 — 다른 달을 보고 있으면 그 달로 한 번 넘깁니다
    if MOVIE[:7] != TODAY[:7]:
        page.locator("#s-cal .cal-arrow[data-act='calPrev']").click()
        page.wait_for_timeout(560)
    page.locator("#s-cal .day.today").first.click()
    page.wait_for_timeout(560)
    d2 = daypanel_state(page)
    check("한 달 보기 아래 목록에는 줄마다 × 삭제 버튼이 그대로 (4개)",
          d2["n"] == 4 and d2["xs"] == 4 and d2["xDel"] == 4, d2)
    before_n = d2["n"]
    first_title = d2["texts"][0]
    page.locator("#s-cal .daypanel .ev .x").first.click()
    page.wait_for_timeout(620)
    d3 = daypanel_state(page)
    check("그 × 를 누르면 일정이 지워짐 (한 달 보기의 삭제는 그대로 동작)",
          d3["n"] == before_n - 1 and first_title not in d3["texts"], (before_n, d3["n"], d3["texts"]))

    # ==================================================================
    # 7. 연속 달력을 켠 채로 «노트» 탭 — 달력이 남지 않음 (IMG_4784)
    # ==================================================================
    page.locator("#s-cal .cal-cont-btn").click()     # 다시 연속 보기
    page.wait_for_timeout(900)
    c2 = cal_cont_state(page)
    check("다시 켠 연속 보기가 정상", c2["cont"] and c2["btnOn"] is True, c2)

    tab(page, 2, 900)                                # 노트
    n1 = screen_state(page)
    check("노트 탭 — 달력(#s-cal)이 보이지 않음 (display none · 높이 0)",
          n1["cal"]["display"] == "none" and n1["cal"]["h"] == 0, n1["cal"])
    check("노트 탭 — 화면 가운데가 노트 내용 (#s-diary)",
          n1["diary"] and "active" in n1["diary"]["cls"] and n1["diary"]["h"] > 400
          and n1["hitIn"] == "s-diary", (n1["diary"], n1["hitIn"]))
    check("노트 탭 — 노트 화면이 화면 맨 위에서 시작 (달력에 밀리지 않음)",
          n1["diary"]["top"] <= 2, n1["diary"]["top"])
    check("노트 탭 — 다른 화면들도 숨김 (홈·사진첩·My)",
          n1["home"]["display"] == "none" and n1["photo"]["display"] == "none"
          and n1["set"]["display"] == "none",
          (n1["home"]["display"], n1["photo"]["display"], n1["set"]["display"]))
    check("노트 탭 — 바깥 스크롤 잠금(cal-lock)도 풀림",
          n1["screensOv"] != "hidden" and "cal-lock" not in n1["screensCls"],
          (n1["screensOv"], n1["screensCls"]))
    page.screenshot(path=os.path.join(SHOT, "cal-v55-note-tab.png"))

    for idx, name, key in [(0, "홈", "home"), (3, "사진첩", "photo"), (4, "My", "set")]:
        tab(page, idx, 900)
        s = screen_state(page)
        check(name + " 탭 — 달력(#s-cal)이 따라오지 않음",
              s["cal"]["display"] == "none" and s["cal"]["h"] == 0
              and "active" in s[key]["cls"], (s["cal"], s[key]["cls"]))

    # 다시 캘린더로 — v57 부터는 하단 「캘린더」 탭으로 들어오면 «한 달 보기» 부터 (IMG_4788)
    tab(page, 1, 900)
    c3 = cal_cont_state(page)
    r3 = page.evaluate("""() => {
      const el = document.getElementById('s-cal');
      return {display: getComputedStyle(el).display, h: Math.round(el.getBoundingClientRect().height),
              panel: document.querySelectorAll('#s-cal .cal-daypick').length,
              x: document.querySelectorAll('#s-cal .cal-daypick .x').length};
    }""")
    check("캘린더로 돌아오면 한 달 보기 (연속 스크롤 없음 · 달력 그리드 · 아래 일정 목록)",
          c3["cont"] is False and c3["btnOn"] is False and r3["display"] != "flex" and r3["h"] > 300
          and r3["panel"] == 0, (c3, r3))
    check("돌아온 한 달 보기에 연속 달력 아래 패널은 없음 (일정은 .daypanel 에서 × 로 삭제)",
          r3["x"] == 0 and daypanel_state(page)["daypanel"] == 1, r3["x"])

    # ==================================================================
    # 8. 다크 모드 (v57: 하단 탭으로 돌아온 화면은 한 달 보기라, 연속 보기를 다시 켜서 확인)
    # ==================================================================
    page.locator("#s-cal .cal-cont-btn").click()
    page.wait_for_timeout(900)
    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'dark'); }")
    page.wait_for_timeout(520)
    dk = page.evaluate("""() => {
      const p = document.querySelector('#s-cal .cal-daypick');
      return {panel: p ? getComputedStyle(p).backgroundColor : '',
              x: document.querySelectorAll('#s-cal .cal-daypick .x').length,
              n: document.querySelectorAll('#s-cal .cdp-ev').length};
    }""")
    check("다크 모드 — 패널이 어두운 바탕 · 일정 줄 그대로 · × 없음",
          dk["panel"] == "rgb(17, 17, 17)" and dk["n"] >= 1 and dk["x"] == 0, dk)
    page.evaluate("() => { document.documentElement.removeAttribute('data-mode'); }")
    page.wait_for_timeout(260)

    check("콘솔·페이지 오류 없음", not errs, errs[:5])
    browser.close()

print("")
if fails:
    print("FAILED %d — %s" % (len(fails), fails))
    raise SystemExit(1)
print("ALL PASS — v55")
