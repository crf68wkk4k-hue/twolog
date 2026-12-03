"""투로그 v75 확인 — 하단 탭바 아이콘 (오늘 D+n · 캘린더 오늘 날짜 · 노트 줄 · 사진첩 최근 사진)

    python3 tests/v75.py

1) 버전 — sw.js «twolog-v75» · app.js APP_VERSION "v75" · 설정 맨 위 「버전 v75」
2) 탭 구조는 그대로 — 4개 · 라벨 오늘/캘린더/노트/사진첩 · 높이 56px · 배경 var(--bg)
3) 칸 — 네 아이콘 모두 30×30 · 아이콘–라벨 4px · 라벨 11px · 비선택 테두리 1.5px 회색
4) 오늘 — 원(50%) 안 D+n (만난 날 기준) · 선택 시 초록 테두리·글씨 #6F9250
5) 캘린더 — 오늘 날짜 숫자 15px 700 · 비선택 검은 숫자 · 선택 시 초록 채움+흰 숫자
6) 노트 — 가로줄 3개(3번째 60%) · 선택 시 줄·테두리 초록 · 상대가 남긴 새 노트 점(9px 코랄)
7) 사진첩 — 최근 사진 30×30 썸네일(object-fit cover) · 없으면 회색 칸 · 선택 시 초록 테두리 2px
8) 탭을 옮겨도 썸네일 <img> 가 다시 만들어지지 않음(깜빡임 방지)
9) 다크 — 라벨 초록을 밝게 보정(#3F5F2A 아님) · 테두리·숫자·줄이 또렷
10) 스크린샷 → downloads/twolog-screens/v75-tabbar-light.png · v75-tabbar-dark.png
"""
import functools, http.server, os, re, socketserver, sys, threading, time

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


def _gray(c):
    """rgb(r, g, b) 가 회색인지 — r≈g≈b 이고 흰색/검정은 아님"""
    m = re.match(r"rgba?\((\d+), (\d+), (\d+)", str(c))
    if not m:
        return False
    r, g, b = (int(m.group(i)) for i in (1, 2, 3))
    return max(r, g, b) - min(r, g, b) <= 3 and 150 <= r <= 230


LINE_LIGHT = "rgb(213, 213, 216)"   # --tb-line 라이트 #D5D5D8
LINE_DARK = "rgb(74, 74, 79)"       # --tb-line 다크 #4A4A4F


def stub_route(page):
    page.route(ESM, lambda route: route.fulfill(status=200,
                                                content_type="application/javascript", body=STUB))


