"""투로그 v52 확인 (터치) — 진짜 «터치» 입력(CDP Input.dispatchTouchEvent)으로 그림을 끌어 봅니다.

    python3 tests/touch_v52.py

Chromium 도 touch-action:auto 인 스크롤 상자(.d41-canvas) 안에서 터치를 끌면 스크롤로
가로채는데(아이폰 Safari 와 같은 성질), touchstart 에서 기본 동작을 막은 뒤에는 그림이
손가락을 그대로 따라와야 해요. v52 전 코드에서는 그림이 10px쯤 따라오다 멈췄습니다.
"""
import functools, http.server, os, re, socketserver, threading, time, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOT = os.path.abspath(os.path.join(ROOT, "..", "downloads", "twolog-screens"))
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
handler = functools.partial(Quiet, directory=ROOT)
httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
PORT = httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()
time.sleep(0.7)
URL = "http://127.0.0.1:%d/" % PORT

LIB = "/workspace/.libs/usr/lib/x86_64-linux-gnu"
CHROMES = [None,
           "/workspace/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell",
           "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome"]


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


SEED = """() => {
  const st = JSON.parse(JSON.stringify(window.__app.state));
  st.couple.me = '소영'; st.couple.you = '준영';
  st.lists = (st.lists || []).concat([{ id: 'Lt52', title: '그림판', emoji: '', kind: 'memo', items: [] }]);
  st.groups = st.groups || {}; st.groups['list:Lt52'] = [];
  st.noteOrder = (st.noteOrder || []).filter(k => k !== 'list:Lt52').concat(['list:Lt52']);
  return JSON.stringify(st);
}"""

PATHS = """() => [...document.querySelectorAll('#d41Pen path')].map(p => p.getAttribute('d'))"""
PEN_LIVE = """([pts, pid]) => {
  const svg = document.getElementById('d41Pen'); const r = document.getElementById('d41Paper').getBoundingClientRect();
  const mk = (t, p) => new PointerEvent(t, {pointerId: pid, pointerType: 'touch', isPrimary: true,
    clientX: r.left + p[0], clientY: r.top + p[1], bubbles: true, cancelable: true});
  svg.dispatchEvent(mk('pointerdown', pts[0]));
  for (let i = 1; i < pts.length; i++) svg.dispatchEvent(mk('pointermove', pts[i]));
  svg.__lastPt = pts[pts.length - 1];
}"""
PEN_UP = """(pid) => {
  const svg = document.getElementById('d41Pen'); const r = document.getElementById('d41Paper').getBoundingClientRect();
  const l = svg.__lastPt || [0, 0];
  svg.dispatchEvent(new PointerEvent('pointerup', {pointerId: pid, pointerType: 'touch', isPrimary: true,
    clientX: r.left + l[0], clientY: r.top + l[1], bubbles: true, cancelable: true}));
}"""


def pts(d):
    return [(float(a), float(b)) for a, b in re.findall(r"[ML](-?[\d.]+) (-?[\d.]+)", d or "")]


with sync_playwright() as p:
    browser = launch(p)
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                              device_scale_factor=2)
    ctx.add_init_script("window.__TWOLOG_MODE = 'local';")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    cdp = ctx.new_cdp_session(page)

    def touch(kind, x=None, y=None):
        tp = [] if kind == "touchEnd" else [{"x": x, "y": y, "id": 1, "radiusX": 8, "radiusY": 8, "force": 1}]
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": tp})

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(600)
    page.evaluate("(s) => localStorage.setItem('twolog:v1:state', s)", page.evaluate(SEED))
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(900)
    page.locator("#tabbar .tab").nth(2).click()
    page.wait_for_timeout(700)
    page.locator("#s-diary .lchip", has_text="그림판").first.click()
    page.wait_for_timeout(520)
    page.locator("#s-diary .d41-new").click()
    page.wait_for_timeout(820)

    page.locator("#sheet .d41-tool[aria-label='펜 그리기']").click()
    page.wait_for_timeout(420)
    page.evaluate(PEN_LIVE, [[[60, 600], [330, 600]], 7777])
    page.evaluate(PEN_UP, 7777)
    page.wait_for_timeout(400)
    page.locator("#sheet .d41-tool[aria-label='글씨']").click()
    page.wait_for_timeout(450)

    paper = page.evaluate("() => { const r = document.getElementById('d41Paper').getBoundingClientRect();"
                          " return {l: r.left, t: r.top, scrollH: document.getElementById('d41Canvas').scrollHeight,"
                          " clientH: document.getElementById('d41Canvas').clientHeight}; }")
    before = pts(page.evaluate(PATHS)[0])

    # 진짜 터치로 선 가운데(195,600)를 잡아 (25, -35) 만큼 끌어요
    sx, sy = paper["l"] + 195, paper["t"] + 600
    touch("touchStart", sx, sy)
    for i in range(1, 13):
        touch("touchMove", sx + 25 * i / 12, sy - 35 * i / 12)
        page.wait_for_timeout(16)
    page.wait_for_timeout(240)
    during = pts(page.evaluate(PATHS)[0])
    page.screenshot(path=os.path.join(SHOT, "diary-v52-touch-drag-during.png"))
    touch("touchEnd")
    page.wait_for_timeout(420)
    after = pts(page.evaluate(PATHS)[0])

    sh = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(before, during)]
    sa = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(before, after)]
    print("before", before)
    print("during", during)
    print("after ", after)
    check("진짜 터치로 끌어도 그림이 손가락 거리(25, -35) 그대로 따라옴 — ±2px",
          all(abs(x - 25) <= 2 and abs(y + 35) <= 2 for x, y in sh), sh)
    check("손을 뗀 뒤에도 그 자리 (±2px)", all(abs(x - 25) <= 2 and abs(y + 35) <= 2 for x, y in sa), sa)
    check("끄는 동안 페이지가 스크롤되지 않음", page.evaluate("document.getElementById('d41Canvas').scrollTop") == 0,
          page.evaluate("document.getElementById('d41Canvas').scrollTop"))
    check("콘솔 오류 없음", len(errs) == 0, errs[:3])
    page.screenshot(path=os.path.join(SHOT, "diary-v52-touch-drag-after.png"))
    browser.close()

print("")
print("FAILED: " + ", ".join(fails) if fails else "ALL PASS — touch")
sys.exit(1 if fails else 0)
