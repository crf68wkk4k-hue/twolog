"""투로그 v65 확인 — 사진첩에 들어올 때 위아래 흰 여백 · 위쪽에 잘린 사진 없음 (IMG_4849)

    python3 tests/v65.py

1) 버전 — sw.js «twolog-v65» · app.js APP_VERSION "v65"
2) 사진첩 첫 진입(앱을 켠 뒤 처음 여는 순간, 사진 있는 날 8개)
   · 아이콘 줄(🔍 📅 +) 아래 흰 여백 24px — 머리줄 높이 56 → 76px, scroll-padding-top 76px
   · 들어올 때 맨 아래(최근 날짜)부터 «온전히 들어가는 날짜»만 보임 (3개 이상)
   · 위쪽에 이전 날짜 사진이 잘려 걸치지 않음 (prev.bottom <= hdr.bottom)
   · 하단 탭바 위에도 흰 여백 20px 이상
   · 스크린샷 픽셀에서도 아이콘 아래 띠·탭바 위 띠가 배경색 그대로 (사진이 안 비침)
3) 위로 스크롤하면 이전 날짜들이 온전히 (사진 칸이 잘리지 않고) 올라옴
4) v64 규칙 유지 — 3열 · 간격 3px · 각진 정사각 · 좌우 20px · +N 오버레이(N = 전체 − 3)
5) 다크 모드 — 같은 여백 규칙 · 3열 3px 그대로
6) 콘솔/페이지 오류 0건 · 스크린샷 v65-photo-entry.png · v65-photo-scrolled.png
"""
import functools, http.server, json, os, re, socketserver, threading, time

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

# 사진이 있는 날 8개 — 예전 날짜가 위, 가장 최근이 아래 (맨 끝 날짜는 6장 → +3)
PHOTO_DAYS = [
    ("2026-08-19", "혼자 산책", 3),
    ("2026-10-18", "바닷가", 3),
    ("2026-10-25", "카페", 2),
    ("2026-11-04", "수원", 3),
    ("2026-11-08", "산책", 3),
    ("2026-11-14", "헝거게임", 3),
    ("2026-11-21", "롯데 리조트", 3),
    ("2026-11-29", "경주여행", 6),
]


def photos_js(prefix="v65"):
    rows = []
    for i, (date, album, n) in enumerate(PHOTO_DAYS):
        for k in range(n):
            rows.append({"id": "%s-%d-%d" % (prefix, i, k), "date": date, "album": album,
                         "title": "", "memo": "", "art": (i + k) % 12, "capBg": "#FFFFFF"})
    return rows


