"""투로그 v58 확인 — 홈 위젯 설정(켜기/끄기·순서) + My 탭 개편(가로 커플 · 프로필·기념일 · 잠금·보관).

1) 버전: sw.js 캐시 twolog-v60 · APP_VERSION v60 · My 탭 「버전 v60」
2) 홈 위젯 설정 열기 — 홈 오른쪽 위 톱니바퀴(data-act="openHomeWidgets") → 「홈 위젯 설정」 시트
   · 위젯 5종(디데이 · 기념일 / 다가오는 일정 / 이번 달 지출 / 최근 사진 / 미완료 투두)
   · 기본은 «디데이 · 기념일»·«다가오는 일정»만 켜짐
3) 위젯 켜기 — 「이번 달 지출」·「최근 사진」을 켜면 홈에 바로 나타남
4) 순서 바꾸기 — ↑/↓ 를 누르면 시트 줄 순서와 홈 위젯 순서가 함께 바뀜
5) 앱을 다시 열어도(새로고침) 켜 둔 위젯·순서가 그대로 (localTheme.homeWidgets)
6) 홈 D-day 카드에서 프로필/기념일 편집 연필·누르기(data-act="editDday")가 사라짐
7) 위젯을 누르면 그 기록으로 — 지출 카드 → 노트(지출·정산), 사진 → 사진첩, 투두 → 노트
8) My 탭 — 「계정 및 커플 연결」이 가로 배치 (내 프사·이름 / 가운데 🤎 / 상대 프사·이름)
   · 커플 카드 바로 아래 「프로필 · 기념일 설정」 → 기존 「프로필 편집」·「기념일」 시트
   · 「동기화」 카드와 「폰에 있던 기록」 카드가 사라짐
   · 「잠금 · 보관」·「꾸미기」·「알림 설정」 유지, 잠금 · 보관 시트에 기록 PDF 보내기·화면 잠금
9) 다크 모드 · 콘솔/페이지 오류 0건
   · 스크린샷 home-v58-widgets-default / home-v58-widget-sheet /
     home-v58-widgets-custom / my-v58-profile-btn (+ dark 2장)

    python3 tests/v58.py            # 스크린샷은 downloads/twolog-screens/ 에 저장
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


def tab(page, idx, wait=650):
    page.locator("#tabbar .tab").nth(idx).click()
    page.wait_for_timeout(wait)


HOME_STATE = """() => {
  const home = document.getElementById('s-home');
  const brand = home.querySelector('.brand');
  const btns = [...home.querySelectorAll('.brand .icon-btn')].map(b => ({
    act: b.getAttribute('data-act'), aria: b.getAttribute('aria-label')
  }));
  const ws = [...home.querySelectorAll('.hw-w')].map(w => w.getAttribute('data-hw'));
  const dd = home.querySelector('.dday');
  return {
    btns: btns,
    gear: !!home.querySelector('[data-act="openHomeWidgets"]'),
    widgets: ws,
    dday: !!dd,
    ddayEdit: home.querySelectorAll('[data-act="editDday"]').length,
    ddayPencil: home.querySelectorAll('.dday-edit').length,
    secs: [...home.querySelectorAll('.sec h2')].map(h => h.textContent),
    ver: (document.querySelector('#s-set .app-ver') || {}).textContent || ''
  };
}"""

SHEET_STATE = """() => {
  const sh = document.getElementById('sheet');
  const rows = [...sh.querySelectorAll('.hw-row')].map(r => ({
    id: r.getAttribute('data-hwrow'),
    t: (r.querySelector('.hw-t') || {}).textContent || '',
    d: (r.querySelector('.hw-d') || {}).textContent || '',
    on: (r.querySelector('.hw-tg') || {}).classList ? r.querySelector('.hw-tg').classList.contains('on') : null,
    pressed: (r.querySelector('.hw-tg') || {}).getAttribute ? r.querySelector('.hw-tg').getAttribute('aria-pressed') : '',
    up: !!r.querySelector('[data-act="hwMove"][data-dir="-1"]'),
    down: !!r.querySelector('[data-act="hwMove"][data-dir="1"]')
  }));
  return {
    open: document.getElementById('sheetWrap').classList.contains('open'),
    head: (sh.querySelector('.sheet-hd h2') || {}).textContent || '',
    sub: (sh.querySelector('.sheet-sub') || {}).textContent || '',
    rows: rows,
    reset: !!sh.querySelector('[data-act="hwReset"]'),
    text: sh.innerText
  };
}"""

MY_STATE = """() => {
  const set = document.getElementById('s-set');
  const sides = [...set.querySelectorAll('.cc-side')];
  const heart = set.querySelector('.cc-heart');
  const box = e => { const r = e.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), right: Math.round(r.right), bottom: Math.round(r.bottom)}; };
  const av = e => e.querySelector('.cc-av');
  return {
    text: set.innerText,
    sides: sides.map(s => ({
      who: s.getAttribute('data-who') || '', act: s.getAttribute('data-act'),
      nm: (s.querySelector('.cc-nm') || {}).textContent || '',
      box: box(s), av: av(s) ? box(av(s)) : null,
      avRound: av(s) ? getComputedStyle(av(s)).borderRadius : ''
    })),
    heart: heart ? { text: heart.textContent.trim(), box: box(heart), act: heart.getAttribute('data-act') } : null,
    join: !!set.querySelector('.cc-join'),
    card: !!set.querySelector('.couple-card'),
    linked: (set.querySelector('.couple-card') || {}).getAttribute ? set.querySelector('.couple-card').getAttribute('data-linked') : '',
    setBtn: !!set.querySelector('[data-act="openDday"]'),
    syncCard: set.querySelectorAll('[data-act="syncNow"]').length,
    importBtn: set.querySelectorAll('[data-act="importLocal"]').length,
    hasSync: set.innerText.indexOf('지금 동기화') >= 0,
    hasLocalHist: set.innerText.indexOf('폰에 있던') >= 0 || set.innerText.indexOf('예전 기록 가져오기') >= 0,
    lockArchive: !!set.querySelector('[data-act="lockArchiveSheet"]'),
    theme: !!set.querySelector('[data-act="openThemeManager"]'),
    notif: !!set.querySelector('[data-act="openNotifSheet"]'),
    logout: !!set.querySelector('[data-act="logout"]'),
    sections: [...set.querySelectorAll('.sec h2')].map(h => h.textContent),
    h1: (set.querySelector('.hdr h1') || {}).textContent || '',
    tabs: [...document.querySelectorAll('#tabbar .tab')].map(t => t.innerText.trim()),
    ver: (set.querySelector('.app-ver') || {}).textContent || ''
  };
}"""


ADD_EXPENSE = """() => {
  const st = window.__app.state;
  const t = new Date();
  const day = n => { const d = new Date(t.getFullYear(), t.getMonth(), t.getDate() + n);
    return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); };
  /* 이번 달 안에서만 — 달 첫날에 시험해도 지난달로 넘어가지 않게 */
  const off = n => -Math.min(n, t.getDate() - 1);
  st.lists.push({ id: 'v58-exp', title: '우리 가계부', emoji: '', kind: 'expense', items: [
    { id: 'v58-x1', date: day(off(1)), amount: 42000, cat: '식비', txType: 'expense', who: 'both', memo: '성수 파스타' },
    { id: 'v58-x2', date: day(off(2)), amount: 12800, cat: '교통', txType: 'expense', who: 'me', memo: '택시' },
    { id: 'v58-x3', date: day(off(3)), amount: 26500, cat: '생활용품', txType: 'expense', who: 'you', memo: '장보기' },
    { id: 'v58-x4', date: day(off(4)), amount: 210000, cat: '여행', txType: 'expense', who: 'both', memo: '제주 숙소' },
    { id: 'v58-x5', date: day(off(2)), amount: 400000, cat: '입금', txType: 'deposit', who: 'me', memo: '생활비' },
    { id: 'v58-x6', date: day(off(2)), amount: 300000, cat: '입금', txType: 'deposit', who: 'you', memo: '생활비' }
  ] });
  window.__app.rerender();
  return st.lists.length;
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
    check("sw.js 캐시 버전 twolog-v60", 'const VERSION = "twolog-v61"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v59", 'var APP_VERSION = "v61"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("예전 v57 문자열이 남아 있지 않음",
          "twolog-v57" not in sw and 'APP_VERSION = "v57"' not in app_js)

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(1000)
    page.evaluate(ADD_EXPENSE)
    page.wait_for_timeout(500)

    # ==================================================================
    # 2. 홈 기본 상태 — 톱니바퀴 설정 버튼 + 기본 위젯 2개
    # ==================================================================
    h0 = page.evaluate(HOME_STATE)
    check("홈 오른쪽 위에 톱니바퀴 설정 버튼 (data-act=openHomeWidgets · aria-label=홈 위젯 설정)",
          h0["gear"] is True and [b["act"] for b in h0["btns"]] == ["toggleMode", "openTheme", "openHomeWidgets"],
          h0["btns"])
    check("기본 홈 위젯은 「디데이 · 기념일」·「다가오는 일정」 두 개 (순서대로)",
          h0["widgets"] == ["dday", "sched"], h0["widgets"])
    check("홈 D-day 카드에 편집 연필·누르기(editDday)가 없음",
          h0["dday"] is True and h0["ddayEdit"] == 0 and h0["ddayPencil"] == 0,
          (h0["ddayEdit"], h0["ddayPencil"]))
    page.screenshot(path=os.path.join(SHOT, "home-v58-widgets-default.png"))

    # ==================================================================
    # 3. 「홈 위젯 설정」 시트
    # ==================================================================
    page.locator('#s-home [data-act="openHomeWidgets"]').click()
    page.wait_for_timeout(650)
    s0 = page.evaluate(SHEET_STATE)
    check("톱니바퀴를 누르면 「홈 위젯 설정」 시트가 열림",
          s0["open"] is True and s0["head"] == "홈 위젯 설정", (s0["open"], s0["head"]))
    check("위젯 5종이 이름·설명과 함께 보임",
          [r["id"] for r in s0["rows"]] == ["dday", "sched", "expense", "photo", "todo"]
          and all(r["t"] and r["d"] for r in s0["rows"]),
          [(r["id"], r["t"], r["d"]) for r in s0["rows"]])
    check("기본값 — 디데이·일정만 켜짐(aria-pressed true), 나머지는 꺼짐",
          [r["pressed"] for r in s0["rows"]] == ["true", "true", "false", "false", "false"],
          [(r["id"], r["pressed"], r["on"]) for r in s0["rows"]])
    check("줄마다 ↑·↓ 순서 버튼이 있음",
          all(r["up"] and r["down"] for r in s0["rows"]), s0["rows"][:2])
    check("「기본값으로 되돌리기」 버튼이 있음", s0["reset"] is True)
    page.screenshot(path=os.path.join(SHOT, "home-v58-widget-sheet.png"))

    # ==================================================================
    # 4. 위젯 켜기 → 홈에 바로 반영
    # ==================================================================
    page.locator('#sheet .hw-row[data-hwrow="expense"] [data-act="hwToggle"]').click()
    page.wait_for_timeout(350)
    page.locator('#sheet .hw-row[data-hwrow="photo"] [data-act="hwToggle"]').click()
    page.wait_for_timeout(450)
    s1 = page.evaluate(SHEET_STATE)
    mid = {r["id"]: r["pressed"] for r in s1["rows"]}
    check("「이번 달 지출」·「최근 사진」을 켜면 시트 토글이 켜짐으로 바뀜",
          mid.get("expense") == "true" and mid.get("photo") == "true", mid)
    h1 = page.evaluate(HOME_STATE)
    check("시트를 닫지 않아도 홈에 지출·사진 위젯이 바로 나타남",
          h1["widgets"] == ["dday", "sched", "expense", "photo"], h1["widgets"])
    check("지출 위젯에 이번 달 함께 쓴 돈·잔액이 보임",
          "이번 달 지출" in " ".join(h1["secs"]) and "잔액" in page.locator("#s-home .hw-exp").inner_text(),
          page.locator("#s-home .hw-exp").inner_text())
    check("사진 위젯은 최근 사진 3장", page.locator("#s-home .hw-ph").count() == 3,
          page.locator("#s-home .hw-ph").count())

    # ==================================================================
    # 5. 순서 바꾸기 (↑/↓) → 홈에 바로 반영
    # ==================================================================
    page.locator('#sheet .hw-row[data-hwrow="photo"] [data-act="hwMove"][data-dir="-1"]').click()
    page.wait_for_timeout(400)
    s2 = page.evaluate(SHEET_STATE)
    check("「최근 사진」 줄에서 ↑ 를 누르면 시트 줄 순서가 한 칸 올라감",
          [r["id"] for r in s2["rows"]] == ["dday", "sched", "photo", "expense", "todo"],
          [r["id"] for r in s2["rows"]])
    h2 = page.evaluate(HOME_STATE)
    check("홈 위젯도 같은 순서로 바로 바뀜",
          h2["widgets"] == ["dday", "sched", "photo", "expense"], h2["widgets"])
    page.locator('#sheet .hw-row[data-hwrow="dday"] [data-act="hwMove"][data-dir="1"]').click()
    page.wait_for_timeout(400)
    h3 = page.evaluate(HOME_STATE)
    check("↓ 도 동작 — 디데이를 한 칸 내리면 일정이 맨 위로",
          h3["widgets"] == ["sched", "dday", "photo", "expense"], h3["widgets"])
    page.locator('#sheet .hw-row[data-hwrow="dday"] [data-act="hwMove"][data-dir="-1"]').click()
    page.wait_for_timeout(400)
    h4 = page.evaluate(HOME_STATE)
    check("다시 ↑ 로 올리면 원래 순서로",
          h4["widgets"] == ["dday", "sched", "photo", "expense"], h4["widgets"])
    # 화면 확인용 — 지출·사진을 일정 위로 옮겨 한 화면에 담기게
    for _ in range(2):
        page.locator('#sheet .hw-row[data-hwrow="expense"] [data-act="hwMove"][data-dir="-1"]').click()
        page.wait_for_timeout(300)
    page.locator('#sheet .hw-row[data-hwrow="photo"] [data-act="hwMove"][data-dir="-1"]').click()
    page.wait_for_timeout(400)
    h4b = page.evaluate(HOME_STATE)
    check("↑ 를 여러 번 눌러도 차례대로 올라감 (디데이 → 지출 → 사진 → 일정)",
          h4b["widgets"] == ["dday", "expense", "photo", "sched"], h4b["widgets"])

    page.locator("#sheet .btn-primary").click()          # 완료
    page.wait_for_timeout(600)
    check("완료를 누르면 시트가 닫힘",
          page.evaluate("() => document.getElementById('sheetWrap').classList.contains('open')") is False)
    page.screenshot(path=os.path.join(SHOT, "home-v58-widgets-custom.png"))

    # ==================================================================
    # 6. 새로고침 뒤에도 그대로 (이 폰에만 저장)
    # ==================================================================
    saved = page.evaluate("""() => {
      const raw = localStorage.getItem('twolog:v1:localTheme');
      const o = raw ? JSON.parse(raw) : null;
      return o && o.homeWidgets ? o.homeWidgets : null;
    }""")
    check("켜 둔 위젯·순서가 이 폰(localTheme.homeWidgets)에 저장됨",
          saved is not None and saved["order"][:4] == ["dday", "expense", "photo", "sched"]
          and saved["on"]["expense"] is True and saved["on"]["photo"] is True and saved["on"]["todo"] is False,
          saved)
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(1200)
    page.evaluate(ADD_EXPENSE)          # 예시 화면은 다시 열면 새로 깔리므로 지출 자료를 다시 넣어 둡니다
    page.wait_for_timeout(400)
    h5 = page.evaluate(HOME_STATE)
    check("새로고침(앱 다시 열기) 뒤에도 홈 위젯 순서·켜짐이 그대로",
          h5["widgets"] == ["dday", "expense", "photo", "sched"], h5["widgets"])
    page.locator('#s-home [data-act="openHomeWidgets"]').click()
    page.wait_for_timeout(600)
    s3 = page.evaluate(SHEET_STATE)
    check("다시 연 시트에도 순서·토글이 그대로",
          [r["id"] for r in s3["rows"]] == ["dday", "expense", "photo", "sched", "todo"]
          and {r["id"]: r["pressed"] for r in s3["rows"]}["photo"] == "true",
          [(r["id"], r["pressed"]) for r in s3["rows"]])

    # ==================================================================
    # 7. 「기본값으로 되돌리기」
    # ==================================================================
    page.locator('#sheet [data-act="hwReset"]').click()
    page.wait_for_timeout(650)
    s4 = page.evaluate(SHEET_STATE)
    check("기본값으로 되돌리면 디데이·일정만 켜지고 순서도 처음으로",
          [r["id"] for r in s4["rows"]] == ["dday", "sched", "expense", "photo", "todo"]
          and [r["pressed"] for r in s4["rows"]] == ["true", "true", "false", "false", "false"],
          [(r["id"], r["pressed"]) for r in s4["rows"]])
    page.locator("#sheet .btn-primary").click()
    page.wait_for_timeout(500)
    check("되돌린 홈도 기본 위젯 2개",
          page.evaluate(HOME_STATE)["widgets"] == ["dday", "sched"],
          page.evaluate(HOME_STATE)["widgets"])

    # ==================================================================
    # 8. 위젯을 누르면 그 기록으로 (지출 · 사진 · 투두)
    # ==================================================================
    page.evaluate("""() => {
      const st = window.__app.state;
      st.theme = st.theme || {};
      st.theme.homeWidgets = { order: ['expense', 'photo', 'todo', 'dday'], on: { expense: true, photo: true, todo: true, dday: false, sched: false } };
      window.__app.rerender();
    }""")
    page.wait_for_timeout(650)
    check("지출·사진·투두만 켠 홈", page.evaluate(HOME_STATE)["widgets"] == ["expense", "photo", "todo"],
          page.evaluate(HOME_STATE)["widgets"])
    page.locator("#s-home .hw-exp").click()
    page.wait_for_timeout(800)
    check("지출 위젯을 누르면 노트의 지출·정산 화면으로",
          page.evaluate("() => (window.__app.state.ui || {}).seg") == "list:v58-exp"
          and page.locator("#s-diary .exp-fund").count() == 1,
          page.evaluate("() => (window.__app.state.ui || {}).seg"))
    tab(page, 0, 700)
    page.locator("#s-home .hw-ph").first.click()
    page.wait_for_timeout(800)
    check("사진 위젯을 누르면 사진첩으로",
          page.evaluate("() => document.getElementById('s-photo').className").find("active") >= 0
          or page.evaluate("() => document.getElementById('s-photo').classList.contains('active')") is True)
    tab(page, 0, 700)
    page.locator("#s-home .hw-todos").click()
    page.wait_for_timeout(800)
    check("투두 위젯을 누르면 노트(메모)로",
          page.evaluate("() => (window.__app.state.ui || {}).seg") == "todo"
          and page.evaluate("() => document.getElementById('s-diary').classList.contains('active')") is True,
          page.evaluate("() => (window.__app.state.ui || {}).seg"))

    # ==================================================================
    # 9. My 탭 — 가로 커플 카드 · 프로필·기념일 · 잠금·보관
    # ==================================================================
    page.evaluate("""() => {
      const st = window.__app.state;
      st.theme.homeWidgets = { order: ['dday', 'sched', 'photo', 'expense', 'todo'], on: { dday: true, sched: true, photo: true, expense: true, todo: false } };
      window.__app.rerender();
    }""")
    tab(page, 4, 800)
    me = page.evaluate(MY_STATE)
    check("My 탭 맨 위에 「버전 v60」", me["ver"].strip() == "버전 v61", me["ver"])
    check("하단 탭 이름이 「설정」 (My → 설정) · 화면 제목도 「설정」",
          me["tabs"] == ["홈", "캘린더", "노트", "사진첩", "설정"] and me["h1"] == "설정",
          (me["tabs"], me["h1"]))
    check("커플 카드가 있고 연결됨 상태", me["card"] is True and me["linked"] == "1", me)
    check("내·상대가 가로로 — 내 프사·이름이 왼쪽, 상대 프사·이름이 오른쪽",
          len(me["sides"]) == 2 and me["sides"][0]["nm"] == "소영" and me["sides"][1]["nm"] == "준영"
          and me["sides"][0]["box"]["right"] <= me["sides"][1]["box"]["x"],
          [(s["nm"], s["box"]) for s in me["sides"]])
    check("두 사람 프사가 같은 높이에 나란히 (세로 두 줄 아님)",
          abs(me["sides"][0]["av"]["y"] - me["sides"][1]["av"]["y"]) <= 2
          and me["sides"][0]["av"]["w"] >= 56,
          [s["av"] for s in me["sides"]])
    check("프사가 동그라미", me["sides"][0]["avRound"].startswith("50%")
          or me["sides"][0]["avRound"] == "100%", me["sides"][0]["avRound"])
    check("가운데에 하트(🤎)가 표시되고 누르면 커플 연결 설정",
          me["heart"] is not None and "🤎" in me["heart"]["text"] and me["heart"]["act"] == "linkSheet",
          me["heart"])
    check("하트가 두 사람 프사 사이에 있음",
          me["heart"]["box"]["x"] >= me["sides"][0]["box"]["right"] - 1
          and me["heart"]["box"]["right"] <= me["sides"][1]["box"]["x"] + 1, me["heart"]["box"])
    check("커플 카드 바로 아래 「프로필 · 기념일 설정」",
          me["setBtn"] is True and "프로필 · 기념일 설정" in me["text"])
    check("「동기화」 카드(자동/로컬 · 지금 동기화)가 사라짐",
          me["syncCard"] == 0 and me["hasSync"] is False, (me["syncCard"], me["hasSync"]))
    check("「폰에 있던 기록」 카드가 사라짐",
          me["importBtn"] == 0 and me["hasLocalHist"] is False, (me["importBtn"], me["hasLocalHist"]))
    check("「잠금 · 보관」·「꾸미기」·「알림 설정」이 그대로 보임",
          me["lockArchive"] is True and me["theme"] is True and me["notif"] is True
          and "꾸미기" in me["text"] and "알림 설정" in me["text"] and "잠금 · 보관" in me["text"],
          me["sections"])
    check("맨 아래에 로그아웃", me["logout"] is True)
    page.screenshot(path=os.path.join(SHOT, "my-v58-profile-btn.png"))

    # 9-0. 아직 연결 전이면 — 가운데가 「연결하기」, 상대를 누르면 커플 연결 시트
    page.evaluate("""() => {
      const st = window.__app.state;
      st.link.connected = false;
      window.__app.rerender();
    }""")
    page.wait_for_timeout(600)
    nl = page.evaluate(MY_STATE)
    check("아직 연결 전이면 가운데가 「연결하기」(하트 없음) · 상대를 누르면 커플 연결 시트",
          nl["join"] is True and nl["heart"] is None and nl["linked"] == "0"
          and nl["sides"][1]["act"] == "linkSheet", (nl["join"], nl["heart"], nl["sides"][1]["act"]))
    page.evaluate("""() => {
      const st = window.__app.state;
      st.link.connected = true;
      window.__app.rerender();
    }""")
    page.wait_for_timeout(500)

    # 9-1. 프로필 · 기념일 설정 → 기존 시트(프로필 편집 · 기념일 & 생일)
    page.locator('#s-set [data-act="openDday"]').click()
    page.wait_for_timeout(650)
    dd = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      const r = e => e ? e.getBoundingClientRect() : null;
      const box = e => { const b = r(e); return b ? {y: Math.round(b.y), h: Math.round(b.h)} : null; };
      return {
        open: document.getElementById('sheetWrap').classList.contains('open'),
        head: (sh.querySelector('.sheet-hd h2') || {}).textContent || '',
        text: sh.innerText,
        phrase: !!sh.querySelector('input[name="phrase"]'),
        since: !!sh.querySelector('input[name="since"]'),
        profs: sh.querySelectorAll('[data-act="personSheet"]').length,
        box: box(sh)
      };
    }""")
    check("「프로필 · 기념일 설정」을 누르면 기존 「프로필 편집」 시트가 열림",
          dd["open"] is True and dd["head"] == "프로필 편집", (dd["open"], dd["head"]))
    check("시트 안에 우리의 시작·상단 문구·기념일·두 사람 프로필 편집이 그대로",
          dd["phrase"] and dd["since"] and dd["profs"] >= 2 and "기념일" in dd["text"] and "우리의 시작" in dd["text"],
          (dd["phrase"], dd["since"], dd["profs"]))
    page.locator("#sheet [data-close]").first.click()
    page.wait_for_timeout(450)

    # 9-2. 잠금 · 보관 → 기록 PDF 보내기 · 화면 잠금
    #      (v60: 화면 잠금은 › 대신 토글 스위치 — 켜면 기존 4자리 잠금 설정 시트가 열린다)
    page.locator('#s-set [data-act="lockArchiveSheet"]').click()
    page.wait_for_timeout(600)
    la = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      return {
        open: document.getElementById('sheetWrap').classList.contains('open'),
        head: (sh.querySelector('.sheet-hd h2') || {}).textContent || '',
        text: sh.innerText,
        pdf: !!sh.querySelector('[data-act="exportSheet"]'),
        lock: !!sh.querySelector('.lock-row .tgl')
      };
    }""")
    check("「잠금 · 보관」을 누르면 시트가 열리고 「기록 PDF 보내기」·「화면 잠금」이 보임",
          la["open"] is True and la["head"] == "잠금 · 보관" and la["pdf"] and la["lock"]
          and "기록 PDF 보내기" in la["text"] and "화면 잠금" in la["text"], la)
    page.screenshot(path=os.path.join(SHOT, "my-v58-lock-archive.png"))
    page.locator('#sheet [data-act="exportSheet"]').click()
    page.wait_for_timeout(600)
    ex = page.evaluate("() => document.getElementById('sheet').innerText")
    check("「기록 PDF 보내기」를 누르면 기존 「기록 PDF 내보내기」 시트가 열림",
          "기록 PDF 내보내기" in ex and "이번 달" in ex and "전체 기록" in ex, ex[:80])
    page.locator("#sheet [data-close]").first.click()
    page.wait_for_timeout(400)
    page.locator('#s-set [data-act="lockArchiveSheet"]').click()
    page.wait_for_timeout(550)
    page.locator("#sheet .lock-row").click()
    page.wait_for_timeout(600)
    lk = page.evaluate("() => document.getElementById('sheet').innerText")
    check("「화면 잠금」 스위치를 켜면 기존 4자리 잠금 설정 시트가 열림",
          "화면 잠금" in lk and "4자리" in lk, lk[:80])
    page.locator("#sheet [data-close]").first.click()
    page.wait_for_timeout(400)

    # ==================================================================
    # 10. 다크 모드 · 오류
    # ==================================================================
    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'dark'); }")
    page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(SHOT, "my-v58-profile-btn-dark.png"))
    tab(page, 0, 800)
    dk = page.evaluate(HOME_STATE)
    check("다크 모드에서도 켜 둔 홈 위젯 그대로", dk["widgets"] == ["dday", "sched", "photo", "expense"], dk["widgets"])
    page.screenshot(path=os.path.join(SHOT, "home-v58-widgets-dark.png"))
    if not page.evaluate("() => document.getElementById('sheetWrap').classList.contains('open')"):
        page.locator('#s-home [data-act="openHomeWidgets"]').click()
        page.wait_for_timeout(600)
    page.screenshot(path=os.path.join(SHOT, "home-v58-widget-sheet-dark.png"))
    page.locator("#sheet [data-close]").first.click()
    page.wait_for_timeout(400)
    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'light'); }")
    page.wait_for_timeout(400)

    check("콘솔/페이지 오류 0건", not errs, errs[:4])

    browser.close()

print()
if fails:
    print("FAILED %d — %s" % (len(fails), fails))
    raise SystemExit(1)
print("ALL PASS — v58")
