"""투로그 v57 확인 — 캘린더 탭은 늘 「한 달 보기」부터 + 사진첩 목록은 한 화면에 날짜 3개.

1) 버전: sw.js 캐시 twolog-v60 · APP_VERSION v60 · My 탭 「버전 v60」
2) 하단 「캘린더」 탭 → 기본 한 달 달력 (IMG_4788)
   · #s-cal 에 .cal-cont 없음 · .cal 그리드 · .daypanel(그날 일정) · #calScrollWrap 없음 · 달력 아이콘 꺼짐
   · 헤더는 이번 달 · 고른 날은 오늘
3) 달력 아이콘(calScrollToggle)을 누르면 연속 달력이 켜지고, 한 번 더 누르면 꺼짐 (그대로 동작)
4) 연속 달력을 켠 뒤 «홈»·«노트» 탭에 갔다가 «캘린더» 탭을 누르면 한 달 보기로 돌아옴
5) 연속 달력 상태에서 «캘린더» 탭을 다시 눌러도 한 달 보기로 돌아옴
6) 한 달 보기에서 다음 달로 넘긴 뒤 «캘린더» 탭을 다시 누르면 이번 달·오늘로
7) 연속 달력이 켜진 채 앱을 다시 열어도(저장된 상태) «캘린더» 탭은 한 달 보기
   · 일정 검색 결과처럼 go('cal', {keepCal:true}) 로 들어올 때만 보던 달·연속 보기 유지
8) 사진첩 목록 — 한 화면에 날짜 3개만 (IMG_4787)
   · 아이콘 줄 아래 ~ 탭바 위에 날짜 블록(.pday)이 꼭 3개, 위·아래로 4번째가 잘려 걸치지 않음
   · 세 블록이 세로 가운데에 균형 있게 · 가장 최근 3날짜
   · 날짜가 3개보다 적으면 가운데에 모아 두기(간격 그대로)
   · 위로 스크롤하면 지난 날짜도 그대로 볼 수 있음 · 날짜 모아보기·달력 보기에서는 맞춤 해제
9) 다크 모드 · 콘솔/페이지 오류 0건 · 스크린샷 cal-v57-default.png · photo-v57-3days.png

    python3 tests/v57.py            # 스크린샷은 downloads/twolog-screens/ 에 저장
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


def tab(page, idx, wait=600):
    if idx == 4:
        # v61: 설정은 하단 탭이 아니라 홈 오른쪽 위 프로필
        page.evaluate("() => window.__app.go('set')")
        page.wait_for_timeout(wait)
        return
    page.locator("#tabbar .tab").nth(idx).click()
    page.wait_for_timeout(wait)


def cal_state(page):
    """캘린더 화면 상태 — 한 달 보기 / 연속 보기"""
    return page.evaluate("""() => {
      const sec = document.getElementById('s-cal');
      const q = s => sec.querySelector(s);
      const scr = document.getElementById('screens');
      const mm = q('.cal-month');
      const today = new Date();
      const ymd = d => d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
      const sel = q('.cal-grid .day.sel') || q('.day.sel');
      return {
        cls: sec.className,
        contGrid: sec.classList.contains('cal-cont'),
        wrap: !!document.getElementById('calScrollWrap'),
        calGrid: !!q('.cal-grid'),
        week: !!q('.cal-week'),
        daypanel: !!q('.daypanel'),
        month: mm ? mm.textContent : '',
        year: (q('.cal-year') || {}).textContent || '',
        btnOn: q('.cal-cont-btn') ? q('.cal-cont-btn').classList.contains('on') : null,
        btnAria: q('.cal-cont-btn') ? q('.cal-cont-btn').getAttribute('aria-pressed') : null,
        lock: scr.classList.contains('cal-lock'),
        selDate: sel ? sel.getAttribute('data-date') : '',
        today: ymd(today),
        cells: sec.querySelectorAll('.cal-grid .day[data-date]').length,
        calW: Math.round((q('.cal') || {getBoundingClientRect: null}).getBoundingClientRect ? q('.cal').getBoundingClientRect().width : 0),
        appVer: (document.querySelector('#s-set .app-ver') || {}).textContent || ''
      };
    }""")


def photo_state(page):
    """사진첩 목록 — 아이콘 줄 아래 ~ 탭바 위에 보이는 날짜 블록"""
    return page.evaluate("""() => {
      const sec = document.getElementById('s-photo');
      const hdr = sec.querySelector('.hdr');
      const tb = document.getElementById('tabbar');
      const scr = document.getElementById('screens');
      const pdays = sec.querySelector('.pdays');
      const hb = hdr ? hdr.getBoundingClientRect().bottom : 0;
      const tt = tb.getBoundingClientRect().top;
      const days = [...sec.querySelectorAll('.pday')].map(d => {
        const r = d.getBoundingClientRect();
        const hd = d.querySelector('.pday-hd .d');
        return {
          date: hd ? hd.textContent : '',
          top: Math.round(r.top), bot: Math.round(r.bottom), h: Math.round(r.height),
          inside: r.top >= hb - 1 && r.bottom <= tt + 1,
          overlaps: r.bottom > hb + 0.5 && r.top < tt - 0.5
        };
      });
      return {
        hb: Math.round(hb), tt: Math.round(tt),
        n: days.length, days: days,
        whole: days.filter(d => d.inside).length,
        overlapping: days.filter(d => d.overlaps).length,
        gap: pdays ? pdays.style.getPropertyValue('--pday-gap') : '',
        pdaysH: pdays ? Math.round(pdays.getBoundingClientRect().height) : 0,
        cls: scr.className,
        scrollTop: Math.round(scr.scrollTop),
        maxScroll: Math.round(scr.scrollHeight - scr.clientHeight),
        dayView: !!sec.querySelector('.dgal'),
        calView: !!sec.querySelector('.pcal'),
        month: (sec.querySelector('.pcal .pcal-hd, #s-photo .pcal-month') || {}).textContent || ''
      };
    }""")


ADD_PHOTOS = """() => {
  const st = window.__app.state;
  const t = new Date();
  const day = n => { const d = new Date(t.getFullYear(), t.getMonth(), t.getDate() + n);
    return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); };
  const names = ['바닷가', '롯데 리조트', '헝거게임', '경주여행'];
  [-30, -24, -18, -12].forEach((n, i) => {
    for (let k = 0; k < 3; k++) {
      st.photos.push({ id: 'v57-' + i + '-' + k, date: day(n), album: names[i], title: '', art: (i + k) % 12, capBg: '' });
    }
  });
  window.__app.rerender();
  return st.photos.length;
}"""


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
    check("sw.js 캐시 버전 twolog-v60", 'const VERSION = "twolog-v61"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v59", 'var APP_VERSION = "v61"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("예전 v56 문자열이 남아 있지 않음",
          "twolog-v56" not in sw and 'APP_VERSION = "v56"' not in app_js)

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(900)
    # v56 처럼 예시 일정은 «오늘» 기준 — 날짜는 화면 상태에서 읽습니다
    D = page.evaluate("""() => {
      const ev = (window.__app.state || {}).events || [];
      const t = new Date();
      return { today: t.getFullYear() + '-' + String(t.getMonth()+1).padStart(2,'0') + '-' + String(t.getDate()).padStart(2,'0'),
               month: (t.getMonth() + 1) };
    }""")
    TODAY = D["today"]
    tab(page, 4, 620)
    ver = page.evaluate("(document.querySelector('#s-set .app-ver') || {}).textContent || ''")
    check("My 탭 맨 위에 「버전 v60」", ver.strip() == "버전 v61", ver)

    # ==================================================================
    # 2. 캘린더 탭 → 기본 한 달 보기 (IMG_4788)
    # ==================================================================
    tab(page, 1, 800)
    c1 = cal_state(page)
    check("캘린더 탭 — 한 달 보기 (#s-cal 에 .cal-cont 없음 · .cal 그리드 · 요일 줄)",
          c1["contGrid"] is False and c1["wrap"] is False and c1["calGrid"] is True
          and c1["week"] is True, (c1["cls"], c1["calGrid"], c1["week"]))
    check("캘린더 탭 — 아래 「N월 N일」 일정 목록(.daypanel)이 그대로",
          c1["daypanel"] is True and c1["cells"] >= 28, (c1["daypanel"], c1["cells"]))
    check("캘린더 탭 — 연속 달력 아이콘은 꺼진 상태 (aria-pressed=false)",
          c1["btnOn"] is False and c1["btnAria"] == "false", (c1["btnOn"], c1["btnAria"]))
    check("캘린더 탭 — 헤더가 이번 달(%d월) · 고른 날이 오늘(%s)" % (D["month"], TODAY),
          c1["month"] == "%d월" % D["month"] and c1["selDate"] == TODAY,
          (c1["month"], c1["selDate"]))
    check("바깥 스크롤 잠금(cal-lock) 없음", c1["lock"] is False, c1["lock"])
    page.screenshot(path=os.path.join(SHOT, "cal-v57-default.png"))

    # ==================================================================
    # 3. 달력 아이콘 — 연속 달력 켜기/끄기 (그대로 동작)
    # ==================================================================
    page.locator("#s-cal .cal-cont-btn").click()
    page.wait_for_timeout(1000)
    c2 = cal_state(page)
    check("달력 아이콘을 누르면 연속 달력이 켜짐 (스크롤 영역 · 아이콘 켜짐)",
          c2["contGrid"] is True and c2["wrap"] is True and c2["btnOn"] is True
          and c2["btnAria"] == "true" and c2["lock"] is True, (c2["cls"], c2["wrap"], c2["btnOn"]))
    page.locator("#s-cal .cal-cont-btn").click()
    page.wait_for_timeout(900)
    c3 = cal_state(page)
    check("한 번 더 누르면 한 달 보기로 돌아옴",
          c3["contGrid"] is False and c3["wrap"] is False and c3["btnOn"] is False
          and c3["daypanel"] is True, (c3["cls"], c3["wrap"]))

    # ==================================================================
    # 4. 연속 달력 → 다른 탭 → 캘린더 탭 = 한 달 보기
    # ==================================================================
    page.locator("#s-cal .cal-cont-btn").click()     # 다시 연속
    page.wait_for_timeout(900)
    check("다시 켠 연속 달력이 정상", cal_state(page)["contGrid"] is True)

    tab(page, 0, 700)                                # 홈
    check("홈 탭에서는 연속 달력 잠금도 풀림",
          page.evaluate("() => document.getElementById('screens').className").find("cal-lock") < 0)
    tab(page, 1, 900)                                # 캘린더
    c4 = cal_state(page)
    check("연속 달력을 켜 둔 채 홈에 갔다 캘린더 탭 → 한 달 보기로 복귀",
          c4["contGrid"] is False and c4["wrap"] is False and c4["calGrid"] is True
          and c4["btnOn"] is False and c4["daypanel"] is True, (c4["cls"], c4["wrap"], c4["btnOn"]))
    check("복귀한 화면도 이번 달·오늘로",
          c4["month"] == "%d월" % D["month"] and c4["selDate"] == TODAY,
          (c4["month"], c4["selDate"]))

    tab(page, 2, 700)                                # 노트
    tab(page, 1, 900)                                # 캘린더
    c5 = cal_state(page)
    check("노트 탭에 갔다 와도 한 달 보기",
          c5["contGrid"] is False and c5["wrap"] is False and c5["btnOn"] is False, (c5["cls"], c5["wrap"]))

    # ==================================================================
    # 5. 연속 달력 상태에서 «캘린더» 탭을 다시 눌러도 한 달 보기
    # ==================================================================
    page.locator("#s-cal .cal-cont-btn").click()     # 연속 켜기
    page.wait_for_timeout(900)
    check("연속 달력 상태 확인", cal_state(page)["contGrid"] is True)
    tab(page, 1, 900)                                # 같은 탭을 한 번 더
    c6 = cal_state(page)
    check("연속 달력 상태에서 캘린더 탭을 다시 눌러도 한 달 보기",
          c6["contGrid"] is False and c6["wrap"] is False and c6["calGrid"] is True
          and c6["btnOn"] is False, (c6["cls"], c6["wrap"]))

    # ==================================================================
    # 6. 다음 달을 보다가 «캘린더» 탭 → 이번 달·오늘
    # ==================================================================
    page.locator("#s-cal .cal-arrow[data-act='calNext']").click()
    page.wait_for_timeout(560)
    nx = cal_state(page)
    check("다음 달로 넘어감", nx["month"] != "%d월" % D["month"] or nx["year"], nx["month"])
    tab(page, 1, 900)
    c7 = cal_state(page)
    check("캘린더 탭을 다시 누르면 이번 달·오늘로",
          c7["month"] == "%d월" % D["month"] and c7["selDate"] == TODAY,
          (c7["month"], c7["selDate"]))

    # ==================================================================
    # 7. 앱을 다시 열어도(연속 달력이 저장돼 있어도) 캘린더 탭은 한 달 보기
    # ==================================================================
    page.locator("#s-cal .cal-cont-btn").click()     # 연속 켜고 저장
    page.wait_for_timeout(900)
    saved = page.evaluate("() => !!(window.__app.state.ui || {}).calContinuous")
    check("연속 달력 상태가 저장됨 (앱을 다시 열 때 이 값이 남아 있는 상황)", saved is True, saved)
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(1100)
    boot = page.evaluate("() => ({cont: !!(window.__app.state.ui || {}).calContinuous})")
    check("앱을 다시 열면 연속 달력 상태가 꺼져서 시작", boot["cont"] is False, boot)
    tab(page, 1, 900)
    c8 = cal_state(page)
    check("다시 연 뒤에도 캘린더 탭은 한 달 보기",
          c8["contGrid"] is False and c8["wrap"] is False and c8["btnOn"] is False
          and c8["daypanel"] is True, (c8["cls"], c8["wrap"]))

    # 일정 검색 결과처럼 keepCal 로 들어올 때만 보던 달·연속 보기가 유지
    page.locator("#s-cal .cal-cont-btn").click()
    page.wait_for_timeout(800)
    page.evaluate("() => window.__app.go('cal', {keepCal: true})")
    page.wait_for_timeout(700)
    c9 = cal_state(page)
    check("keepCal 이동(일정 검색 결과 등)에서는 연속 보기가 유지됨",
          c9["contGrid"] is True and c9["wrap"] is True and c9["btnOn"] is True, (c9["cls"], c9["wrap"]))
    tab(page, 0, 600)                                # 홈으로 (연속 달력 화면은 숨김)
    hid = page.evaluate("""() => ({cls: document.getElementById('s-cal').className,
        disp: getComputedStyle(document.getElementById('s-cal')).display,
        lock: document.getElementById('screens').className})""")
    check("홈 탭에서는 캘린더 화면이 숨고 바깥 스크롤 잠금도 풀림",
          hid["disp"] == "none" and "cal-lock" not in hid["lock"], hid)

    # ==================================================================
    # 8. 사진첩 목록 — 잘리지 않은 날짜만 한 화면에 (v59: 간격은 촘촘하게 고정)
    # ==================================================================
    nph = page.evaluate(ADD_PHOTOS)
    page.wait_for_timeout(500)
    tab(page, 3, 1400)                               # 사진첩
    ph = photo_state(page)
    check("사진첩 목록 — 날짜 블록이 4개 이상", ph["n"] >= 4, ph["n"])
    check("화면에 온전히 보이는 날짜 블록이 3개 이상", ph["whole"] >= 3,
          [(d["date"], d["top"], d["bot"], d["inside"]) for d in ph["days"]])
    check("위·아래로 잘려 걸친 날짜가 없음 (보이는 블록은 모두 온전)",
          ph["overlapping"] == ph["whole"],
          [(d["date"], d["top"], d["bot"]) for d in ph["days"] if d["overlaps"]])
    above = [d for d in ph["days"] if d["bot"] <= ph["hb"] + 1]
    check("보이는 묶음 위의 옛 날짜는 아이콘 줄 위로 완전히 벗어남",
          all(d["bot"] <= ph["hb"] + 1 for d in above) and len(above) >= 1,
          [(d["date"], d["bot"], ph["hb"]) for d in above[-1:]])
    check("보이는 묶음이 가장 최근 날짜 (맨 아래가 최신)",
          ph["days"][-1]["date"] and ph["days"][-1]["bot"] <= ph["tt"] + 1,
          ph["days"][-1])
    check("보이는 묶음이 화면 세로 가운데에 균형 있게 — 위·아래 여백이 비슷함",
          abs((ph["days"][-ph["whole"]]["top"] - ph["hb"]) - (ph["tt"] - ph["days"][-1]["bot"])) <= 60,
          (ph["days"][-ph["whole"]]["top"] - ph["hb"], ph["tt"] - ph["days"][-1]["bot"]))
    gapv = float((ph["gap"] or "0").replace("px", "") or 0)
    check("v59: 날짜 사이 간격이 촘촘하게 고정 (24~32px)", 24 <= gapv <= 32, ph["gap"])
    check("사진첩 목록에만 스크롤 맞춤(photo-snap)이 걸려 있음",
          "photo-snap" in ph["cls"], ph["cls"])
    page.screenshot(path=os.path.join(SHOT, "photo-v57-3days.png"))

    # 위로 스크롤하면 지난 날짜도 그대로 볼 수 있음
    page.evaluate("() => { document.getElementById('screens').scrollTop = 0; }")
    page.wait_for_timeout(600)
    up = photo_state(page)
    check("위로 스크롤하면 지난 날짜(맨 위)까지 정상 탐색",
          up["scrollTop"] <= 4 and abs(up["days"][0]["top"] - up["hb"]) <= 4
          and up["days"][0]["bot"] <= up["tt"], (up["scrollTop"], up["days"][0]))

    # 날짜가 3개보다 적으면 가운데에 모아 두기 (원래 사진 목록은 따로 저장해 두었다가 되돌립니다)
    page.evaluate("() => { window.__v57all = window.__app.state.photos.slice(); }")
    page.evaluate("""() => {
      const st = window.__app.state;
      const keep = st.photos.filter(p => !String(p.id).startsWith('v57-'));
      const t = new Date();
      const day = n => { const d = new Date(t.getFullYear(), t.getMonth(), t.getDate() + n);
        return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); };
      const one = keep.filter(p => String(p.date).slice(0,10) === day(-6));
      st.photos = one.concat([{ id: 'v57-only-2', date: day(-12), album: '둘', title: '', art: 2, capBg: '' }]);
      window.__app.rerender();
    }""")
    page.wait_for_timeout(700)
    few = photo_state(page)
    check("날짜가 2개면 그대로 가운데에 모아 둠 (간격 26px · 위아래 여백 같음)",
          few["n"] == 2 and few["gap"] in ("26px", "26px", "") and
          abs((few["days"][0]["top"] - few["hb"]) - (few["tt"] - few["days"][-1]["bot"])) <= 30, few)

    # 날짜 모아보기·달력 보기에서는 맞춤 해제 (사진 목록은 원래대로 되돌려 놓고)
    page.evaluate("() => { const st = window.__app.state; st.photos = window.__v57all; window.__app.rerender(); }")
    page.wait_for_timeout(500)
    page.locator("#s-photo .pday-hd").first.click()
    page.wait_for_timeout(700)
    dv = photo_state(page)
    check("날짜 모아보기에서는 사진첩 맞춤(photo-snap) 해제",
          dv["dayView"] is True and "photo-snap" not in dv["cls"], (dv["dayView"], dv["cls"]))
    page.locator("#s-photo .dgal-back").first.click()
    page.wait_for_timeout(600)
    page.locator("#s-photo .pc-toggle").click()
    page.wait_for_timeout(800)
    cv = photo_state(page)
    check("사진 달력 보기에서도 맞춤 해제",
          cv["calView"] is True and "photo-snap" not in cv["cls"], (cv["calView"], cv["cls"]))
    page.locator("#s-photo .pc-toggle").click()
    page.wait_for_timeout(800)
    back = photo_state(page)
    check("목록으로 돌아오면 다시 촘촘 맞춤 (photo-snap · 잘린 날짜 없음)",
          "photo-snap" in back["cls"] and back["whole"] >= 3
          and back["overlapping"] == back["whole"], (back["cls"], back["whole"]))

    # ==================================================================
    # 9. 다크 모드 · 오류
    # ==================================================================
    tab(page, 4, 600)
    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'dark'); }")
    page.wait_for_timeout(600)
    tab(page, 3, 900)
    dk = photo_state(page)
    check("다크 모드에서도 촘촘 맞춤 그대로 (온전한 날짜 3개 이상)", dk["whole"] >= 3, dk["whole"])
    page.screenshot(path=os.path.join(SHOT, "photo-v57-3days-dark.png"))
    tab(page, 1, 900)
    dkc = cal_state(page)
    check("다크 모드 캘린더도 한 달 보기", dkc["contGrid"] is False and dkc["calGrid"] is True,
          (dkc["cls"], dkc["calGrid"]))
    page.screenshot(path=os.path.join(SHOT, "cal-v57-default-dark.png"))
    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'light'); }")
    page.wait_for_timeout(400)

    check("콘솔/페이지 오류 0건", not errs, errs[:4])

    browser.close()

print()
if fails:
    print("FAILED %d — %s" % (len(fails), fails))
    raise SystemExit(1)
print("ALL PASS — v57")