DIMS_JS = r"""() => {
  const sec = document.getElementById('s-photo');
  const scr = document.getElementById('screens');
  const hdr = sec.querySelector('.hdr');
  const body = sec.querySelector('.pbody');
  const pdays = sec.querySelector('.pdays');
  const tb = document.getElementById('tabbar');
  const hcs = getComputedStyle(hdr);
  const hb = hdr.getBoundingClientRect().bottom;
  const tt = tb.getBoundingClientRect().top;
  const icons = [...hdr.querySelectorAll('.round-btn')].map(b => b.getBoundingClientRect());
  const iconBottom = icons.length ? Math.max(...icons.map(r => r.bottom)) : hb;
  const iconTop = icons.length ? Math.min(...icons.map(r => r.top)) : hb;
  const days = [...sec.querySelectorAll('.pday')].map(d => {
    const r = d.getBoundingClientRect();
    const hd = d.querySelector('.pday-hd .d');
    const pics = [...d.querySelectorAll('.pola-pic')].map(p => p.getBoundingClientRect());
    return { t: hd ? hd.textContent.trim() : '?',
             top: Math.round(r.top * 10) / 10, bot: Math.round(r.bottom * 10) / 10,
             h: Math.round(r.height * 10) / 10,
             pics: pics.map(p => ({ top: Math.round(p.top * 10) / 10, bot: Math.round(p.bottom * 10) / 10,
                                    w: Math.round(p.width * 10) / 10, h: Math.round(p.height * 10) / 10 })) };
  });
  const inside = days.filter(d => d.top >= hb - 0.5 && d.bot <= tt + 0.5);
  const first = inside.length ? inside[0] : null;
  const prev = first ? days[days.indexOf(first) - 1] : null;
  return {
    hdrH: Math.round(hdr.getBoundingClientRect().height * 10) / 10,
    hdrTop: Math.round(hdr.getBoundingClientRect().top * 10) / 10,
    hdrBottom: Math.round(hb * 10) / 10,
    hdrCS: { h: hcs.height, pt: hcs.paddingTop, pb: hcs.paddingBottom, pos: hcs.position, bg: hcs.backgroundColor },
    iconTop: Math.round(iconTop * 10) / 10, iconBottom: Math.round(iconBottom * 10) / 10,
    tbTop: Math.round(tt * 10) / 10,
    clientH: scr.clientHeight, scrollH: scr.scrollHeight,
    scrollTop: Math.round(scr.scrollTop), maxScroll: Math.round(scr.scrollHeight - scr.clientHeight),
    scrPadBottom: getComputedStyle(scr).paddingBottom,
    snapPad: getComputedStyle(scr).scrollPaddingTop,
    bodyPadTop: getComputedStyle(body).paddingTop, bodyPadBottom: getComputedStyle(body).paddingBottom,
    pfit: sec.getAttribute('data-pfit'),
    n: days.length, days: days, insideCount: inside.length,
    firstTop: first ? first.top : null, firstDate: first ? first.t : '',
    prevBottom: prev ? prev.bot : null, prevDate: prev ? prev.t : '',
    topGap: first ? Math.round((first.top - iconBottom) * 10) / 10 : null,
    bottomGap: inside.length ? Math.round((tt - inside[inside.length - 1].bot) * 10) / 10 : null,
    // 잘려 걸친 날짜 — 화면 안에 일부만 보이는 날짜 (맨 위/맨 아래)
    cutTop: days.filter(d => d.bot > hb + 0.5 && d.top < hb - 0.5).map(d => [d.t, d.top, d.bot]),
    cutBottom: days.filter(d => d.top < tt - 0.5 && d.bot > tt + 0.5).map(d => [d.t, d.top, d.bot])
  };
}"""

GRID_JS = r"""() => {
  const sec = document.querySelector('#s-photo');
  const grid = sec.querySelector('.polas');
  const gcs = getComputedStyle(grid);
  const cells = [...grid.querySelectorAll('.pola')];
  const pic = cells[0].querySelector('.pola-pic');
  const pcs = getComputedStyle(pic);
  const more = sec.querySelector('.pola-more');
  const mCells = more ? [...more.closest('.polas').querySelectorAll('.pola')] : [];
  const moreCell = more ? mCells.findIndex(c => c.querySelector('.pola-more')) : -1;
  const mr = more ? more.getBoundingClientRect() : null;
  const cr = moreCell >= 0 ? mCells[moreCell].getBoundingClientRect() : null;
  const mcs = more ? getComputedStyle(more) : null;
  const rc = cells.map(c => c.getBoundingClientRect());
  const gridRect = grid.getBoundingClientRect();
  const phoneRect = document.querySelector('.phone').getBoundingClientRect();
  const hd = sec.querySelector('.pday-hd');
  const hdD = hd.querySelector('.d').getBoundingClientRect();
  return {
    cols: gcs.gridTemplateColumns.split(' ').length,
    gap: gcs.columnGap, rowGap: gcs.rowGap,
    padL: gcs.paddingLeft, padR: gcs.paddingRight,
    radius: pcs.borderTopLeftRadius, aspect: pcs.aspectRatio,
    cellW: Math.round(rc[0].width * 100) / 100, cellH: Math.round(rc[0].height * 100) / 100,
    gapsX: rc.length > 2 ? [Math.round((rc[1].left - rc[0].right) * 100) / 100,
                           Math.round((rc[2].left - rc[1].right) * 100) / 100] : [],
    gridL: Math.round(gridRect.left - phoneRect.left), gridR: Math.round(phoneRect.right - gridRect.right),
    photoL: Math.round((gridRect.left + parseFloat(gcs.paddingLeft)) - phoneRect.left),
    photoR: Math.round(phoneRect.right - (gridRect.right - parseFloat(gcs.paddingRight))),
    hdTextL: Math.round(hdD.left - phoneRect.left),
    expectCell: Math.round((gridRect.width - 40 - parseFloat(gcs.columnGap) * 2) / 3 * 100) / 100,
    moreText: more ? more.textContent.trim() : '', moreCell: moreCell, cells: mCells.length,
    moreBg: mcs ? mcs.backgroundColor : '', moreColor: mcs ? mcs.color : '',
    moreFs: mcs ? mcs.fontSize : '', moreFw: mcs ? mcs.fontWeight : '',
    moreFill: mr && cr ? Math.abs(mr.width - cr.width) <= 1 && Math.abs(mr.height - cr.height) <= 1 : false,
    moreRadius: mcs ? mcs.borderTopLeftRadius : ''
  };
}"""


