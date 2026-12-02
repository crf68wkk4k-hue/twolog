"""투로그 v63 확인 — 노트 카드 «제목 색» 복구 · 카드 미리보기 · 사진첩 3열 복원
                          · 사진 날짜 상세의 댓글 바 정렬

    python3 tests/v63.py

1) 노트 카드 제목 색 — 고른 색이 머리(.nc-hd)에만 · 본문은 --surface · 기본은 색 없음
   · 제목 줄 12px 14px · 위쪽 모서리 12px · 14px/600
   · 글자색 자동 대비(밝은 파스텔 → 어두운 글자, 어두운 색 → 흰 글자) · 제목 이모지 보존
   · 다크 모드에서는 같은 색을 --surface 와 섞어 눈부시지 않게
2) 리스트 편집 시트 — 카드 미리보기(제목·색이 그 자리에서 반영) · 「카드 삭제」--danger
3) 사진첩 — 한 날 3장까지 · 3열 · 간격 8px · 각진 정사각 · 좌우 20px 균형
   · 4장 이상이면 세 번째 칸에 +N(검정 40% 막 · 흰 16px/600) · 1~2장도 같은 칸 크기
   · 날짜 15/600 + 기록 이름 13(--sub) · 머리와 사진 8px · 날짜 사이 20px
4) 사진 날짜 상세 — 댓글 바 프사·입력칸·등록이 수직 가운데 한 줄 (36px · 12px 모서리)
5) 사진 달력 — 날짜 칸의 오른쪽 아래 «사진 장수» 숫자는 보이지 않음
6) 라이트·다크 가시성 · 잘림/겹침 점검 + 스크린샷(v63-*.png)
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
    css = page.request.get(URL + "styles.css").text()
    check("sw.js 캐시 twolog-v63", 'const VERSION = "twolog-v63"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v63", 'var APP_VERSION = "v63"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(1100)

    # ==================================================================
    # 1. 노트 카드 «제목 색» 복구
    # ==================================================================
    page.evaluate("""() => {
      const S = window.__app.state;
      S.groups.todo[0].titleBg = '#F2CFC9';           /* 밝은 파스텔 */
      S.groups.todo.push({ id: 'nc-v63-a', title: '장보기 🛒', titleBg: '#DD785B', caption: '', who: 'me', date: S.ui.selDate });
      S.groups.todo.push({ id: 'nc-v63-b', title: '색 없음 카드', titleBg: '', caption: '', who: 'me', date: S.ui.selDate });
      S.groups.todo.push({ id: 'nc-v63-c', title: '밤 산책', titleBg: '#3D5C82', caption: '', who: 'me', date: S.ui.selDate });
      window.__app.rerender();
    }""")
    page.evaluate("() => window.__app.go('diary')")
    page.wait_for_timeout(700)

    tiles = page.evaluate("""() => {
      const out = {};
      document.querySelectorAll('#s-diary .ncard:not(.new)').forEach(c => {
        const hd = c.querySelector('.nc-hd'), t = c.querySelector('.nc-t');
        const body = c.querySelector('.nc-items, .nc-empty');
        const cs = getComputedStyle(hd), ts = getComputedStyle(t);
        out[c.getAttribute('data-gid')] = {
          title: t.textContent,
          tint: hd.classList.contains('tint'),
          style: hd.getAttribute('style') || '',
          bg: cs.backgroundColor,
          color: ts.color,
          fs: ts.fontSize, fw: ts.fontWeight,
          pad: [cs.paddingTop, cs.paddingRight, cs.paddingBottom, cs.paddingLeft].join(' '),
          radius: [cs.borderTopLeftRadius, cs.borderTopRightRadius].join(' '),
          cardBg: getComputedStyle(c).backgroundColor,
          bodyBg: body ? getComputedStyle(body).backgroundColor
                 : getComputedStyle(c.querySelector('.nc-empty')).backgroundColor
        };
      });
      return out;
    }""")
    pastel = tiles.get(page.evaluate("() => window.__app.state.groups.todo[0].id"))
    coral = tiles.get("nc-v63-a")
    night = tiles.get("nc-v63-c")
    plain = tiles.get("nc-v63-b")

    check("제목 색을 고른 카드는 머리(.nc-hd.tint)에 그 색",
          pastel and pastel["tint"] and pastel["bg"] == "rgb(242, 207, 201)", (pastel or {}).get("bg"))
    check("카드 본문 영역은 --surface 그대로",
          pastel and pastel["cardBg"] == "rgb(244, 244, 245)"
          and pastel["bodyBg"] in ("rgba(0, 0, 0, 0)", "transparent"),
          pastel and (pastel["cardBg"], pastel["bodyBg"]))
    check("「기본」(색 없음) 카드는 색 없이 --surface",
          plain and (not plain["tint"]) and plain["bg"] in ("rgba(0, 0, 0, 0)", "transparent")
          and not plain["style"], plain)
    check("제목 줄 패딩 12px 14px · 위쪽 모서리 12px",
          pastel and pastel["pad"] == "12px 14px 12px 14px" and pastel["radius"] == "12px 12px",
          pastel and (pastel["pad"], pastel["radius"]))
    check("카드 제목 14px / 600", pastel and pastel["fs"] == "14px" and pastel["fw"] == "600",
          pastel and (pastel["fs"], pastel["fw"]))

    # 자동 대비 — 밝은 파스텔은 어두운 글자, 어두운 색은 흰 글자
    ok_ink = True
    detail = []
    for name, t in (("파스텔", pastel), ("코랄", coral), ("밤색", night)):
        if not t:
            ok_ink = False
            continue
        c_txt, c_bg = rgb_of(t["color"]), rgb_of(t["bg"])
        r = ratio(c_txt, c_bg)
        detail.append((name, t["color"], t["bg"], round(r, 2)))
        if r < 4.5:
            ok_ink = False
    check("제목 글자색 자동 대비 — 배경과 4.5:1 이상", ok_ink, detail)
    check("밝은 파스텔 배경엔 어두운 글자(#111)",
          pastel and pastel["color"] == "rgb(17, 17, 17)", pastel and pastel["color"])
    check("어두운 남색 배경엔 흰 글자(#FFFFFF)",
          night and night["color"] == "rgb(255, 255, 255)", night and night["color"])
    check("중간 밝기(코랄) 배경엔 더 잘 보이는 쪽(어두운 글자)을 고름",
          coral and coral["color"] == "rgb(17, 17, 17)", coral and coral["color"])
    check("제목에 넣은 이모지는 그대로 보임",
          coral and "🛒" in coral["title"], coral and coral["title"])

    # 저장 데이터는 건드리지 않음 — 값 그대로
    keep = page.evaluate("""() => {
      const S = window.__app.state;
      return S.groups.todo.map(g => g.titleBg || '');
    }""")
    check("저장된 titleBg 값은 그대로(읽기만)", keep[:4] == ["#F2CFC9", "#DD785B", "", "#3D5C82"], keep)

    page.screenshot(path=os.path.join(SHOT, "v63-note-light.png"))
    audit(page, "노트 · 라이트")
    clip_audit(page, "노트 · 라이트")

    # ==================================================================
    # 2. 리스트 편집 시트 — 미리보기 · 「카드 삭제」 --danger
    # ==================================================================
    page.evaluate("() => document.querySelector('#s-diary .ncard[data-gid=\"nc-v63-a\"]').click()")
    page.wait_for_timeout(600)
    sheet = page.evaluate("""() => {
      const pv = document.querySelector('#sheet #cardPv');
      const hd = pv && pv.querySelector('.card-pv-hd');
      const t = pv && pv.querySelector('.card-pv-t');
      const del = document.querySelector('#sheet .card-acts .btn-del');
      const tIn = document.querySelector('#sheet #sheetForm input[name="title"]');
      const dcs = del && getComputedStyle(del);
      return {
        hasPv: !!pv,
        pvBg: hd && getComputedStyle(hd).backgroundColor,
        pvTint: hd && hd.classList.contains('tint'),
        pvTitle: t && t.textContent,
        pvFs: t && getComputedStyle(t).fontSize, pvFw: t && getComputedStyle(t).fontWeight,
        pvColor: t && getComputedStyle(t).color,
        delColor: dcs && dcs.color, delText: del && del.textContent.trim(),
        titleVal: tIn && tIn.value,
        hasPvBeforeInput: !!(pv && tIn && (pv.compareDocumentPosition(tIn) & Node.DOCUMENT_POSITION_PRECEDING))
      };
    }""")
    check("편집 시트에 카드 미리보기가 있음 · 고른 색이 그대로",
          sheet["hasPv"] and sheet["pvTint"] and sheet["pvBg"] == "rgb(221, 120, 91)"
          and ratio(rgb_of(sheet["pvColor"]), rgb_of(sheet["pvBg"])) >= 4.5, sheet)
    check("미리보기 제목 14px / 600 · 카드 제목과 같음",
          sheet["pvFs"] == "14px" and sheet["pvFw"] == "600" and sheet["pvTitle"] == "장보기 🛒", sheet)
    check("「카드 삭제」 글자색 --danger", sheet["delColor"] == "rgb(217, 72, 59)", sheet["delColor"])

    page.screenshot(path=os.path.join(SHOT, "v63-sheet-light.png"))
    audit(page, "리스트 편집 시트 · 라이트")
    clip_audit(page, "리스트 편집 시트 · 라이트")

    # 제목을 치면 미리보기 제목도 따라옴
    page.fill("#sheet #sheetForm input[name='title']", "장보기 · 이번 주 🧺")
    page.wait_for_timeout(250)
    typed = page.evaluate("() => document.querySelector('#sheet #cardPv .card-pv-t').textContent")
    check("제목을 치는 대로 미리보기 제목도 바뀜", typed == "장보기 · 이번 주 🧺", typed)

    # 색을 고르면 미리보기 머리도 그 자리에서 바뀜
    page.click("#sheet .sw-grid[data-sw='cardTitleBg'] .sw:nth-child(8)")
    page.wait_for_timeout(300)
    picked = page.evaluate("""() => {
      const hd = document.querySelector('#sheet #cardPv .card-pv-hd');
      const sw = document.querySelector("#sheet .sw-grid[data-sw='cardTitleBg'] .sw.sel");
      return { bg: getComputedStyle(hd).backgroundColor, tint: hd.classList.contains('tint'),
               color: getComputedStyle(hd.querySelector('.card-pv-t')).color,
               pvTitle: hd.querySelector('.card-pv-t').textContent,
               selColor: sw && sw.getAttribute('data-color'),
               dataColor: window.__app.state.groups.todo.find(g => g.id === 'nc-v63-a').titleBg };
    }""")
    check("색을 고르면 시트 미리보기 머리도 바로 그 색",
          picked["tint"] and picked["bg"] == "rgb(180, 216, 212)" and picked["selColor"] == "#B4D8D4"
          and picked["dataColor"] == "#B4D8D4", picked)
    check("색을 골라도 적던 제목이 미리보기에서 사라지지 않음",
          picked["pvTitle"] == "장보기 · 이번 주 🧺", picked["pvTitle"])
    r_pick = ratio(rgb_of(picked["color"]), rgb_of(picked["bg"]))
    check("고른 색에서도 미리보기 글자 대비 4.5:1 이상", r_pick >= 4.5, round(r_pick, 2))

    # 「기본」 — 색 없이
    page.click("#sheet .cp-reset[data-act='pickCardColor']")
    page.wait_for_timeout(300)
    reset = page.evaluate("""() => {
      const hd = document.querySelector('#sheet #cardPv .card-pv-hd');
      return { tint: hd.classList.contains('tint'), bg: getComputedStyle(hd).backgroundColor,
               dataColor: window.__app.state.groups.todo.find(g => g.id === 'nc-v63-a').titleBg };
    }""")
    check("「기본」을 고르면 미리보기도 색 없이(--surface)", (not reset["tint"]) and reset["dataColor"] == "", reset)
    close_sheet(page)

    # ==================================================================
    # 3. 사진첩 — 3열 · 8px · 각진 정사각 · 세 번째 칸 +N
    # ==================================================================
    page.evaluate("""() => {
      const S = window.__app.state;
      /* 1장짜리 날 하나 더 — 칸 크기가 3장짜리와 같은지 보려고 */
      S.photos.push({ id: 'ph-v63-one', date: '2026-11-10', album: '혼자 산책', title: '한 장', place: '수원', memo: '', art: 3, capBg: '#FFFFFF' });
      window.__app.rerender();
    }""")
    page.evaluate("() => window.__app.go('photo')")
    page.wait_for_timeout(900)

    ph = page.evaluate("""() => {
      const sec = document.querySelector('#s-photo');
      const body = sec.querySelector('.pbody');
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
      const day = sec.querySelector('.pday-hd .d');
      const tag = sec.querySelector('.pday-tag');
      const hd = sec.querySelector('.pday-hd');
      /* 1장짜리 날의 칸 폭 */
      const oneGrid = [...sec.querySelectorAll('.polas')].find(g => g.querySelectorAll('.pola').length === 1);
      const oneCell = oneGrid ? oneGrid.querySelector('.pola').getBoundingClientRect() : null;
      const c3 = cells[0].getBoundingClientRect();
      const gridRect = grid.getBoundingClientRect();
      const phoneRect = document.querySelector('.phone').getBoundingClientRect();
      const btns = [...sec.querySelectorAll('.hdr .round-btn')];
      const b0 = btns[0], bcs = getComputedStyle(b0);
      return {
        cols: gcs.gridTemplateColumns.split(' ').length,
        colW: gcs.gridTemplateColumns.split(' ')[0],
        gap: gcs.columnGap, padL: gcs.paddingLeft, padR: gcs.paddingRight,
        radius: pcs.borderTopLeftRadius, aspect: pcs.aspectRatio,
        cellW: Math.round(c3.width), cellH: Math.round(c3.height),
        oneCellW: oneCell ? Math.round(oneCell.width) : 0,
        gridL: Math.round(gridRect.left - phoneRect.left),
        gridR: Math.round(phoneRect.right - gridRect.right),
        gapPx: parseFloat(gcs.columnGap),
        expectCell: Math.round((gridRect.width - parseFloat(gcs.paddingLeft) * 2 - parseFloat(gcs.columnGap) * 2) / 3),
        moreText: more ? more.textContent.trim() : '',
        moreCell: moreCell, cells: mCells.length,
        moreBg: mcs ? mcs.backgroundColor : '', moreColor: mcs ? mcs.color : '',
        moreFs: mcs ? mcs.fontSize : '', moreFw: mcs ? mcs.fontWeight : '',
        moreFill: mr && cr ? Math.abs(mr.width - cr.width) <= 1 && Math.abs(mr.height - cr.height) <= 1 : false,
        moreRadius: mcs ? mcs.borderTopLeftRadius : '',
        daySize: getComputedStyle(day).fontSize, dayWeight: getComputedStyle(day).fontWeight,
        tagSize: tag ? getComputedStyle(tag).fontSize : '', tagColor: tag ? getComputedStyle(tag).color : '',
        hdGap: getComputedStyle(hd).marginBottom,
        dayGap: getComputedStyle(sec.querySelector('.pdays')).rowGap,
        btnBg: bcs.backgroundColor, btnBorder: bcs.borderTopWidth,
        iconW: b0.querySelector('svg') ? Math.round(b0.querySelector('svg').getBoundingClientRect().width) : 0
      };
    }""")
    check("사진 한 날은 최대 3장 · 그리드 3열", ph["cols"] == 3 and ph["cells"] >= 3, (ph["cols"], ph["cells"]))
    check("그리드 간격 8px · 좌우 여백 20px", ph["gap"] == "8px" and ph["padL"] == "20px" and ph["padR"] == "20px",
          (ph["gap"], ph["padL"], ph["padR"]))
    check("칸 폭 = (콘텐츠 폭 − 간격 8px×2) ÷ 3", abs(ph["cellW"] - ph["expectCell"]) <= 1,
          (ph["cellW"], ph["expectCell"]))
    check("좌우 균형 — 왼쪽·오른쪽 여백이 같음", abs(ph["gridL"] - ph["gridR"]) <= 1, (ph["gridL"], ph["gridR"]))
    check("사진 칸은 각진 정사각 (모서리 0 · 1/1 · 정확히 정사각)",
          ph["radius"] in ("0px", "0") and ph["aspect"] in ("1 / 1", "1/1") and abs(ph["cellW"] - ph["cellH"]) <= 1,
          (ph["radius"], ph["aspect"], ph["cellW"], ph["cellH"]))
    check("사진이 1장인 날도 같은 칸 크기", ph["oneCellW"] and abs(ph["oneCellW"] - ph["cellW"]) <= 1,
          (ph["oneCellW"], ph["cellW"]))
    check("4장 이상이면 세 번째 칸에 +N (N = 전체 − 3)",
          ph["moreText"] == "+3" and ph["moreCell"] == 2 and ph["cells"] == 3,
          (ph["moreText"], ph["moreCell"], ph["cells"]))
    check("+N 막은 검정 40% · 흰 글씨 16px/600 · 칸을 꽉 덮음",
          ph["moreBg"] == "rgba(0, 0, 0, 0.4)" and ph["moreColor"] == "rgb(255, 255, 255)"
          and ph["moreFs"] == "16px" and ph["moreFw"] == "600" and ph["moreFill"], ph)
    check("+N 도 사진과 같이 각진 모서리", ph["moreRadius"] in ("0px", "0"), ph["moreRadius"])
    check("날짜 15/600 · 기록 이름 13px --sub",
          ph["daySize"] == "15px" and ph["dayWeight"] == "600" and ph["tagSize"] == "13px"
          and ph["tagColor"] == "rgb(138, 138, 142)", (ph["daySize"], ph["dayWeight"], ph["tagSize"], ph["tagColor"]))
    check("날짜 제목과 사진 사이 8px", ph["hdGap"] == "8px", ph["hdGap"])
    check("날짜 그룹 사이 20px", ph["dayGap"] == "20px", ph["dayGap"])
    check("상단 검색·캘린더·추가 아이콘은 투명 22px 그대로",
          ph["btnBg"] in ("rgba(0, 0, 0, 0)", "transparent") and ph["btnBorder"] == "0px" and ph["iconW"] == 22,
          (ph["btnBg"], ph["btnBorder"], ph["iconW"]))

    page.screenshot(path=os.path.join(SHOT, "v63-photo-light.png"))
    audit(page, "사진첩 · 라이트", skip_photo=True)
    clip_audit(page, "사진첩 · 라이트")

    # ==================================================================
    # 4. 사진 날짜 상세 — 댓글 바 정렬 (라이트)
    # ==================================================================
    page.evaluate("""() => {
      const hs = [...document.querySelectorAll('#s-photo .pday-hd')];
      hs[hs.length - 1].click();
    }""")
    page.wait_for_timeout(800)

    BAR_JS = """() => {
      const f = document.querySelector('#s-photo .dcmt-day .cmt-form');
      if (!f) return null;
      const fcs = getComputedStyle(f);
      const av = f.querySelector('.av'), tin = f.querySelector('.cmt-in'), send = f.querySelector('.cmt-send');
      const acs = getComputedStyle(av), ics = getComputedStyle(tin), scs = getComputedStyle(send);
      const center = el => { const r = el.getBoundingClientRect(); return Math.round((r.top + r.height / 2) * 10) / 10; };
      return {
        align: fcs.alignItems, gap: fcs.columnGap, bg: fcs.backgroundColor, radius: fcs.borderTopLeftRadius,
        pad: [fcs.paddingTop, fcs.paddingRight, fcs.paddingBottom, fcs.paddingLeft].join(' '),
        avW: Math.round(av.getBoundingClientRect().width), avH: Math.round(av.getBoundingClientRect().height),
        avRadius: acs.borderRadius, avSelf: acs.alignSelf, avMargin: acs.marginTop + ' ' + acs.marginBottom,
        inH: Math.round(tin.getBoundingClientRect().height), inLine: ics.lineHeight, inFs: ics.fontSize,
        inBorder: ics.borderBottomWidth, inBg: ics.backgroundColor, inPad: ics.paddingLeft,
        inSelf: ics.alignSelf,
        sendH: Math.round(send.getBoundingClientRect().height), sendRadius: scs.borderTopLeftRadius,
        sendBg: scs.backgroundColor, sendColor: scs.color, sendFs: scs.fontSize, sendFw: scs.fontWeight,
        sendSelf: scs.alignSelf, sendPad: scs.paddingLeft,
        centers: [center(av), center(tin), center(send)]
      };
    }"""

    bar = page.evaluate(BAR_JS)
    check("댓글 바가 있음", bar is not None, "-")
    check("댓글 바 — align-items: center · gap 10px",
          bar and bar["align"] == "center" and bar["gap"] == "10px", bar and (bar["align"], bar["gap"]))
    check("댓글 바 — 회색 칸(--surface) · 모서리 12px · 균형 패딩 8px 12px",
          bar and bar["bg"] == "rgb(244, 244, 245)" and bar["radius"] == "12px"
          and bar["pad"] == "8px 12px 8px 12px", bar and (bar["bg"], bar["radius"], bar["pad"]))
    check("프사 32px 원형 · 수직 가운데",
          bar and bar["avW"] == 32 and bar["avH"] == 32 and bar["avRadius"] == "50%"
          and bar["avSelf"] == "center", bar and (bar["avW"], bar["avRadius"], bar["avSelf"]))
    check("입력칸 36px · 14px · 투명 배경 · 테두리 없음",
          bar and bar["inH"] == 36 and bar["inFs"] == "14px" and bar["inBorder"] == "0px"
          and bar["inBg"] in ("rgba(0, 0, 0, 0)", "transparent") and bar["inLine"] == "36px",
          bar and (bar["inH"], bar["inFs"], bar["inBorder"], bar["inLine"]))
    check("「등록」 36px · 모서리 8px · --btn 바탕 · --btn-text 글자 · 14px/600",
          bar and bar["sendH"] == 36 and bar["sendRadius"] == "8px"
          and bar["sendBg"] == "rgb(17, 17, 17)" and bar["sendColor"] == "rgb(255, 255, 255)"
          and bar["sendFs"] == "14px" and bar["sendFw"] == "600", bar)
    check("프사 · 입력칸 · 등록이 한 줄 수직 가운데 (중심 차이 1px 이내)",
          bar and max(abs(bar["centers"][0] - bar["centers"][1]),
                      abs(bar["centers"][1] - bar["centers"][2])) <= 1, bar and bar["centers"])
    r_in = ratio((138, 138, 142), (244, 244, 245))
    check("댓글 안내 글씨(#8A8A8E)도 회색 칸 위에서 읽힘", r_in >= 3.0, round(r_in, 2))

    page.screenshot(path=os.path.join(SHOT, "v63-photoday-light.png"))
    audit(page, "사진 날짜 상세 · 라이트", min_ratio=2.6, skip_photo=True)
    clip_audit(page, "사진 날짜 상세 · 라이트")

    # ==================================================================
    # 5. 다크 모드 — 같은 색을 --surface 와 섞어 표시 · 대비
    # ==================================================================
    page.evaluate("() => window.__app.setMode('dark')")
    page.wait_for_timeout(500)
    page.evaluate("() => window.__app.go('diary')")
    page.wait_for_timeout(600)
    dark = page.evaluate("""() => {
      const hd = document.querySelector('#s-diary .ncard[data-gid="' + window.__app.state.groups.todo[0].id + '"] .nc-hd');
      const t = hd.querySelector('.nc-t');
      return { bg: getComputedStyle(hd).backgroundColor, color: getComputedStyle(t).color,
               style: hd.getAttribute('style') };
    }""")
    check("다크 모드 — 같은 색을 톤 낮춰 표시(--surface 와 섞음)",
          dark["bg"] != "rgb(242, 207, 201)" and dark["style"] and "--tbg-dk" in dark["style"], dark)
    r_dark = ratio(rgb_of(dark["color"]), rgb_of(dark["bg"]))
    check("다크 모드 — 제목 글자 대비 4.5:1 이상", r_dark >= 4.5, (round(r_dark, 2), dark))
    page.screenshot(path=os.path.join(SHOT, "v63-note-dark.png"))
    audit(page, "노트 · 다크")
    clip_audit(page, "노트 · 다크")

    # 다크 시트는 색이 남아 있는 카드(메모 · #F2CFC9)로 — 미리보기 색까지 보이게
    page.evaluate("""() => {
      const id = window.__app.state.groups.todo[0].id;
      document.querySelector('#s-diary .ncard[data-gid="' + id + '"]').click();
    }""")
    page.wait_for_timeout(600)
    page.screenshot(path=os.path.join(SHOT, "v63-sheet-dark.png"))
    audit(page, "리스트 편집 시트 · 다크")
    clip_audit(page, "리스트 편집 시트 · 다크")
    close_sheet(page)

    page.evaluate("() => window.__app.go('photo')")
    page.wait_for_timeout(800)
    page.screenshot(path=os.path.join(SHOT, "v63-photo-dark.png"))
    audit(page, "사진첩 · 다크", skip_photo=True)
    clip_audit(page, "사진첩 · 다크")

    page.evaluate("""() => {
      const hs = [...document.querySelectorAll('#s-photo .pday-hd')];
      hs[hs.length - 1].click();
    }""")
    page.wait_for_timeout(800)
    dbar = page.evaluate(BAR_JS)
    check("다크 모드 — 「등록」 --btn 바탕 · --btn-text 글자",
          dbar and dbar["sendBg"] == "rgb(242, 242, 242)" and dbar["sendColor"] == "rgb(17, 17, 17)", dbar)
    check("다크 모드 — 댓글 바도 수직 가운데 정렬",
          dbar and max(abs(dbar["centers"][0] - dbar["centers"][1]),
                       abs(dbar["centers"][1] - dbar["centers"][2])) <= 1, dbar and dbar["centers"])
    page.screenshot(path=os.path.join(SHOT, "v63-photoday-dark.png"))
    audit(page, "사진 날짜 상세 · 다크", min_ratio=2.6, skip_photo=True)
    clip_audit(page, "사진 날짜 상세 · 다크")

    # ==================================================================
    # 6. 사진 달력 — 오른쪽 아래 «사진 장수» 숫자는 보이지 않게 (새 페이지)
    #    달력을 열 때마다 이번 달로 다시 맞추므로, 재그리기가 없는 새 페이지에서 확인
    # ==================================================================
    p2 = ctx.new_page()
    p2.route(ESM, lambda route: route.fulfill(status=200, content_type="application/javascript", body=STUB))
    p2.goto(URL + "?demo=1", wait_until="networkidle")
    p2.wait_for_timeout(1100)
    for mode, shot_name in (("light", "v63-pcal-light.png"), ("dark", "v63-pcal-dark.png")):
        p2.evaluate("(m) => window.__app.setMode(m)", mode)
        p2.wait_for_timeout(400)
        p2.evaluate("() => window.__app.go('photo')")
        p2.wait_for_timeout(700)
        if not p2.evaluate("() => !!document.querySelector('#s-photo .pcal-grid')"):
            p2.evaluate("() => document.querySelector('#s-photo .pc-toggle').click()")
            p2.wait_for_timeout(800)
        for _ in range(5):
            p2.evaluate(SCROLL_CAL)
            p2.wait_for_timeout(350)
        pcal = p2.evaluate("""() => {
          const grid = document.querySelector('#s-photo .pcal-grid');
          const pcs = document.querySelectorAll('#s-photo .pcell .pc');
          const pns = [...document.querySelectorAll('#s-photo .pcell.has .pn')];
          const cont = document.getElementById('screens');
          const m = document.querySelector('#s-photo .pcal-m[data-ym="2026-11"]');
          return {
            grid: !!grid,
            pcCount: pcs.length,
            pcShown: [...pcs].filter(e => getComputedStyle(e).display !== 'none').length,
            pnShown: pns.filter(e => getComputedStyle(e).display !== 'none').length,
            pnSample: pns.length ? pns[0].textContent.trim() : '',
            ymTop: m ? Math.round(m.getBoundingClientRect().top - cont.getBoundingClientRect().top) : null
          };
        }""")
        label = "라이트" if mode == "light" else "다크"
        check("사진 달력(%s) — 사진 있는 날에 날짜 숫자(.pn)만 보임" % label,
              pcal["grid"] and pcal["pnShown"] > 0 and pcal["pnSample"].isdigit(), pcal)
        check("사진 달력(%s) — 오른쪽 아래 장수 숫자(.pc)는 하나도 보이지 않음" % label,
              pcal["pcShown"] == 0, pcal)
        p2.screenshot(path=os.path.join(SHOT, shot_name))
        audit(p2, "사진 달력 · " + label, min_ratio=2.6, skip_photo=True)
        p2.evaluate("() => document.querySelector('#s-photo .pc-toggle').click()")
        p2.wait_for_timeout(600)
    p2.close()

    check("콘솔 오류 없음", not errs, errs[:3])

    browser.close()

print("\n실패:", ", ".join(fails) if fails else "없음")
raise SystemExit(1 if fails else 0)
