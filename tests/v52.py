"""투로그 v52 확인 — 모눈 다이어리에서 «손으로 그린 그림»을 손가락으로 끌어 옮기는지.

1) 버전: sw.js 캐시 twolog-v58 · APP_VERSION v58 · My 탭 「버전 v60」
2) 긴 획의 «선분 가운데»를 잡아 끌기 — 꼭짓점이 아닌 자리를 잡아도 그림이 잡혀
   손가락이 움직인 거리만큼 정확히 옮겨지는지 (끄는 도중 · 손 뗀 뒤 · 저장 좌표)
3) 이미 고른 그림의 «점선 테두리 안쪽»(선에서 먼 곳)을 잡아 끌기 — 테두리 안이면 잡혀
   손가락 거리만큼 그대로 옮겨지는지
4) 아래로 세게 끌어도 종이가 함께 길어져 그림이 잘리지 않는지 (끌기 끝 d41Grow)
5) 아이폰 Safari 스크롤 가로채기 방지 — 편집 모드에서 그림 위 touchstart 는
   defaultPrevented === true, 빈 종이 위 touchstart 는 false (스크롤이 그대로 살아 있음)
   · 보기(스크롤) 모드에서는 그림 위여도 false
6) 저장·다시 열기 후에도 옮긴 자리 그대로
7) 콘솔/페이지 오류 없음

    python3 tests/v52.py            # 스크린샷은 downloads/twolog-screens/ 에 저장
    python3 tests/touch_v52.py      # 진짜 터치(CDP)로 끌어 보는 점검 — 아이폰 스크롤 가로채기 재현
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


SEED_JS = """() => {
  const st = JSON.parse(JSON.stringify(window.__app.state));
  st.couple.me = '소영'; st.couple.you = '준영';
  st.lists = (st.lists || []).concat([{ id: 'Ld52', title: '그림판', emoji: '', kind: 'memo', items: [] }]);
  st.groups = st.groups || {}; st.groups['list:Ld52'] = [];
  st.noteOrder = (st.noteOrder || []).filter(k => k !== 'list:Ld52').concat(['list:Ld52']);
  return JSON.stringify(st);
}"""

# 종이·머리 높이·그림 획의 화면 좌표
BOX = """() => {
  const paper = document.getElementById('d41Paper');
  const nodes = document.getElementById('d41Nodes');
  const pr = paper.getBoundingClientRect(), nr = nodes.getBoundingClientRect();
  return {paperL: pr.left, paperT: pr.top, paperR: pr.right, paperW: paper.clientWidth,
    nodesL: nr.left, nodesT: nr.top, headH: nodes.offsetTop,
    paperH: paper.clientHeight, scrollH: paper.scrollHeight,
    editing: !!(window.__app && null), viewMode: !!document.querySelector('#d41Paper.view'),
    paths: [...document.querySelectorAll('#d41Pen path')].map(p => p.getAttribute('d')),
    pen: JSON.parse((document.getElementById('d41PenIn') || {}).value || '[]')};
}"""

SAVED_PEN = """() => {
  const st = JSON.parse(localStorage.getItem('twolog:v1:state') || '{}');
  let pen = null;
  (st.lists || []).forEach(l => (l.items || []).forEach(it => {
    if (!pen && it.pen && it.pen.length) pen = it.pen;
  }));
  return pen;
}"""

PEN_LIVE = """([pts, pid]) => {
  const svg = document.getElementById('d41Pen');
  const paper = document.getElementById('d41Paper');
  const r = paper.getBoundingClientRect();
  const mk = (t, p) => new PointerEvent(t, {pointerId: pid, pointerType: 'touch', isPrimary: true,
    clientX: r.left + p[0], clientY: r.top + p[1], bubbles: true, cancelable: true});
  svg.dispatchEvent(mk('pointerdown', pts[0]));
  for (let i = 1; i < pts.length; i++) svg.dispatchEvent(mk('pointermove', pts[i]));
  svg.__lastPt = pts[pts.length - 1];
  const live = [...svg.querySelectorAll('path')].pop();
  return {d: live ? live.getAttribute('d') : ''};
}"""

PEN_UP = """(pid) => {
  const svg = document.getElementById('d41Pen');
  const paper = document.getElementById('d41Paper');
  const r = paper.getBoundingClientRect();
  const last = svg.__lastPt || [0, 0];
  svg.dispatchEvent(new PointerEvent('pointerup', {pointerId: pid, pointerType: 'touch', isPrimary: true,
    clientX: r.left + last[0], clientY: r.top + last[1], bubbles: true, cancelable: true}));
  const paths = [...svg.querySelectorAll('path')];
  return {n: paths.length};
}"""

# 그림 위(또는 빈 종이 위)에 손가락이 닿았을 때 기본 동작(스크롤)이 막히는지
TOUCH_JS = """([x, y]) => {
  const paper = document.getElementById('d41Paper');
  const r = paper.getBoundingClientRect();
  const mk = (t, tx, ty) => new Touch({identifier: 9, target: t, clientX: tx, clientY: ty,
    pageX: tx, pageY: ty, screenX: tx, screenY: ty});
  const t = mk(paper, r.left + x, r.top + y);
  const ev = new TouchEvent('touchstart', {touches: [t], targetTouches: [t], changedTouches: [t],
    bubbles: true, cancelable: true});
  paper.dispatchEvent(ev);
  return {prevented: ev.defaultPrevented};
}"""


def pts(d):
    return [(float(a), float(b)) for a, b in re.findall(r"[ML](-?[\d.]+) (-?[\d.]+)", d or "")]


def bbox(ps):
    xs = [p[0] for p in ps]
    ys = [p[1] for p in ps]
    return min(xs), min(ys), max(xs), max(ys)


def drag(page, sx, sy, dx, dy, steps=12, settle=240, shot=None):
    page.mouse.move(sx, sy)
    page.mouse.down()
    page.mouse.move(sx + dx, sy + dy, steps=steps)
    page.wait_for_timeout(settle)
    during = page.evaluate(BOX)
    if shot:
        page.screenshot(path=os.path.join(SHOT, shot))
    page.mouse.up()
    page.wait_for_timeout(560)
    after = page.evaluate(BOX)
    return during, after


with sync_playwright() as p:
    browser = launch(p)

    ctx = new_ctx(browser)
    ctx.add_init_script("window.__TWOLOG_MODE = 'local';")
    page = ctx.new_page()
    errs = []
    watch(page, errs)

    # ==================================================================
    # 1. 버전
    # ==================================================================
    sw = page.request.get(URL + "sw.js").text()
    app_js = page.request.get(URL + "app.js").text()
    check('sw.js 캐시 버전 twolog-v58', 'const VERSION = "twolog-v61"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v58", 'var APP_VERSION = "v61"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("예전 v51 문자열이 남아 있지 않음",
          "twolog-v51" not in sw and 'APP_VERSION = "v51"' not in app_js)

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(700)
    page.evaluate("(s) => localStorage.setItem('twolog:v1:state', s)", page.evaluate(SEED_JS))
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(900)
    tab(page, 4, 620)
    ver = page.evaluate("(document.querySelector('#s-set .app-ver') || {}).textContent || ''")
    check("My 탭 맨 위에 「버전 v60」", ver.strip() == "버전 v61", ver)

    # ==================================================================
    # 2. 다이어리를 열고 긴 획을 그려요 (ㄷ 자 — 위·오른·아래 세 선분)
    # ==================================================================
    tab(page, 2, 700)
    page.locator("#s-diary .lchip", has_text="그림판").first.click()
    page.wait_for_timeout(560)
    page.locator("#s-diary .d41-new").click()
    page.wait_for_timeout(820)

    b0 = page.evaluate(BOX)
    check("머리 높이(d41Top) 108px", b0["headH"] == 108, b0["headH"])

    page.locator("#sheet .d41-tool[aria-label='펜 그리기']").click()
    page.wait_for_timeout(460)
    box = [[70, 560], [320, 560], [320, 740], [70, 740]]
    page.evaluate(PEN_LIVE, [box, 5252])
    page.evaluate(PEN_UP, 5252)
    page.wait_for_timeout(420)
    page.locator("#sheet .d41-tool[aria-label='글씨']").click()      # 펜 → 글씨 (새 상자 없음)
    page.wait_for_timeout(460)

    p0 = page.evaluate(BOX)
    check("그린 그림이 종이에 하나", len(p0["paths"]) == 1, len(p0["paths"]))
    base_pts = pts(p0["paths"][0])
    check("획의 점 네 개 (선분 세 개)", len(base_pts) == 4,
          [(round(a), round(b)) for a, b in base_pts])
    x0, y0, x1, y1 = bbox(base_pts)

    # ==================================================================
    # 3. 아이폰 스크롤 가로채기 방지 — 그림 위 터치는 기본 동작을 막고,
    #    빈 종이·보기 모드에서는 그대로 둬요 (스크롤이 살아 있음)
    # ==================================================================
    on_line = page.evaluate(TOUCH_JS, [195, 560])        # 위 선분 가운데 (꼭짓점 아님)
    check("편집 모드 · 그림(선분 가운데) 위 touchstart 는 defaultPrevented === true",
          on_line["prevented"] is True, on_line)
    on_blank = page.evaluate(TOUCH_JS, [200, 300])       # 그림에서 먼 빈 종이
    check("편집 모드 · 빈 종이 위 touchstart 는 defaultPrevented === false (스크롤 그대로)",
          on_blank["prevented"] is False, on_blank)

    # ==================================================================
    # 4. 긴 선분의 «가운데»를 잡아 끌기 — 꼭짓점이 아닌 자리
    # ==================================================================
    page.locator("#sheet .d41-back").click()             # ‹ 뒤로 — 자동 저장
    page.wait_for_timeout(780)
    page.locator("#s-diary .d41-card").first.click()       # 저장된 다이어리를 다시 열어요
    page.wait_for_timeout(900)
    r0 = page.evaluate(BOX)
    check("다시 연 다이어리에 그림이 그대로", len(r0["paths"]) == 1, r0["paths"])
    check("다시 열면 보기(스크롤) 모드", r0["viewMode"] is True, r0["viewMode"])
    view_touch = page.evaluate(TOUCH_JS, [195, 560])
    check("보기 모드 · 그림 위 touchstart 는 false (스크롤로 넘길 수 있어요)",
          view_touch["prevented"] is False, view_touch)
    page.locator("#d41Paper").click(position={"x": 195, "y": 560})   # 톡 눌러 고치기로
    page.wait_for_timeout(620)

    b1 = page.evaluate(BOX)
    check("톡 눌러 고치기로 바뀜", b1["viewMode"] is False, b1["viewMode"])
    # 위 선분(y=560) 가운데 (195,560) — 꼭짓점 (70,560)·(320,560) 에서 멀어요
    sx, sy = b1["paperL"] + 195, b1["paperT"] + 560
    during, after = drag(page, sx, sy, 30, -40, shot="diary-v52-pen-drag-mid-during.png")
    d_pts = pts(during["paths"][0]) if during["paths"] else []
    a_pts = pts(after["paths"][0]) if after["paths"] else []
    check("선분 가운데를 잡아도 그림이 잡힘 (획 하나 · 획 모양 그대로)",
          len(d_pts) == 4, len(d_pts))
    shift_d = max(((b[0] - a[0]), (b[1] - a[1])) for a, b in zip(base_pts, d_pts)) if d_pts else (999, 999)
    shift_mn = min(((b[0] - a[0]), (b[1] - a[1])) for a, b in zip(base_pts, d_pts)) if d_pts else (999, 999)
    check("끄는 «도중» 손가락 거리(30, -40) 그대로 — ±1.5px",
          abs(shift_d[0] - 30) <= 1.5 and abs(shift_d[1] + 40) <= 1.5, (round(shift_d[0], 1), round(shift_d[1], 1)))
    check("획 모양이 찌그러지지 않고 통째로 이동 (모든 점이 같은 만큼)",
          abs(shift_d[0] - shift_mn[0]) <= 1.5 and abs(shift_d[1] - shift_mn[1]) <= 1.5,
          (round(shift_mn[0], 1), round(shift_mn[1], 1)))
    shift_a = max(((b[0] - a[0]), (b[1] - a[1])) for a, b in zip(d_pts, a_pts)) if a_pts else (999, 999)
    check("손을 떼도 튀지 않음 (떼기 전 = 떼고 난 뒤) — ±1.5px",
          abs(shift_a[0]) <= 1.5 and abs(shift_a[1]) <= 1.5, (round(shift_a[0], 1), round(shift_a[1], 1)))
    W = after["paperW"]
    mx = after["pen"][0]["p"][0] * W - (base_pts[0][0] + 30)
    my = after["pen"][0]["p"][1] * W - (base_pts[0][1] - 40 - after["headH"])   # 획 y 는 머리 높이를 더해 그려요
    check("저장 좌표도 옮긴 자리와 같음 (±2px)", abs(mx) <= 2 and abs(my) <= 2,
          (round(mx, 1), round(my, 1)))
    page.screenshot(path=os.path.join(SHOT, "diary-v52-pen-drag-mid-after.png"))

    # ==================================================================
    # 5. 이미 고른 그림의 «점선 테두리 안쪽»(선에서 먼 곳)을 잡아 끌기
    # ==================================================================
    sel_pts = pts(after["paths"][0])
    cx = (min(p[0] for p in sel_pts) + max(p[0] for p in sel_pts)) / 2
    cy = (min(p[1] for p in sel_pts) + max(p[1] for p in sel_pts)) / 2
    check("점선 테두리는 그려져 있음 (고른 그림)", 'stroke-dasharray' in page.content(), True)
    nearest = min(min(abs(p[1] - cy) for p in sel_pts), min(abs(p[0] - cx) for p in sel_pts))
    check("테두리 안쪽에서 가장 가까운 선까지 24px 넘게 떨어짐 (선이 아니라 테두리를 잡음)",
          nearest > 24, round(nearest, 1))
    d2, a2 = drag(page, after["paperL"] + cx, after["paperT"] + cy, -25, 35,
                  shot="diary-v52-pen-drag-border-during.png")
    dd = pts(d2["paths"][0]) if d2["paths"] else []
    aa = pts(a2["paths"][0]) if a2["paths"] else []
    s2 = max(((b[0] - a[0]), (b[1] - a[1])) for a, b in zip(sel_pts, dd)) if dd else (999, 999)
    check("점선 테두리 안쪽을 잡아 끌면 손가락 거리(-25, 35) 그대로 — ±1.5px",
          abs(s2[0] + 25) <= 1.5 and abs(s2[1] - 35) <= 1.5, (round(s2[0], 1), round(s2[1], 1)))
    s2b = max(((b[0] - a[0]), (b[1] - a[1])) for a, b in zip(dd, aa)) if aa else (999, 999)
    check("테두리로 끌어도 손을 떼면 그 자리 (±1.5px)", abs(s2b[0]) <= 1.5 and abs(s2b[1]) <= 1.5,
          (round(s2b[0], 1), round(s2b[1], 1)))
    page.screenshot(path=os.path.join(SHOT, "diary-v52-pen-drag-border-after.png"))

    # ==================================================================
    # 6. 아래로 세게 끌어도 종이가 함께 길어져 잘리지 않음 (끌기 끝 d41Grow)
    # ==================================================================
    aa_pts = pts(a2["paths"][0])
    ax = (min(p[0] for p in aa_pts) + max(p[0] for p in aa_pts)) / 2
    ay = (min(p[1] for p in aa_pts) + max(p[1] for p in aa_pts)) / 2
    d3, a3 = drag(page, a2["paperL"] + ax, a2["paperT"] + ay, 0, 240)
    a3_pts = pts(a3["paths"][0])
    bottom = max(p[1] for p in a3_pts) + a3["headH"]
    check("아래로 끈 그림이 종이 안에 들어옴 (끌기 끝에 종이가 늘어남)",
          bottom <= a3["scrollH"] + 1, (round(bottom, 1), a3["scrollH"]))
    check("아래로 끌어도 획의 이동 거리는 손가락 그대로 (±1.5px)",
          abs(max(b[1] - a[1] for a, b in zip(aa_pts, a3_pts)) - 240) <= 1.5,
          round(max(b[1] - a[1] for a, b in zip(aa_pts, a3_pts)), 1))
    page.screenshot(path=os.path.join(SHOT, "diary-v52-pen-drag-after.png"))

    # ==================================================================
    # 7. 앱에 저장 · 다시 열어도 그 자리
    # ==================================================================
    page.wait_for_timeout(1100)
    saved = page.evaluate(SAVED_PEN)
    live = page.evaluate(BOX)["pen"]
    ok_saved = bool(saved) and len(saved) == len(live)
    if ok_saved:
        diff = max(abs(saved[0]["p"][i] - live[0]["p"][i]) for i in range(len(saved[0]["p"])))
    else:
        diff = 999
    check("앱 저장(폰에 남는 기록)에도 옮긴 그림 좌표 그대로", diff <= 0.002,
          (round(diff, 4) if diff != 999 else saved))

    closed_pts = pts(page.evaluate(BOX)["paths"][0]) if page.evaluate(BOX)["paths"] else a3_pts
    page.locator("#sheet .d41-back").click()             # ‹ 뒤로 — 자동 저장
    page.wait_for_timeout(760)
    reopened = page.locator("#s-diary .d41-card").first
    check("다이어리 카드에 「손그림」 표시", "손그림" in (reopened.inner_text() or ""),
          (reopened.inner_text() or "")[:40])
    reopened.click()
    page.wait_for_timeout(900)
    r2 = page.evaluate(BOX)
    r2_pts = pts(r2["paths"][0]) if r2["paths"] else []
    keep = max(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(closed_pts, r2_pts)) if r2_pts else 999
    check("다시 열어도 그림이 옮긴 그 자리에 (±2px)", keep <= 2, round(keep, 1))
    page.screenshot(path=os.path.join(SHOT, "diary-v52-pen-reopen.png"))

    check("끌기 점검 중 콘솔/페이지 오류 없음", len(errs) == 0, errs[:4])
    ctx.close()
    browser.close()

print("")
if fails:
    print("FAILED (%d): %s" % (len(fails), ", ".join(fails)))
    sys.exit(1)
print("ALL PASS — v52")
