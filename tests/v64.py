"""투로그 v64 확인 — 사진첩 3열 그리드 간격 8px → 3px (예전 갤러리 규격)

    python3 tests/v64.py

1) 버전 — sw.js «twolog-v64» · app.js APP_VERSION "v64"
2) 사진첩 3열 — 간격 3px(가로·세로) · 좌우 20px(날짜 머리와 왼쪽 정렬) · 각진 정사각
   · 390px 화면 칸 폭 114.7px (v63 의 8px 때는 111px) · 1~2장인 날도 같은 칸 크기
   · 4장 이상이면 세 번째 칸에 +N(검정 40% 막 · 흰 16px/600)
   · 스크린샷 픽셀에서도 사진 사이 흰 선이 3px (DPR 2 → 6px)
3) 다크 모드 — 같은 3열·3px·칸 크기
4) 360px · 430px 화면에서도 3열·3px·좌우 20px
5) 라이트·다크 가시성 · 잘림/겹침 점검 + 스크린샷(v64-*.png)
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


# ------------------------------------------------------------------ 공용 점검 스크립트
AUDIT_JS = r"""
(skipPhoto) => {
  const onPhoto = el => !!skipPhoto && !!el.closest('.pcell.has, .pola, .dg-cell');
  const parse = c => {
    const m = String(c).match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(',').map(x => parseFloat(x));
    return { r:p[0], g:p[1], b:p[2], a: p.length>3 ? p[3] : 1 };
  };
  const lum = c => {
    const f = v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055,2.4); };
    return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b);
  };
  const mix = (top, bot) => ({ r: top.r*top.a + bot.r*(1-top.a), g: top.g*top.a + bot.g*(1-top.a),
                               b: top.b*top.a + bot.b*(1-top.a), a:1 });
  const bgOf = el => {
    let cur = el, acc = null;
    while (cur) {
      const cs = getComputedStyle(cur);
      const c = parse(cs.backgroundColor);
      if (c && c.a > 0) acc = acc ? mix(acc, c) : c;
      if (c && c.a >= 0.999) return acc;
      cur = cur.parentElement;
    }
    const body = parse(getComputedStyle(document.body).backgroundColor) || {r:255,g:255,b:255,a:1};
    return acc ? mix(acc, body) : body;
  };
  const out = [];
  const walk = el => {
    for (const ch of el.children) {
      const cs = getComputedStyle(ch);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
      const own = [...ch.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim())
        .map(n => n.textContent.trim()).join(' ');
      if (own && !onPhoto(ch)) {
        const fg = parse(cs.color);
        if (fg) {
          let f = fg;
          if (fg.a < 1) f = mix(fg, bgOf(ch));
          const bg = bgOf(ch);
          const L1 = lum(f), L2 = lum(bg);
          const ratio = (Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05);
          out.push({ t: own.slice(0,24), ratio: Math.round(ratio*100)/100,
                     color: cs.color, bg: 'rgb(' + Math.round(bg.r) + ', ' + Math.round(bg.g) + ', ' + Math.round(bg.b) + ')',
                     fs: cs.fontSize, fw: cs.fontWeight });
        }
      }
      walk(ch);
    }
  };
  walk(document.querySelector('.phone'));
  return out;
}
"""

CLIP_JS = r"""
() => {
  const phone = document.querySelector('.phone').getBoundingClientRect();
  const bad = [];
  document.querySelectorAll('.phone *').forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
    const hasText = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!hasText) return;
    const fs = parseFloat(cs.fontSize);
    const lh = cs.lineHeight === 'normal' ? fs * 1.2 : parseFloat(cs.lineHeight);
    if (lh + 0.6 < fs) bad.push({ k: 'line-height', t: el.textContent.trim().slice(0, 20), fs, lh });
    const ox = cs.overflowX, oy = cs.overflowY;
    if ((ox === 'hidden' || ox === 'clip') && el.scrollWidth > el.clientWidth + 2 &&
        cs.textOverflow !== 'ellipsis' && cs.whiteSpace === 'nowrap') {
      bad.push({ k: 'cut-x', t: el.textContent.trim().slice(0, 20), sw: el.scrollWidth, cw: el.clientWidth });
    }
    if ((oy === 'hidden' || oy === 'clip') && el.scrollHeight > el.clientHeight + 3 &&
        el.clientHeight > 0 && el.children.length === 0) {
      bad.push({ k: 'cut-y', t: el.textContent.trim().slice(0, 20), sh: el.scrollHeight, ch: el.clientHeight });
    }
    const r = el.getBoundingClientRect();
    let scroller = el.parentElement, hScroll = false;
    while (scroller) {
      const sc = getComputedStyle(scroller);
      if ((sc.overflowX === 'auto' || sc.overflowX === 'scroll') && scroller.scrollWidth > scroller.clientWidth) { hScroll = true; break; }
      scroller = scroller.parentElement;
    }
    if (!hScroll && r.width > 0 && r.height > 0 && (r.right > phone.right + 2 || r.left < phone.left - 2)) {
      bad.push({ k: 'outside', t: el.textContent.trim().slice(0, 20),
                 left: Math.round(r.left), right: Math.round(r.right) });
    }
  });
  return bad;
}
"""


def audit(page, label, min_ratio=2.9, skip_photo=False):
    rows = page.evaluate(AUDIT_JS, skip_photo)
    bad = [r for r in rows if r["ratio"] < min_ratio]
    check("가시성 · %s — 글자 %d개 모두 읽힘" % (label, len(rows)), not bad,
          [(r["t"], r["ratio"], r["color"], r["bg"]) for r in bad[:5]])
    return bad


def clip_audit(page, label):
    bad = page.evaluate(CLIP_JS)
    bad = [b for b in bad if b["k"] not in ("outside",)
           or not (b["t"].startswith("여행") or b["t"].startswith("주"))]
    check("잘림·겹침 없음 · %s" % label, not bad, bad[:6])
    return bad


SCROLL_CAL = """() => {
  const m = document.querySelector('#s-photo .pcal-m[data-ym="2026-11"]');
  const cont = document.getElementById('screens');
  if (m && cont) cont.scrollTop += m.getBoundingClientRect().top - cont.getBoundingClientRect().top - 118;
}"""


def close_sheet(page):
    if page.locator("#sheetWrap.open").count():
        page.keyboard.press("Escape")
        page.wait_for_timeout(350)


def lum(rgb):
    def f(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2])


def ratio(rgb, bg):
    a, b = lum(rgb), lum(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def rgb_of(css_color):
    m = re.search(r"rgba?\(([^)]+)\)", css_color)
    p = [float(x) for x in m.group(1).split(",")]
    return tuple(int(x) for x in p[:3])


GRID_JS = r"""() => {
  const sec = document.querySelector('#s-photo');
  const grid = sec.querySelector('.polas');
  const gcs = getComputedStyle(grid);
  const cells = [...grid.querySelectorAll('.pola')];
  const pic = cells[0].querySelector('.pola-pic');
  const pcs = getComputedStyle(pic);
  const more = sec.querySelector('.pola-more');
  const moreGrid = more ? more.closest('.polas') : null;
  const mCells = moreGrid ? [...moreGrid.querySelectorAll('.pola')] : [];
  const moreCell = more ? mCells.findIndex(c => c.querySelector('.pola-more')) : -1;
  const mr = more ? more.getBoundingClientRect() : null;
  const cr = moreCell >= 0 ? mCells[moreCell].getBoundingClientRect() : null;
  const mcs = more ? getComputedStyle(more) : null;
  const oneGrid = [...sec.querySelectorAll('.polas')].find(g => g.querySelectorAll('.pola').length === 1);
  const oneCell = oneGrid ? oneGrid.querySelector('.pola').getBoundingClientRect() : null;
  const rc = cells.map(c => c.getBoundingClientRect());
  const gridRect = grid.getBoundingClientRect();
  const phoneRect = document.querySelector('.phone').getBoundingClientRect();
  const hd = sec.querySelector('.pday-hd');
  const hdRect = hd.getBoundingClientRect();
  const hdD = hd.querySelector('.d').getBoundingClientRect();
  const gapX1 = rc.length > 1 ? Math.round((rc[1].left - rc[0].right) * 100) / 100 : null;
  const gapX2 = rc.length > 2 ? Math.round((rc[2].left - rc[1].right) * 100) / 100 : null;
  return {
    cols: gcs.gridTemplateColumns.split(' ').length,
    colKinds: [...new Set(gcs.gridTemplateColumns.split(' ').map(v => v.replace(/[0-9.]+px/, '')))],
    colW: gcs.gridTemplateColumns.split(' ')[0],
    gap: gcs.columnGap, rowGap: gcs.rowGap,
    padL: gcs.paddingLeft, padR: gcs.paddingRight,
    radius: pcs.borderTopLeftRadius, aspect: pcs.aspectRatio,
    cellW: Math.round(rc[0].width * 100) / 100, cellH: Math.round(rc[0].height * 100) / 100,
    cellWs: rc.map(r => Math.round(r.width * 100) / 100),
    gapsX: [gapX1, gapX2],
    oneCellW: oneCell ? Math.round(oneCell.width * 100) / 100 : 0,
    gridL: Math.round(gridRect.left - phoneRect.left),
    gridR: Math.round(phoneRect.right - gridRect.right),
    photoL: Math.round((gridRect.left + parseFloat(gcs.paddingLeft)) - phoneRect.left),
    photoR: Math.round(phoneRect.right - (gridRect.right - parseFloat(gcs.paddingRight))),
    hdL: Math.round(hdRect.left - phoneRect.left),
    hdTextL: Math.round(hdD.left - phoneRect.left),
    hdTextR: Math.round(phoneRect.right - hdD.right),
    edges: rc.length >= 3 ? [rc[0].right, rc[1].left, rc[1].right, rc[2].left] : [],
    midY: rc[0].top + rc[0].height / 2,
    padSampleX: gridRect.left + 10,
    gapPx: parseFloat(gcs.columnGap),
    expectCell: Math.round((gridRect.width - 40 - parseFloat(gcs.columnGap) * 2) / 3 * 100) / 100,
    moreText: more ? more.textContent.trim() : '',
    moreCell: moreCell, cells: mCells.length,
    moreBg: mcs ? mcs.backgroundColor : '', moreColor: mcs ? mcs.color : '',
    moreFs: mcs ? mcs.fontSize : '', moreFw: mcs ? mcs.fontWeight : '',
    moreFill: mr && cr ? Math.abs(mr.width - cr.width) <= 1 && Math.abs(mr.height - cr.height) <= 1 : false,
    moreRadius: mcs ? mcs.borderTopLeftRadius : '',
    hdGap: getComputedStyle(hd.closest('.pday') || hd).marginBottom,
    dayGap: getComputedStyle(sec.querySelector('.pdays')).rowGap
  };
}"""


def gap_pixels(shot, edges, mid_y, pad_x, dpr=2):
    """페이지 스크린샷에서 이웃한 사진 사이 «배경색 선» 의 실제 폭을 픽셀로 잰다 (DPR 2).

    edges = [c0.right, c1.left, c1.right, c2.left] (CSS px) · pad_x = 그리드 왼쪽 여백 안쪽 점
    """
    from PIL import Image
    im = Image.open(shot).convert("RGB")
    y = int(round(mid_y * dpr))
    bg = im.getpixel((int(round(pad_x * dpr)), y))

    def band(a, b):
        xs = range(int(round(a * dpr)), int(round(b * dpr)))
        cols = [im.getpixel((x, y)) for x in xs]
        match = [all(abs(c[i] - bg[i]) <= 8 for i in range(3)) for c in cols]
        # 양 끝 열은 사진 가장자리의 반픽셀(안티에일리어싱)이 섞일 수 있어 가운데만 본다
        return {"device": len(cols), "css": round(len(cols) / dpr, 2),
                "isBg": all(match[1:-1]) and len(cols) >= 4, "match": match, "px": cols}

    return {"bg": bg, "edges_px": [round(e * dpr, 1) for e in edges],
            "gap1": band(edges[0], edges[1]), "gap2": band(edges[2], edges[3])}


with sync_playwright() as p:
    browser = launch(p)

    ctx = new_ctx(browser)
    ctx.add_init_script("window.__TWOLOG_MODE = 'local';")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    stub_route(page)

    # ==================================================================
    # 0. 버전
    # ==================================================================
    sw = page.request.get(URL + "sw.js").text()
    app_js = page.request.get(URL + "app.js").text()
    check("sw.js 캐시 twolog-v64", 'const VERSION = "twolog-v64"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v64", 'var APP_VERSION = "v64"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(1100)

    # ==================================================================
    # 1. 사진첩 — 3열 · 간격 3px · 각진 정사각 · 세 번째 칸 +N (라이트)
    # ==================================================================
    page.evaluate("""() => {
      const S = window.__app.state;
      S.photos.push({ id: 'ph-v64-one', date: '2026-11-10', album: '혼자 산책', title: '한 장', place: '수원', memo: '', art: 3, capBg: '#FFFFFF' });
      window.__app.rerender();
    }""")
    page.evaluate("() => window.__app.go('photo')")
    page.wait_for_timeout(900)
    page.evaluate("""() => {
      const cont = document.getElementById('screens');
      const heads = [...document.querySelectorAll('#s-photo .pday-hd')];
      if (heads.length) cont.scrollTop += heads[0].getBoundingClientRect().top - cont.getBoundingClientRect().top - 70;
    }""")
    page.wait_for_timeout(300)

    ph = page.evaluate(GRID_JS)
    check("사진첩 3열", ph["cols"] == 3 and ph["cells"] >= 3, (ph["cols"], ph["cells"]))
    check("셋 다 같은 폭(1fr)", len(ph["colKinds"]) == 1 or set(ph["colKinds"]) == {""}, ph["colKinds"])
    check("그리드 간격 3px (가로·세로)", ph["gap"] == "3px" and ph["rowGap"] == "3px",
          (ph["gap"], ph["rowGap"]))
    check("좌우 여백 20px", ph["padL"] == "20px" and ph["padR"] == "20px", (ph["padL"], ph["padR"]))
    check("칸 폭 = (콘텐츠 폭 − 3px×2) ÷ 3 ≈ 114.7px", abs(ph["cellW"] - ph["expectCell"]) <= 0.5,
          (ph["cellW"], ph["expectCell"]))
    check("390px 화면에서 칸 폭 114~116px (v63 8px 일 때 111px)", 114 <= ph["cellW"] <= 116, ph["cellW"])
    check("사진 사이 실제 간격 3px", ph["gapsX"] == [3, 3], ph["gapsX"])
    check("셋 칸 폭이 모두 같음", max(ph["cellWs"]) - min(ph["cellWs"]) <= 0.5, ph["cellWs"])
    check("칸은 정확히 정사각 (1/1)", abs(ph["cellW"] - ph["cellH"]) <= 0.5 and ph["aspect"] in ("1 / 1", "1/1"),
          (ph["cellW"], ph["cellH"], ph["aspect"]))
    check("사진 칸 각진 모서리(0)", ph["radius"] in ("0px", "0"), ph["radius"])
    check("1장인 날도 같은 칸 크기", ph["oneCellW"] and abs(ph["oneCellW"] - ph["cellW"]) <= 0.5,
          (ph["oneCellW"], ph["cellW"]))
    check("좌우 균형 — 왼쪽·오른쪽 여백이 같음", abs(ph["gridL"] - ph["gridR"]) <= 1, (ph["gridL"], ph["gridR"]))
    check("날짜 머리와 사진 왼쪽 정렬 (둘 다 20px)", ph["hdTextL"] == 20 and ph["photoL"] == 20
          and ph["photoR"] == 20, (ph["hdTextL"], ph["photoL"], ph["photoR"]))
    check("4장 이상이면 세 번째 칸에 +N (N = 전체 − 3)",
          ph["moreText"] == "+3" and ph["moreCell"] == 2 and ph["cells"] == 3,
          (ph["moreText"], ph["moreCell"], ph["cells"]))
    check("+N 막은 검정 40% · 흰 글씨 16px/600 · 칸을 꽉 덮음",
          ph["moreBg"] == "rgba(0, 0, 0, 0.4)" and ph["moreColor"] == "rgb(255, 255, 255)"
          and ph["moreFs"] == "16px" and ph["moreFw"] == "600" and ph["moreFill"], ph)
    check("+N 도 각진 모서리", ph["moreRadius"] in ("0px", "0"), ph["moreRadius"])

    light_shot = os.path.join(SHOT, "v64-photo-light.png")
    page.screenshot(path=light_shot)
    px = gap_pixels(light_shot, ph["edges"], ph["midY"], ph["padSampleX"])
    check("스크린샷 픽셀 — 사진 사이 배경 선이 배경색 그대로 3px (DPR 2 → 6px)",
          px["gap1"]["device"] == 6 and px["gap2"]["device"] == 6
          and px["gap1"]["isBg"] and px["gap2"]["isBg"], px)
    audit(page, "사진첩 · 라이트", skip_photo=True)
    clip_audit(page, "사진첩 · 라이트")

    # ==================================================================
    # 2. 다크 모드 — 같은 3열 3px
    # ==================================================================
    page.evaluate("() => window.__app.setMode('dark')")
    page.wait_for_timeout(500)
    page.evaluate("() => window.__app.go('photo')")
    page.wait_for_timeout(800)
    page.evaluate("""() => {
      const cont = document.getElementById('screens');
      const heads = [...document.querySelectorAll('#s-photo .pday-hd')];
      if (heads.length) cont.scrollTop += heads[0].getBoundingClientRect().top - cont.getBoundingClientRect().top - 70;
    }""")
    page.wait_for_timeout(300)
    phd = page.evaluate(GRID_JS)
    check("다크 모드 — 간격 3px 그대로", phd["gap"] == "3px" and phd["gapsX"] == [3, 3],
          (phd["gap"], phd["gapsX"]))
    check("다크 모드 — 칸 폭·정사각·좌우 20px 그대로",
          abs(phd["cellW"] - ph["cellW"]) <= 0.5 and abs(phd["cellW"] - phd["cellH"]) <= 0.5
          and phd["photoL"] == 20 and phd["photoR"] == 20,
          (phd["cellW"], phd["cellH"], phd["photoL"], phd["photoR"]))
    dark_shot = os.path.join(SHOT, "v64-photo-dark.png")
    page.screenshot(path=dark_shot)
    audit(page, "사진첩 · 다크", skip_photo=True)
    clip_audit(page, "사진첩 · 다크")

    # ==================================================================
    # 3. 다른 화면 폭에서도 3열 유지 (좁은 폰 360 · 큰 폰 430)
    # ==================================================================
    for w in (360, 430):
        pg = ctx.new_page()
        pg.set_viewport_size({"width": w, "height": 844})
        pg.route(ESM, lambda route: route.fulfill(status=200, content_type="application/javascript", body=STUB))
        pg.goto(URL + "?demo=1", wait_until="networkidle")
        pg.wait_for_timeout(1000)
        pg.evaluate("() => window.__app.go('photo')")
        pg.wait_for_timeout(700)
        m = pg.evaluate(GRID_JS)
        check("%dpx 화면 — 3열 · 3px · 좌우 20px · 칸 %dpx" % (w, round(m["cellW"])),
              m["cols"] == 3 and m["gap"] == "3px" and m["photoL"] == 20 and m["photoR"] == 20
              and abs(m["cellW"] - m["expectCell"]) <= 0.5, (m["cellW"], m["expectCell"], m["photoL"], m["photoR"]))
        pg.close()

    check("콘솔 오류 없음", not errs, errs[:3])

    browser.close()

print("\n실패:", ", ".join(fails) if fails else "없음")
raise SystemExit(1 if fails else 0)