def band_white(shot, y_css, dpr=2, x0=10, x1=380):
    """스크린샷의 한 줄(y)이 배경색(흰색/검정) 한 가지로만 칠해졌는지 — 사진이 비치지 않는지"""
    from PIL import Image
    im = Image.open(shot).convert("RGB")
    y = int(round(y_css * dpr))
    cols = [im.getpixel((x, y)) for x in range(int(x0 * dpr), int(x1 * dpr), 4)]
    first = cols[0]
    same = all(max(abs(c[i] - first[i]) for i in range(3)) <= 6 for c in cols)
    return {"y": y_css, "rgb": first, "same": same, "n": len(cols)}


def open_photo(page, wait=1400):
    page.evaluate("() => window.__app.go('photo')")
    page.wait_for_timeout(wait)


with sync_playwright() as p:
    browser = launch(p)

    # ------------------------------------------------------------------
    # 0. 버전
    # ------------------------------------------------------------------
    ctx0 = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                               has_touch=True, device_scale_factor=2)
    page0 = ctx0.new_page()
    sw = page0.request.get(URL + "sw.js").text()
    app_js = page0.request.get(URL + "app.js").text()
    check("sw.js 캐시 twolog-v65", 'const VERSION = "twolog-v65"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v65", 'var APP_VERSION = "v65"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))

    # 예시 데이터를 받아 «사진이 있는 날 8개» 를 넣은 상태를 만들어 둡니다
    page0.route(ESM, lambda route: route.fulfill(status=200, content_type="application/javascript", body=STUB))
    page0.goto(URL + "?demo=1", wait_until="networkidle")
    page0.wait_for_timeout(900)
    state = page0.evaluate("() => JSON.parse(JSON.stringify(window.__app.state))")
    state["photos"] = photos_js()
    # 예전 달 사진도 모두 보이도록(이번 달 제한 없음) 그대로 둡니다
    seed = json.dumps(state, ensure_ascii=False)
    page0.close()
    ctx0.close()

    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                              has_touch=True, device_scale_factor=2)
    ctx.add_init_script("window.__TWOLOG_MODE = 'local';"
                        "try{localStorage.setItem('twolog:v1:state', %s);}catch(e){}"
                        % json.dumps(seed))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    page.route(ESM, lambda route: route.fulfill(status=200, content_type="application/javascript", body=STUB))
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(1200)
    check("시드 상태로 부팅 — 사진 %d장" % len(state["photos"]),
          page.evaluate("() => window.__app.state.photos.length") == len(state["photos"]),
          page.evaluate("() => window.__app.state.photos.length"))

    # ==================================================================
    # 1. 사진첩 «첫 진입» — 위아래 흰 여백 · 잘린 사진 없음
    # ==================================================================
    open_photo(page, 1500)
    dd = page.evaluate(DIMS_JS)
    entry_shot = os.path.join(SHOT, "v65-photo-entry.png")
    page.screenshot(path=entry_shot)

    check("사진첩 머리줄 높이 76px · 위 10 / 아래 24", dd["hdrH"] == 76 and dd["hdrCS"]["pt"] == "10px"
          and dd["hdrCS"]["pb"] == "24px", dd["hdrCS"])
    check("머리줄은 화면 위에 고정(sticky) · 불투명 배경", dd["hdrCS"]["pos"] == "sticky"
          and dd["hdrCS"]["bg"] in ("rgb(255, 255, 255)", "rgb(17, 17, 17)"), dd["hdrCS"])
    check("아이콘 줄 아래 흰 여백 20px 이상 (아이콘 %s → 첫 날짜 %s = %s px)"
          % (dd["iconBottom"], dd["firstTop"], dd["topGap"]),
          dd["topGap"] is not None and dd["topGap"] >= 20, dd["topGap"])
    check("맨 아래(최근 날짜)로 열림 — 스크롤 끝", abs(dd["scrollTop"] - dd["maxScroll"]) <= 1,
          (dd["scrollTop"], dd["maxScroll"]))
    check("위쪽에 잘려 걸친 이전 날짜 사진 없음 (prev.bottom %s <= hdr.bottom %s)"
          % (dd["prevBottom"], dd["hdrBottom"]),
          dd["prevBottom"] is None or dd["prevBottom"] <= dd["hdrBottom"] + 0.5, dd["prevBottom"])
    check("화면에 일부만 보이는 날짜 0개 (위·아래)", not dd["cutTop"] and not dd["cutBottom"],
          (dd["cutTop"], dd["cutBottom"]))
    check("온전히 보이는 날짜 3개 이상", dd["insideCount"] >= 3, (dd["insideCount"], dd["pfit"]))
    check("마지막 날짜(가장 최근)가 화면에 있음", dd["days"][-1]["t"] == dd["days"][-1]["t"]
          and dd["days"][-1]["bot"] <= dd["tbTop"], dd["days"][-1])
    check("하단 탭바 위 흰 여백 20px 이상 (%s px)" % dd["bottomGap"],
          dd["bottomGap"] is not None and dd["bottomGap"] >= 20, dd["bottomGap"])
    check("스크롤 멈춤 위치도 머리줄 아래(76px)", dd["snapPad"] == "76px", dd["snapPad"])

    # 픽셀 — 아이콘 아래 띠와 탭바 위 띠가 배경색 한 가지 (사진이 비치지 않음)
    w1 = band_white(entry_shot, dd["hdrBottom"] - 8)
    check("스크린샷 — 아이콘 아래 흰 띠가 배경색 그대로", w1["same"] and min(w1["rgb"]) >= 250, w1)
    w2 = band_white(entry_shot, dd["tbTop"] - 12)
    check("스크린샷 — 탭바 위 띠가 배경색 그대로", w2["same"] and min(w2["rgb"]) >= 250, w2)
    # 이전 날짜 사진이 머리줄 띠 안으로 새어 나오지 않는지 (hdr 안쪽 줄도 확인)
    w0 = band_white(entry_shot, dd["hdrBottom"] - 2)
    check("스크린샷 — 머리줄 바로 아래 2px 도 배경색", w0["same"] and min(w0["rgb"]) >= 250, w0)

    # ==================================================================
    # 2. 위로 스크롤 — 이전 날짜들이 온전히 올라옴
    # ==================================================================
    def scroll_up_by(px, wait=700):
        page.evaluate("(px) => { const s = document.getElementById('screens'); s.scrollTop -= px; }", px)
        page.wait_for_timeout(wait)

    scroll_up_by(360)
    up1 = page.evaluate(DIMS_JS)
    check("위로 스크롤해도 머리줄은 그대로 76px 고정", up1["hdrH"] == 76 and up1["hdrBottom"] == 76,
          (up1["hdrH"], up1["hdrBottom"]))
    # (스크롤하는 중에는 맨 아래 날짜가 일부만 보이는 게 자연스러워요 — 위쪽만 안 잘리면 됩니다)
    check("위로 스크롤 — 맨 위 날짜가 머리줄에 잘리지 않음", not up1["cutTop"], up1["cutTop"])
    check("위로 스크롤 — 이전 날짜가 새로 올라와 온전히 보임 (지금 %s)" % up1["firstDate"],
          up1["insideCount"] >= 3 and up1["firstDate"] != dd["firstDate"],
          (dd["firstDate"], up1["firstDate"], up1["insideCount"]))
    check("위로 스크롤 — 첫 날짜도 머리줄 아래 20px 이상", up1["topGap"] >= 20, up1["topGap"])
    first_in = [d for d in up1["days"] if d["top"] >= up1["hdrBottom"] - 0.5][0]
    shots_pics = first_in["pics"]
    check("위로 스크롤 — 온전히 보이는 날짜의 사진 칸이 잘리지 않고 정사각 (%s)" % first_in["t"],
          len(shots_pics) >= 1 and all(abs(p["w"] - p["h"]) <= 0.6 for p in shots_pics)
          and shots_pics[0]["top"] >= up1["hdrBottom"] - 0.5, shots_pics[:2])

    # 맨 위까지 — 첫 날짜가 온전히 보이는지
    page.evaluate("() => { document.getElementById('screens').scrollTop = 0; }")
    page.wait_for_timeout(700)
    top = page.evaluate(DIMS_JS)
    check("맨 위까지 올리면 첫 날짜가 온전히 보임 (%s)" % top["days"][0]["t"],
          top["days"][0]["top"] >= 76 - 0.5 and top["days"][0]["bot"] <= top["tbTop"],
          (top["days"][0]["top"], top["days"][0]["bot"]))
    check("맨 위에서도 사진이 머리줄에 가리지 않음", top["days"][0]["top"] >= top["hdrBottom"] - 0.5,
          (top["days"][0]["top"], top["hdrBottom"]))

    # 위로 스크롤한 화면 스크린샷 — 사진첩에 다시 들어간 뒤(진입 = 맨 아래) 두 날짜만큼 위로
    page.evaluate("() => window.__app.go('home')")
    page.wait_for_timeout(300)
    open_photo(page, 1300)
    page.evaluate("""() => {
      const scr = document.getElementById('screens');
      const days = [...document.querySelectorAll('#s-photo .pday')];
      const hb = document.querySelector('#s-photo .hdr').getBoundingClientRect().bottom;
      // 지금 맨 위에 온전히 보이는 날짜에서 «두 날짜 위» 로 (위로 스크롤)
      const first = days.findIndex(d => d.getBoundingClientRect().top >= hb - 0.5);
      const step = days[0].getBoundingClientRect().height + 20;
      if (first > 1) scr.scrollTop -= 2 * step;
    }""")
    page.wait_for_timeout(800)
    scrolled_shot = os.path.join(SHOT, "v65-photo-scrolled.png")
    page.screenshot(path=scrolled_shot)
    sc = page.evaluate(DIMS_JS)
    check("스크린샷용 위로 스크롤 — 날짜 3개 온전히 · 위가 잘리지 않음",
          sc["insideCount"] >= 3 and not sc["cutTop"],
          (sc["insideCount"], sc["cutTop"], sc["cutBottom"]))
    check("스크린샷용 위로 스크롤 — 위 여백 20px 이상", sc["topGap"] >= 20, sc["topGap"])
    check("스크린샷용 위로 스크롤 — 진입 화면과 다른 날짜가 맨 위 (%s)" % sc["firstDate"],
          sc["firstDate"] != dd["firstDate"], (dd["firstDate"], sc["firstDate"]))

    # ==================================================================
    # 3. v64 규칙 유지 — 3열 · 3px · 각진 정사각 · 좌우 20px · +N
    # ==================================================================
    page.evaluate("""() => {
      const cont = document.getElementById('screens');
      const sec = document.getElementById('s-photo');
      const day = [...sec.querySelectorAll('.pday')].pop();
      cont.scrollTop += day.getBoundingClientRect().top - sec.querySelector('.hdr').getBoundingClientRect().bottom - 2;
    }""")
    page.wait_for_timeout(600)
    g = page.evaluate(GRID_JS)
    check("3열 그리드", g["cols"] == 3, g["cols"])
    check("칸 사이 간격 3px (가로·세로)", g["gap"] == "3px" and g["rowGap"] == "3px", (g["gap"], g["rowGap"]))
    check("좌우 20px", g["padL"] == "20px" and g["padR"] == "20px", (g["padL"], g["padR"]))
    check("칸 폭 = (콘텐츠 − 3×2) ÷ 3 ≈ 114.7px", abs(g["cellW"] - g["expectCell"]) <= 0.5,
          (g["cellW"], g["expectCell"]))
    check("사진 사이 실제 간격 3px", g["gapsX"] == [3, 3], g["gapsX"])
    check("칸은 정확히 정사각 · 각진 모서리", abs(g["cellW"] - g["cellH"]) <= 0.5
          and g["radius"] in ("0px", "0") and g["aspect"] in ("1 / 1", "1/1"),
          (g["cellW"], g["cellH"], g["radius"], g["aspect"]))
    check("날짜 머리와 사진 왼쪽 정렬 (20px)", g["hdTextL"] == 20 and g["photoL"] == 20 and g["photoR"] == 20,
          (g["hdTextL"], g["photoL"], g["photoR"]))
    check("6장 날짜 — 세 번째 칸에 +3", g["moreText"] == "+3" and g["moreCell"] == 2 and g["cells"] == 3,
          (g["moreText"], g["moreCell"], g["cells"]))
    check("+N 막은 검정 40% · 흰 16px/600 · 칸을 꽉 덮음 · 각진 모서리",
          g["moreBg"] == "rgba(0, 0, 0, 0.4)" and g["moreColor"] == "rgb(255, 255, 255)"
          and g["moreFs"] == "16px" and g["moreFw"] == "600" and g["moreFill"]
          and g["moreRadius"] in ("0px", "0"), g)

    # ==================================================================
    # 4. 다크 모드 — 같은 여백·3열 3px
    # ==================================================================
    page.evaluate("() => window.__app.setMode('dark')")
    page.wait_for_timeout(500)
    page.evaluate("() => window.__app.go('home')")
    page.wait_for_timeout(300)
    open_photo(page, 1300)
    dk = page.evaluate(DIMS_JS)
    dark_shot = os.path.join(SHOT, "v65-photo-dark.png")
    page.screenshot(path=dark_shot)
    check("다크 — 머리줄 76px · 아이콘 아래 여백 20px 이상", dk["hdrH"] == 76 and dk["topGap"] >= 20,
          (dk["hdrH"], dk["topGap"]))
    check("다크 — 위쪽에 잘린 이전 날짜 없음 · 일부만 보이는 날짜 0개",
          (dk["prevBottom"] is None or dk["prevBottom"] <= dk["hdrBottom"] + 0.5)
          and not dk["cutTop"] and not dk["cutBottom"],
          (dk["prevBottom"], dk["cutTop"], dk["cutBottom"]))
    check("다크 — 하단 여백 20px 이상", dk["bottomGap"] >= 20, dk["bottomGap"])
    page.evaluate("""() => {
      const cont = document.getElementById('screens');
      const sec = document.getElementById('s-photo');
      const day = [...sec.querySelectorAll('.pday')].pop();
      cont.scrollTop += day.getBoundingClientRect().top - sec.querySelector('.hdr').getBoundingClientRect().bottom - 2;
    }""")
    page.wait_for_timeout(500)
    gd = page.evaluate(GRID_JS)
    check("다크 — 3열 · 3px · 정사각 · 좌우 20px 그대로",
          gd["cols"] == 3 and gd["gap"] == "3px" and gd["gapsX"] == [3, 3]
          and abs(gd["cellW"] - gd["cellH"]) <= 0.5 and gd["photoL"] == 20 and gd["photoR"] == 20, gd)
    wd = band_white(dark_shot, dk["hdrBottom"] - 8)
    check("다크 스크린샷 — 아이콘 아래 띠가 어두운 배경 한 가지", wd["same"] and max(wd["rgb"]) <= 40, wd)

    check("콘솔 오류 없음", not errs, errs[:3])

    browser.close()

print("\n실패:", ", ".join(fails) if fails else "없음")
raise SystemExit(1 if fails else 0)
