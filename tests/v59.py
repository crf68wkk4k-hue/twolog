"""투로그 v59 확인 — 사진첩 목록의 날짜 블록 위아래 간격을 촘촘하게(26px) + 기록 이름(타이틀) 얇은 글씨체.

1) 버전: sw.js 캐시 twolog-v60 · APP_VERSION v60 · My 탭 「버전 v60」 · 예전 v58 문자열 없음
2) 사진첩 목록 — 날짜 블록 사이 간격이 24~32px 로 촘촘함 (예전처럼 화면 높이에 맞춰 늘리지 않음)
   · --pday-gap = 26px · 실제 블록 사이 빈틈(rect)도 24~32px
3) 날짜가 3개(사용자 앨범과 같은 경우)면 세 블록이 화면 세로 가운데에 촘촘히 모임 (IMG_4798)
   · 위·아래 여백이 비슷함 · 잘려 걸친 날짜 없음 · 스크롤 없음
4) 날짜가 4개면 네 블록이 모두 온전히 보이고(잘린 날짜 없음) 간격은 그대로 촘촘
5) 날짜가 5개 이상 — 맨 아래(최근)로 열리며 화면에 보이는 날짜는 모두 온전,
   위·아래에 잘려 걸치는 날짜가 없음 · 위로 스크롤하면 지난 날짜가 차례로 올라옴
6) 날짜 2개 이하도 촘촘한 26px 그대로 가운데에 모임
7) 날짜 옆 기록 이름(.pday-tag)이 얇은 글씨체(font-weight 400) — 날짜(.pday-hd .d)는 800 그대로
8. 날짜 모아보기·사진 달력 보기에서는 맞춤 해제, 목록으로 돌아오면 다시 촘촘 맞춤
9) 다크 모드 · 콘솔/페이지 오류 0건
   · 스크린샷 photo-v59-tight-gap.png (3개) / photo-v59-many-bottom.png (여러 날짜, 맨 아래) / dark

    python3 tests/v59.py            # 스크린샷은 downloads/twolog-screens/ 에 저장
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


def tab(page, idx, wait=700):
    if idx == 4:
        # v61: 설정은 하단 탭이 아니라 홈 오른쪽 위 프로필 — 화면 이동으로 연다
        page.evaluate("() => window.__app.go('set')")
        page.wait_for_timeout(wait)
        return
    page.locator("#tabbar .tab").nth(idx).click()
    page.wait_for_timeout(wait)


PHOTO_STATE = """() => {
  const sec = document.getElementById('s-photo');
  const hdr = sec.querySelector('.hdr');
  const tb = document.getElementById('tabbar');
  const scr = document.getElementById('screens');
  const pdays = sec.querySelector('.pdays');
  const body = sec.querySelector('.pbody');
  const hb = hdr ? hdr.getBoundingClientRect().bottom : 0;
  const tt = tb.getBoundingClientRect().top;
  const ds = [...sec.querySelectorAll('.pday')].map(d => {
    const r = d.getBoundingClientRect();
    return { top: Math.round(r.top), bot: Math.round(r.bottom), h: Math.round(r.height),
             hd: (d.querySelector('.pday-hd') || {}).textContent || '',
             date: (d.querySelector('.pday-hd .d') || {}).textContent || '',
             inside: r.top >= hb - 1 && r.bottom <= tt + 1,
             seen: r.bottom > hb + 0.5 && r.top < tt - 0.5 };
  });
  const gaps = [];
  for (let i = 1; i < ds.length; i++) gaps.push(ds[i].top - ds[i - 1].bot);
  const tag = sec.querySelector('.pday-tag');
  const dateEl = sec.querySelector('.pday-hd .d');
  const cs = pdays ? getComputedStyle(pdays) : {};
  return {
    hb: Math.round(hb), tt: Math.round(tt), n: ds.length, days: ds, gaps: gaps,
    whole: ds.filter(d => d.inside).length,
    cut: ds.filter(d => d.seen && !d.inside).length,
    gap: pdays ? pdays.style.getPropertyValue('--pday-gap') : '',
    cssGap: cs.rowGap || '',
    padB: body ? getComputedStyle(body).paddingBottom : '',
    tagW: tag ? getComputedStyle(tag).fontWeight : '',
    tagTxt: tag ? tag.textContent.trim() : '',
    tagSize: tag ? getComputedStyle(tag).fontSize : '',
    dateW: dateEl ? getComputedStyle(dateEl).fontWeight : '',
    dateSize: dateEl ? getComputedStyle(dateEl).fontSize : '',
    cls: scr.className,
    scrollTop: Math.round(scr.scrollTop),
    maxScroll: Math.round(scr.scrollHeight - scr.clientHeight),
    dayView: !!sec.querySelector('.dgal'),
    calView: !!sec.querySelector('.pcal')
  };
}"""

# 사용자 앨범(IMG_4798)과 같은 3날짜 — 11월 21일 · 롯데 리조트 / 11월 22일 · 헝거게임 / 11월 29일 · 경주여행
SEED = """(a) => {
  const st = window.__app.state;
  const t = new Date();
  const day = n => { const d = new Date(t.getFullYear(), t.getMonth(), t.getDate() + n);
    return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); };
  const offs = [-10, -9, -2, -20, -30, -40];
  const names = a.names;
  st.photos.length = 0;
  for (let i = 0; i < a.n; i++) {
    for (let k = 0; k < 3; k++) {
      st.photos.push({ id: 'v59-' + i + '-' + k, date: day(offs[i]), album: names[i] || ('앨범' + i),
                       title: '', art: (i + k) % 12, capBg: '' });
    }
  }
  window.__app.rerender();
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
    check("예전 v58 문자열이 남아 있지 않음",
          "twolog-v58" not in sw and 'APP_VERSION = "v58"' not in app_js)

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(1000)
    tab(page, 4, 700)
    ver = page.evaluate("(document.querySelector('#s-set .app-ver') || {}).textContent || ''")
    check("My 탭 맨 위에 「버전 v60」", ver.strip() == "버전 v61", ver)

    # ==================================================================
    # 2. 사진첩 — 사용자 앨범과 같은 3날짜: 촘촘한 간격 + 화면 가운데
    # ==================================================================
    page.evaluate(SEED, {"n": 3, "names": ["롯데 리조트", "헝거게임", "경주여행"]})
    page.wait_for_timeout(500)
    tab(page, 3, 1400)
    ph = page.evaluate(PHOTO_STATE)
    check("3날짜 목록 — 날짜 블록 3개", ph["n"] == 3, ph["n"])
    check("v59: 날짜 사이 간격(--pday-gap)이 26px 로 촘촘", ph["gap"] == "26px", ph["gap"])
    check("v59: 실제 블록 사이 빈틈도 24~32px (예전처럼 늘어나지 않음)",
          len(ph["gaps"]) == 2 and all(24 <= g <= 32 for g in ph["gaps"]), ph["gaps"])
    check("가로 간격 계산도 26px (row-gap)", ph["cssGap"] == "26px", ph["cssGap"])
    check("3개 블록이 모두 온전히 보임 (잘린 날짜 0개)",
          ph["whole"] == 3 and ph["cut"] == 0,
          [(d["date"], d["top"], d["bot"]) for d in ph["days"]])
    top_slack = ph["days"][0]["top"] - ph["hb"]
    bot_slack = ph["tt"] - ph["days"][-1]["bot"]
    check("3개 묶음이 화면 세로 가운데에 모임 — 위·아래 여백이 비슷함",
          abs(top_slack - bot_slack) <= 30, (top_slack, bot_slack))
    check("3개면 스크롤 없음 (화면에 다 들어감)", ph["maxScroll"] <= 0, ph["maxScroll"])
    check("날짜 옆 기록 이름(.pday-tag)이 얇은 글씨체 400 (font-weight)",
          ph["tagW"] == "400", (ph["tagW"], ph["tagTxt"]))
    check("기록 이름 글씨 크기는 그대로 13px", ph["tagSize"] == "13px", ph["tagSize"])
    check("날짜(11월 21일)는 굵은 글씨 800 그대로",
          ph["dateW"] == "800" and ph["dateSize"] == "15px", (ph["dateW"], ph["dateSize"]))
    check("기록 이름이 날짜 옆에 그대로 붙어 있음 (· 롯데 리조트)",
          ph["tagTxt"] == "롯데 리조트" and "롯데 리조트" in ph["days"][0]["hd"],
          (ph["tagTxt"], ph["days"][0]["hd"]))
    page.screenshot(path=os.path.join(SHOT, "photo-v59-tight-gap.png"))

    # ==================================================================
    # 3. 날짜가 4개 — 네 블록 모두 온전히, 간격은 그대로 촘촘
    # ==================================================================
    page.evaluate(SEED, {"n": 4, "names": ["바닷가", "롯데 리조트", "헝거게임", "경주여행"]})
    page.wait_for_timeout(400)
    tab(page, 0, 500)
    tab(page, 3, 1300)
    p4 = page.evaluate(PHOTO_STATE)
    check("4날짜 목록 — 네 블록이 모두 온전히 보임",
          p4["whole"] == 4 and p4["cut"] == 0,
          [(d["date"], d["top"], d["bot"]) for d in p4["days"]])
    check("4날짜 — 간격은 그대로 24~32px", all(24 <= g <= 32 for g in p4["gaps"]), p4["gaps"])
    check("4날짜 — 잘린 날짜 없이 화면에 꼭 맞음 (맨 아래가 탭바 바로 위)",
          p4["days"][-1]["bot"] <= p4["tt"] + 1 and p4["tt"] - p4["days"][-1]["bot"] <= 60,
          (p4["days"][-1]["bot"], p4["tt"]))
    check("4날짜 — 기록 이름도 400", p4["tagW"] == "400", p4["tagW"])

    # ==================================================================
    # 4. 날짜가 5개 이상 — 맨 아래(최근)로 열리고, 잘려 걸친 날짜 없음
    # ==================================================================
    page.evaluate(SEED, {"n": 6, "names": ["성수, 낮가을", "바닷가", "롯데 리조트", "헝거게임", "경주여행", "제주"]})
    page.wait_for_timeout(400)
    tab(page, 0, 500)
    tab(page, 3, 1500)
    p6 = page.evaluate(PHOTO_STATE)
    check("6날짜 목록 — 맨 아래(가장 최근 날짜)로 열림",
          p6["maxScroll"] > 0 and p6["scrollTop"] >= p6["maxScroll"] - 48,
          (p6["scrollTop"], p6["maxScroll"]))
    check("6날짜 — 보이는 날짜는 모두 온전하고 위·아래로 잘린 날짜가 없음",
          p6["whole"] >= 3 and p6["cut"] == 0,
          [(d["date"], d["top"], d["bot"], d["inside"]) for d in p6["days"]])
    check("6날짜 — 맨 아래 날짜가 탭바 위에 온전히 보임",
          p6["days"][-1]["bot"] <= p6["tt"] + 1, (p6["days"][-1]["bot"], p6["tt"]))
    check("6날짜 — 간격은 그대로 촘촘 (24~32px)", all(24 <= g <= 32 for g in p6["gaps"]), p6["gaps"])
    page.screenshot(path=os.path.join(SHOT, "photo-v59-many-bottom.png"))

    # 위로 스크롤하면 지난 날짜가 차례로 올라옴 (잘리지 않고 온전히)
    page.evaluate("() => { document.getElementById('screens').scrollTop = 0; }")
    page.wait_for_timeout(700)
    up = page.evaluate(PHOTO_STATE)
    check("위로 스크롤하면 맨 위(가장 오래된) 날짜부터 정상 탐색",
          up["scrollTop"] <= 4 and abs(up["days"][0]["top"] - up["hb"]) <= 6,
          (up["scrollTop"], up["days"][0]))
    check("맨 위에서도 가장 오래된 날짜가 아이콘 줄 아래에 온전히 붙어 있음",
          up["days"][0]["inside"] and up["cut"] <= 1,
          [(d["date"], d["top"], d["bot"]) for d in up["days"] if d["seen"] and not d["inside"]])

    # ==================================================================
    # 5. 날짜 2개 이하 — 그대로 촘촘하게 가운데
    # ==================================================================
    page.evaluate(SEED, {"n": 2, "names": ["바닷가", "경주여행"]})
    page.wait_for_timeout(400)
    tab(page, 0, 500)
    tab(page, 3, 1200)
    p2 = page.evaluate(PHOTO_STATE)
    check("2날짜 목록 — 간격은 26px 그대로 (늘리지 않음)",
          p2["n"] == 2 and p2["gap"] == "26px" and all(24 <= g <= 32 for g in p2["gaps"]), p2["gaps"])
    check("2날짜 목록 — 두 블록이 화면 세로 가운데에 모임",
          abs((p2["days"][0]["top"] - p2["hb"]) - (p2["tt"] - p2["days"][-1]["bot"])) <= 30,
          (p2["days"][0]["top"] - p2["hb"], p2["tt"] - p2["days"][-1]["bot"]))

    # ==================================================================
    # 6. 날짜 모아보기 · 사진 달력 — 맞춤 해제, 목록으로 돌아오면 다시 촘촘
    # ==================================================================
    page.locator("#s-photo .pday-hd").first.click()
    page.wait_for_timeout(800)
    dv = page.evaluate(PHOTO_STATE)
    check("날짜 모아보기에서는 사진첩 맞춤(photo-snap) 해제",
          dv["dayView"] is True and "photo-snap" not in dv["cls"], (dv["dayView"], dv["cls"]))
    page.locator("#s-photo .dgal-back").first.click()
    page.wait_for_timeout(700)
    back = page.evaluate(PHOTO_STATE)
    check("목록으로 돌아오면 다시 촘촘 맞춤 (26px · photo-snap)",
          back["gap"] == "26px" and "photo-snap" in back["cls"], (back["gap"], back["cls"]))
    page.locator("#s-photo .pc-toggle").click()
    page.wait_for_timeout(800)
    cv = page.evaluate(PHOTO_STATE)
    check("사진 달력 보기에서도 맞춤 해제",
          cv["calView"] is True and "photo-snap" not in cv["cls"], (cv["calView"], cv["cls"]))
    page.locator("#s-photo .pc-toggle").click()
    page.wait_for_timeout(800)

    # ==================================================================
    # 7. 앱을 다시 열어도 그대로 · 다크 모드 · 오류
    # ==================================================================
    page.evaluate(SEED, {"n": 3, "names": ["롯데 리조트", "헝거게임", "경주여행"]})
    page.wait_for_timeout(400)
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(1200)
    tab(page, 3, 1400)
    re1 = page.evaluate(PHOTO_STATE)
    check("앱을 다시 열어도 날짜 간격 26px · 기록 이름 400",
          re1["gap"] == "26px" and re1["tagW"] == "400", (re1["gap"], re1["tagW"]))

    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'dark'); }")
    page.wait_for_timeout(700)
    dk = page.evaluate(PHOTO_STATE)
    check("다크 모드에서도 간격·얇은 기록 이름 그대로",
          dk["gap"] == "26px" and dk["tagW"] == "400" and dk["whole"] >= 3,
          (dk["gap"], dk["tagW"], dk["whole"]))
    page.screenshot(path=os.path.join(SHOT, "photo-v59-tight-gap-dark.png"))
    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'light'); }")
    page.wait_for_timeout(400)

    check("콘솔/페이지 오류 0건", not errs, errs[:4])

    browser.close()

print()
if fails:
    print("FAILED %d — %s" % (len(fails), fails))
    raise SystemExit(1)
print("ALL PASS — v59")