# --- 공용 JS -----------------------------------------------------------------
TAB_JS = """() => {
  const tb = document.getElementById('tabbar');
  const tabs = [...tb.querySelectorAll('.tab')];
  const cs = getComputedStyle(tb);
  const bar = tb.getBoundingClientRect();
  const box = (sel) => {
    const el = tb.querySelector(sel);
    if (!el) return null;
    const r = el.getBoundingClientRect();
    const c = getComputedStyle(el);
    const inner = el.querySelector('i');
    return {w: Math.round(r.width), h: Math.round(r.height),
            textW: inner ? Math.round(inner.getBoundingClientRect().width * 10) / 10 : 0,
            radius: c.borderRadius, bg: c.backgroundColor,
            bw: c.borderTopWidth, bc: c.borderTopColor, overflow: c.overflow};
  };
  const txt = (sel) => {
    const el = tb.querySelector(sel);
    if (!el) return null;
    const c = getComputedStyle(el);
    return {text: el.textContent, size: c.fontSize, weight: c.fontWeight, color: c.color,
            spacing: c.letterSpacing, wrap: c.whiteSpace};
  };
  const lb = (i) => {
    const el = tabs[i].querySelector('.lb');
    const c = getComputedStyle(el);
    return {text: el.textContent, size: c.fontSize, weight: c.fontWeight, color: c.color};
  };
  const gap = tabs.length ? getComputedStyle(tabs[0]).gap : null;
  const tRect = tabs.map(t => { const r = t.getBoundingClientRect(); return {h: Math.round(r.height), w: Math.round(r.width)}; });
  const lines = [...tb.querySelectorAll('.tb-note i')].map(i => {
    const c = getComputedStyle(i);
    return {w: i.getBoundingClientRect().width, h: i.getBoundingClientRect().height, bg: c.backgroundColor};
  });
  const noteBox = tb.querySelector('.tb-note');
  const dot = tb.querySelector('.tb-dot');
  const dcs = dot ? getComputedStyle(dot) : null;
  const dr = dot ? dot.getBoundingClientRect() : null;
  const img = tb.querySelector('.tb-photo img');
  const ph = tb.querySelector('.tb-photo');
  const ring = ph ? getComputedStyle(ph, '::after') : null;
  return {
    n: tabs.length,
    labels: tabs.map(t => (t.querySelector('.lb') || {}).textContent),
    screens: tabs.map(t => t.getAttribute('data-screen')),
    active: tabs.map(t => t.classList.contains('active')),
    aria: tabs.map(t => t.getAttribute('aria-current')),
    barH: Math.round(bar.height),
    barBg: cs.backgroundColor,
    gap, tRect,
    lb: [0, 1, 2, 3].map(lb),
    dd: box('.tb-dd'), ddTxt: txt('.tb-dd i'),
    cal: box('.tb-cal'), calTxt: txt('.tb-cal i'),
    note: box('.tb-note'), lines,
    noteInnerW: noteBox ? noteBox.clientWidth : null,
    dot: dot ? {hidden: dot.hidden, w: Math.round(dr.width), h: Math.round(dr.height),
                bg: dcs.backgroundColor, bw: dcs.borderTopWidth, bc: dcs.borderTopColor} : null,
    photo: box('.tb-photo'),
    img: img ? {src: img.getAttribute('src'), fit: getComputedStyle(img).display === 'none' ? null
               : getComputedStyle(img).objectFit,
                display: getComputedStyle(img).display} : null,
    phEmpty: ph ? ph.classList.contains('no-photo') : null,
    ringW: ring ? ring.borderTopWidth : null,
    ringC: ring ? ring.borderTopColor : null
  };
}"""

SEL_JS = """() => {
  const tb = document.getElementById('tabbar');
  const pick = (sel) => {
    const el = tb.querySelector(sel);
    if (!el) return null;
    const c = getComputedStyle(el);
    return {bg: c.backgroundColor, bc: c.borderTopColor, bw: c.borderTopWidth,
            radius: c.borderRadius, color: c.color};
  };
  return {dd: pick('.tb-dd'), cal: pick('.tb-cal'), note: pick('.tb-note')};
}"""

ADD_PHOTO = """() => {
  const S = window.__app.state;
  const day = S.ui.selDate;
  S.photos.push({id: 'v75p', date: day, album: 'v75', title: '탭바 썸네일', memo: '',
                 art: 0, src: 'icons/icon-192.png', comments: []});
  window.__app.rerender();
  return {day: day, n: S.photos.length};
}"""

ADD_NOTE = """() => {
  const S = window.__app.state;
  const g = (S.groups.todo || [])[0];
  S.todos.push({id: 'v75n', text: '준영이 남긴 노트', done: false, who: '준영',
                memo: '', gid: g ? g.id : undefined});
  window.__app.rerender();
  return {n: S.todos.length, you: S.couple.you, me: S.couple.me};
}"""

with sync_playwright() as p:
    browser = launch(p)

    # ==================================================================
    # 1. 버전
    # ==================================================================
    c0 = new_ctx(browser)
    p0 = c0.new_page()
    sw = p0.request.get(URL + "sw.js").text()
    app_js = p0.request.get(URL + "app.js").text()
    css = p0.request.get(URL + "styles.css").text()
    check("sw.js 캐시 twolog-v75", 'const VERSION = "twolog-v75"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v75", 'var APP_VERSION = "v75"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("탭바는 한 번만 만들고 값만 갱신(renderTabbar)", "function renderTabbar" in app_js
          and 'if (!tb.querySelector(".tab")) tb.innerHTML = TB_HTML;' in app_js)
    check("자정 타이머 tbMidnight 있음", "function tbMidnight" in app_js and "tbMidnight();" in app_js)
    check("styles.css 에 v75 탭바 규칙", ".tb-dd" in css and ".tb-cal" in css
          and ".tb-note" in css and ".tb-photo" in css)
    check("선택 색 #6F9250 · 선택 라벨 #3F5F2A", "--tb-sel:#6F9250" in css
          and "--tb-sel-lb:#3F5F2A" in css)
    check("라이트/다크 모두 --tb-sel-lb 를 정의", css.count("--tb-sel-lb") >= 2)
    p0.close()
    c0.close()

    # ==================================================================
    # 2~8. 라이트 모드 — 구조·칸·색·점·썸네일
    # ==================================================================
    errs = []
    ctx = new_ctx(browser, color_scheme="light")
    pg = ctx.new_page()
    watch(pg, errs)
    stub_route(pg)
    pg.goto(URL + "?demo=1", wait_until="networkidle")
    pg.wait_for_timeout(1500)
    pg.evaluate("() => window.__app.setMode('light')")
    pg.evaluate("() => window.__app.go('home')")
    pg.wait_for_timeout(700)

    t = pg.evaluate(TAB_JS)
    check("탭 4개 그대로", t["n"] == 4 and t["screens"] == ["home", "cal", "diary", "photo"],
          (t["n"], t["screens"]))
    check("라벨 오늘·캘린더·노트·사진첩", t["labels"] == ["오늘", "캘린더", "노트", "사진첩"], t["labels"])
    check("탭 높이 56px 그대로", all(abs(x["h"] - 56) <= 1 for x in t["tRect"]),
          [x["h"] for x in t["tRect"]])
    check("탭바 배경 = var(--bg) (라이트 흰색)", t["barBg"] == "rgb(255, 255, 255)", t["barBg"])
    check("아이콘–라벨 간격 4px", t["gap"] == "4px", t["gap"])
    check("라벨 11px", all(x["size"] == "11px" for x in t["lb"]), [x["size"] for x in t["lb"]])

    boxes = [(k, t[k]) for k in ("dd", "cal", "note", "photo")]
    check("네 칸 모두 30×30", all(b and b["w"] == 30 and b["h"] == 30 for _, b in boxes),
          [(k, b and (b["w"], b["h"])) for k, b in boxes])
    check("오늘 칸은 원(50%)", t["dd"]["radius"] == "50%", t["dd"]["radius"])
    check("캘린더·노트·사진첩 칸은 8px 둥근 네모",
          t["cal"]["radius"] == "8px" and t["note"]["radius"] == "8px"
          and t["photo"]["radius"] == "8px",
          (t["cal"]["radius"], t["note"]["radius"], t["photo"]["radius"]))
    check("비선택 둘레 1.5px (크롬은 정수 px 로 내림)",
          all(b["bw"] in ("1px", "1.5px") for k, b in boxes if k != "photo"),
          [(k, b["bw"]) for k, b in boxes])
    check("비선택 둘레는 회색 #D5D5D8",
          all(b["bc"] == LINE_LIGHT or _gray(b["bc"])
              for k, b in boxes if k in ("cal", "note")),
          [(k, b["bc"]) for k, b in boxes])
    check("비선택 라벨 회색 (--sub)", all(x["color"] == "rgb(138, 138, 142)" for x in t["lb"][1:]),
          [x["color"] for x in t["lb"]])

    # 4. 오늘 — D+n
    days = pg.evaluate("""() => {
      const S = window.__app.state;
      const d = (s) => { const p = s.split('-').map(Number); return new Date(p[0], p[1]-1, p[2]); };
      return Math.round((d(S.ui.selDate) - d(S.couple.since)) / 86400000);
    }""")
    check("오늘 칸 글씨 = D+만난날수", t["ddTxt"]["text"] == "D+%d" % days,
          (t["ddTxt"]["text"], days))
    check("D+n 글씨 자릿수에 맞춰 30px 원 안에 들어감",
          t["ddTxt"]["size"] in ("6px", "7px", "7.5px", "9.5px", "10.5px")
          and t["dd"]["textW"] <= 25.5 and t["ddTxt"]["wrap"] == "nowrap",
          (t["ddTxt"]["size"], t["dd"].get("textW"), t["ddTxt"]["wrap"]))
    check("선택된 오늘 — 초록 테두리 #6F9250", t["dd"]["bc"] == "rgb(111, 146, 80)", t["dd"]["bc"])
    check("선택된 오늘 — 초록 글씨 #6F9250", t["ddTxt"]["color"] == "rgb(111, 146, 80)",
          t["ddTxt"]["color"])
    check("선택된 탭 라벨 #3F5F2A · 600", t["lb"][0]["color"] == "rgb(63, 95, 42)"
          and t["lb"][0]["weight"] == "600", (t["lb"][0]["color"], t["lb"][0]["weight"]))
    check("선택 상태 aria-current=page", t["aria"][0] == "page", t["aria"])

    # 5. 캘린더 — 오늘 숫자
    today_num = pg.evaluate("() => String(Number(window.__app.state.ui.selDate.slice(8, 10)))")
    check("캘린더 칸 = 오늘 날짜 숫자", t["calTxt"]["text"] == today_num,
          (t["calTxt"]["text"], today_num))
    check("캘린더 숫자 15px 굵게", t["calTxt"]["size"] == "15px"
          and t["calTxt"]["weight"] in ("700", "bold"), (t["calTxt"]["size"], t["calTxt"]["weight"]))
    check("비선택 캘린더 숫자는 검정(--ink)", t["calTxt"]["color"] == "rgb(17, 17, 17)",
          t["calTxt"]["color"])

    # 6. 노트 — 가로줄 3개
    check("노트 칸 가로줄 3개", len(t["lines"]) == 3, len(t["lines"]))
    check("3번째 줄이 60% 길이", len(t["lines"]) == 3
          and abs(t["lines"][2]["w"] / max(t["lines"][0]["w"], 1) - 0.6) < 0.08,
          [round(x["w"], 1) for x in t["lines"]])
    check("비선택 노트 줄은 회색", all(x["bg"] == "rgb(138, 138, 142)" for x in t["lines"]),
          [x["bg"] for x in t["lines"]])

    # 7. 사진첩 — 사진 없음(예시는 그림) → 회색 칸
    check("사진이 없으면 회색 칸(empty)", t["phEmpty"] is True, t["phEmpty"])
    check("회색 칸은 --surface", t["photo"]["bg"] == "rgb(244, 244, 245)", t["photo"]["bg"])

    # 사진을 넣으면 썸네일
    add = pg.evaluate(ADD_PHOTO)
    pg.wait_for_timeout(600)
    t2 = pg.evaluate(TAB_JS)
    check("최근 사진이 탭바 썸네일로", t2["img"] and str(t2["img"]["src"]).endswith("icons/icon-192.png"),
          t2["img"])
    check("썸네일 object-fit cover", t2["img"] and t2["img"]["fit"] == "cover", t2["img"])
    check("썸네일이 보임(empty 아님)", t2["phEmpty"] is False, t2["phEmpty"])
    check("썸네일 칸 30×30 8px", t2["photo"]["w"] == 30 and t2["photo"]["h"] == 30
          and t2["photo"]["radius"] == "8px", t2["photo"])

    # 6-2. 상대가 남긴 새 노트 점
    check("처음에는 점이 숨김", t2["dot"] and t2["dot"]["hidden"] is True, t2["dot"])
    if t2["dot"] and t2["dot"]["hidden"] is True:
        dr = pg.evaluate("""() => { const d = document.querySelector('#tabbar .tb-dot');
          const c = getComputedStyle(d); return {w: c.width, h: c.height, bg: c.backgroundColor,
          bw: c.borderTopWidth, bc: c.borderTopColor}; }""")
        check("점 9px 코랄 #E07B5F · 흰 테두리 1.5px", dr["w"] == "9px" and dr["h"] == "9px"
              and dr["bg"] == "rgb(224, 123, 95)" and dr["bw"] in ("1px", "1.5px")
              and dr["bc"] == "rgb(255, 255, 255)", dr)

    note = pg.evaluate(ADD_NOTE)
    pg.wait_for_timeout(500)
    t3 = pg.evaluate(TAB_JS)
    check("상대가 남긴 새 노트가 있으면 점이 보임", t3["dot"] and t3["dot"]["hidden"] is False, t3["dot"])
    pg.screenshot(path=os.path.join(SHOT, "v75-tabbar-dot.png"))
    check("점은 노트 칸 우상단 9px", t3["dot"] and abs(t3["dot"]["w"] - 12) <= 1, t3["dot"])
    seen_raw = pg.evaluate("() => localStorage.getItem('twolog.noteSeen.v75')")
    check("읽음 표시는 localStorage 별도 키", bool(seen_raw) and "ids" in (seen_raw or ""),
          (seen_raw or "")[:60])

    # 노트 탭으로 들어가면 점이 사라짐
    pg.locator("#tabbar .tab").nth(2).click()
    pg.wait_for_timeout(700)
    t4 = pg.evaluate(TAB_JS)
    check("노트 탭에 들어가면 점이 사라짐", t4["dot"] and t4["dot"]["hidden"] is True, t4["dot"])
    check("노트 탭이 선택되면 줄·테두리 초록", t4["note"]["bc"] == "rgb(111, 146, 80)"
          and all(x["bg"] == "rgb(111, 146, 80)" for x in t4["lines"]),
          (t4["note"]["bc"], [x["bg"] for x in t4["lines"]]))
    check("노트 탭 라벨도 #3F5F2A 600", t4["lb"][2]["color"] == "rgb(63, 95, 42)"
          and t4["lb"][2]["weight"] == "600", t4["lb"][2])
    shot_note = os.path.join(SHOT, "v75-tabbar-notes.png")
    pg.screenshot(path=shot_note)

    # 홈으로 돌아와도 점은 그대로 사라진 상태
    pg.evaluate("() => window.__app.go('home')")
    pg.wait_for_timeout(500)
    t5 = pg.evaluate(TAB_JS)
    check("한 번 본 노트는 다시 홈에 와도 점 없음", t5["dot"] and t5["dot"]["hidden"] is True, t5["dot"])

    # 8. 탭을 옮겨도 썸네일 <img> 를 새로 만들지 않음 (깜빡임 방지)
    pg.screenshot(path=os.path.join(SHOT, "v75-tabbar-light.png"))
    keep = pg.evaluate("""() => { window.__tbImg = document.querySelector('#tabbar .tb-photo img');
      window.__tbDot = document.querySelector('#tabbar .tb-dot');
      window.__tbBar = document.getElementById('tabbar');
      return [!!window.__tbImg, !!window.__tbDot]; }""")
    check("썸네일·점 요소가 있음", keep == [True, True], keep)
    pg.evaluate("() => window.__app.go('cal')")
    pg.wait_for_timeout(400)
    pg.evaluate("() => window.__app.go('photo')")
    pg.wait_for_timeout(400)
    pg.evaluate("() => window.__app.go('home')")
    pg.wait_for_timeout(500)
    same = pg.evaluate("""() => ({
      bar: document.getElementById('tabbar') === window.__tbBar,
      img: document.querySelector('#tabbar .tb-photo img') === window.__tbImg,
      dot: document.querySelector('#tabbar .tb-dot') === window.__tbDot })""")
    check("탭을 오가도 탭바 DOM·썸네일 img 를 그대로 씀", same["bar"] and same["img"] and same["dot"],
          same)
    check("탭을 오간 뒤에도 썸네일 주소 그대로", pg.evaluate(
        "() => { const s = document.querySelector('#tabbar .tb-photo img').getAttribute('src');"
        " return s && s.indexOf('icons/icon-192.png') >= 0; }"))

    # 5-2. 캘린더 탭을 고르면 초록 채움 + 흰 숫자
    pg.evaluate("() => window.__app.go('cal')")
    pg.wait_for_timeout(600)
    sel = pg.evaluate(SEL_JS)
    cav = pg.evaluate(TAB_JS)
    check("선택된 캘린더 — 초록 채움", sel["cal"]["bg"] == "rgb(111, 146, 80)", sel["cal"])
    check("선택된 캘린더 — 흰 숫자", cav["calTxt"]["color"] == "rgb(255, 255, 255)",
          cav["calTxt"]["color"])
    check("선택 안 된 오늘 — 회색 테두리·회색 글씨",
          sel["dd"]["bc"] == LINE_LIGHT and cav["ddTxt"]["color"] == "rgb(138, 138, 142)",
          (sel["dd"]["bc"], cav["ddTxt"]["color"]))
    check("선택된 캘린더 라벨 #3F5F2A", cav["lb"][1]["color"] == "rgb(63, 95, 42)", cav["lb"][1])

    # 7-2. 사진첩 탭을 고르면 초록 테두리 2px
    pg.evaluate("() => window.__app.go('photo')")
    pg.wait_for_timeout(700)
    pav = pg.evaluate(TAB_JS)
    check("선택된 사진첩 — 초록 테두리 2px", pav["ringW"] == "2px"
          and pav["ringC"] == "rgb(111, 146, 80)", (pav["ringW"], pav["ringC"]))
    check("선택된 사진첩 라벨 #3F5F2A", pav["lb"][3]["color"] == "rgb(63, 95, 42)", pav["lb"][3])

    # 탭 전환이 실제 화면을 바꾸는지 (구조 유지 확인)
    pg.evaluate("() => window.__app.go('home')")
    pg.wait_for_timeout(400)
    check("탭을 눌러 화면이 바뀜(홈 활성)", pg.evaluate(
        "() => document.querySelector('#s-home').classList.contains('active')"))

    # ==================================================================
    # 9. 다크 모드
    # ==================================================================
    pg.evaluate("() => window.__app.setMode('dark')")
    pg.evaluate("() => window.__app.go('home')")
    pg.wait_for_timeout(800)
    dk = pg.evaluate(TAB_JS)
    check("다크 탭바 배경 = #1C1C1E", dk["barBg"] == "rgb(28, 28, 30)", dk["barBg"])
    check("다크 선택 라벨은 밝게 보정 (#3F5F2A 아님)",
          dk["lb"][0]["color"] == "rgb(169, 200, 139)", dk["lb"][0]["color"])
    check("다크 비선택 둘레가 배경과 구분됨", dk["note"]["bc"] == LINE_DARK, dk["note"]["bc"])
    check("다크 캘린더 숫자(비선택)는 밝은 글씨(--ink)",
          dk["calTxt"]["color"] == "rgb(242, 242, 242)", dk["calTxt"]["color"])
    check("다크 노트 줄이 보임", all(x["bg"] not in ("rgb(28, 28, 30)", "rgba(0, 0, 0, 0)")
                                for x in dk["lines"]), [x["bg"] for x in dk["lines"]])
    check("다크에서도 D+n 이 보임", dk["ddTxt"]["color"] not in ("rgb(28, 28, 30)",), dk["ddTxt"]["color"])
    check("다크 선택된 오늘 — 초록 테두리 유지", dk["dd"]["bc"] == "rgb(111, 146, 80)", dk["dd"]["bc"])
    pg.screenshot(path=os.path.join(SHOT, "v75-tabbar-dark.png"))

    # 다크에서 캘린더를 골랐다 ? 초록 채움 + 흰 숫자, 오늘은 회색으로
    pg.evaluate("() => window.__app.go('cal')")
    pg.wait_for_timeout(700)
    dk2 = pg.evaluate(TAB_JS)
    dk2sel = pg.evaluate(SEL_JS)
    check("다크 선택된 캘린더 — 초록 채움 + 흰 숫자",
          dk2sel["cal"]["bg"] == "rgb(111, 146, 80)" and dk2["calTxt"]["color"] == "rgb(255, 255, 255)",
          (dk2sel["cal"]["bg"], dk2["calTxt"]["color"]))
    check("다크 선택 안 된 오늘 — 회색 둘레", dk2sel["dd"]["bc"] == LINE_DARK, dk2sel["dd"]["bc"])
    pg.screenshot(path=os.path.join(SHOT, "v75-tabbar-dark-cal.png"))

    check("콘솔 오류 없음", len(errs) == 0, errs[:5])
    ctx.close()
    browser.close()

print()
print("실패:", fails if fails else "없음")
sys.exit(1 if fails else 0)
