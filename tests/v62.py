"""투로그 v62 확인 — UI 크기·굵기 축소 · 하단 탭 · 칩 · 노트 카드 · 사진첩 4열
                          · 캘린더 글자/오늘·고른 날 표시 · 「카테고리 관리」 시트

    python3 tests/v62.py

1) 글자 스케일 — 20(페이지 제목) / 15(섹션 제목) / 14(본문) / 12~13(보조) / 11(탭 라벨)
   · CSS 에 굵기 700 이상 없음(폰트 등록 @font-face 제외)
2) 하단 탭 — 높이 56px + safe-area · 아이콘 22px · 라벨 11px/500
   · 활성 --accent(흰 바탕 대비 4.5:1 이상) · 비활성 --sub
3) 칩(카테고리 선택자) — 32px · 좌우 14px · 13px · 이모지 없음 · 활성 --btn/--btn-text
4) 노트 카드 — 머리 파스텔 띠 없음 · 제목 13/600 + 0.5px 구분선 · 본문 14px · 항목 간격 8px
5) 사진첩 — 머리 아이콘 투명 22px · 4열(간격 2px · 모서리 4px · 정사각) · 마지막 칸 +N
   · 날짜 15/600 + 기록 이름 13(--sub) · 날짜 사이 20px
6) 캘린더 — 달 20/600 · 요일 12/500 · 날짜 14/500 · 공휴일 10 · 고른 날 제목 15/600
   · 일정 칩 11/500 · 16px · 좌우 4px · 4~5글자 온전히
   · 오늘 28px 원(--btn) · 고른 날 1.5px --accent 원
   · 달을 넘기면 «아래 고른 날 머리» 가 그 달로 함께 움직임 (옛 날짜가 남지 않음)
   · 「일정 추가」 44px · 모서리 12px · 14/500 · 아이콘 18px · 0.5px 테두리
7) 「카테고리 관리」 시트 — 제목 고정 · 목록만 스크롤 · 스크롤 시 0.5px 구분선
   · 입력칸 44/12 · 「추가」 글자 버튼(--accent 14/600) · 안내 한 줄
   · 줄 48/12/테두리 없음/이모지 없음/15/500 · 속지 카드 2열 12px/accent 1.5px + 체크
   · 삭제는 글자만(--danger) · 기본 카테고리는 숨김
8) 라이트·다크 가시성 · 잘림/겹침 점검 + 대표 화면 스크린샷(v62-*.png)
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
# 글자 색/바탕색 명도 대비 — «안 보이는 글자» 찾기
AUDIT_JS = r"""
() => {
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
      if (own) {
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

# 잘림·겹침 점검 — ① 줄 높이가 글자보다 작아 겹치는 곳 ② 말줄임 없이 잘린 글자
#                    ③ 화면(폰) 밖으로 넘친 글자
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


def audit(page, label, min_ratio=2.9):
    rows = page.evaluate(AUDIT_JS)
    bad = [r for r in rows if r["ratio"] < min_ratio]
    check("가시성 · %s — 글자 %d개 모두 읽힘" % (label, len(rows)), not bad,
          [(r["t"], r["ratio"], r["color"], r["bg"]) for r in bad[:5]])
    return bad


def clip_audit(page, label):
    bad = page.evaluate(CLIP_JS)
    # 연속 달력·가로 스크롤 칩 줄은 «일부러 넘기는» 영역이라 제외
    bad = [b for b in bad if b["k"] not in ("outside",)
           or not (b["t"].startswith("여행") or b["t"].startswith("주"))]
    check("잘림·겹침 없음 · %s" % label, not bad, bad[:6])
    return bad


def close_sheet(page):
    if page.locator("#sheetWrap.open").count():
        page.keyboard.press("Escape")
        page.wait_for_timeout(350)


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
    # 0. 버전 · 스케일
    # ==================================================================
    sw = page.request.get(URL + "sw.js").text()
    app_js = page.request.get(URL + "app.js").text()
    css = page.request.get(URL + "styles.css").text()
    check("sw.js 캐시 twolog-v62", 'const VERSION = "twolog-v62"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v62", 'var APP_VERSION = "v62"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))

    sizes = sorted(set(re.findall(r"font-size:\s*([0-9.]+px)", css.replace("html{font-size:16px}", ""))),
                   key=lambda s: float(s[:-2]))
    check("CSS 글자 크기는 본문 스케일(10 · 11 · 12 · 13 · 14 · 15 · 20px) + 화살표 16 · 이니셜 32 뿐",
          sizes == ["10px", "11px", "12px", "13px", "14px", "15px", "16px", "20px", "32px"], sizes)
    check("루트 글자 크기 16px 고정 · rem 배율 없음",
          re.search(r"html\{font-size:16px\}", css) is not None and "rem" not in css, "-")

    weights = set()
    for line in css.splitlines():
        if line.lstrip().startswith("@font-face"):
            continue
        for m in re.finditer(r"font-weight:\s*([0-9]+)", line):
            weights.add(int(m.group(1)))
    check("CSS 굵기는 700 이상 없음 (600 이하만)", all(w <= 600 for w in weights), sorted(weights))
    check("app.js 인라인 굵기도 700 이상 없음", "font-weight:700" not in app_js and "font-weight: 700" not in app_js)

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(1100)

    # ==================================================================
    # 1. 하단 탭 — 56px + safe-area · 아이콘 22 · 라벨 11/500
    # ==================================================================
    tab = page.evaluate("""() => {
      const bar = document.getElementById('tabbar');
      const cs = getComputedStyle(bar);
      const tabs = [...bar.querySelectorAll('.tab')];
      const act = tabs.find(t => t.classList.contains('active'));
      const off = tabs.find(t => !t.classList.contains('active'));
      const lb = act.querySelector('.lb');
      const ic = act.querySelector('.ic svg');
      return {
        h: Math.round(bar.getBoundingClientRect().height),
        padBottom: cs.paddingBottom,
        labels: tabs.map(t => t.querySelector('.lb').textContent.trim()),
        lbSize: getComputedStyle(lb).fontSize, lbWeight: getComputedStyle(lb).fontWeight,
        icW: ic ? Math.round(ic.getBoundingClientRect().width) : 0,
        actColor: getComputedStyle(act).color, offColor: getComputedStyle(off).color
      };
    }""")
    check("하단 탭 높이 56px (+safe-area)", tab["h"] == 56, tab["h"])
    check("탭 라벨 11px / 500 · 아이콘 22px",
          tab["lbSize"] == "11px" and tab["lbWeight"] == "500" and tab["icW"] == 22, tab)
    check("탭 네 개 — 오늘 · 캘린더 · 노트 · 사진첩", tab["labels"] == ["오늘", "캘린더", "노트", "사진첩"], tab["labels"])
    check("활성 탭 --accent · 비활성 --sub",
          tab["actColor"] == "rgb(17, 17, 17)" and tab["offColor"] == "rgb(138, 138, 142)", tab)

    # 활성 탭 대비 4.5:1 이상 (흰 바탕)
    def ratio(rgb, bg=(255, 255, 255)):
        def lum(c):
            def f(v):
                v /= 255
                return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
            return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])
        a, b = lum(rgb), lum(bg)
        return (max(a, b) + 0.05) / (min(a, b) + 0.05)

    check("활성 탭 기본 색 대비 4.5:1 이상", ratio((17, 17, 17)) >= 4.5, round(ratio((17, 17, 17)), 2))

    # 연보라(#B8A9C9) 테마 → 라이트 --accent 를 4.5:1 로 보정
    page.evaluate("() => { window.__app.state.theme.homeTitleBg = '#B8A9C9'; window.__app.rerender(); }")
    page.wait_for_timeout(350)
    acc = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()")
    acc_rgb = tuple(int(acc.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    check("연보라(#B8A9C9) 테마도 라이트 활성 탭 대비 4.5:1 이상",
          ratio(acc_rgb) >= 4.5, (acc, round(ratio(acc_rgb), 2)))
    page.evaluate("() => { window.__app.state.theme.homeTitleBg = ''; window.__app.rerender(); }")
    page.wait_for_timeout(300)

    # ==================================================================
    # 2. 칩 — 노트 카테고리 탭
    # ==================================================================
    page.evaluate("() => window.__app.go('diary')")
    page.wait_for_timeout(500)
    chip = page.evaluate("""() => {
      const chips = [...document.querySelectorAll('#s-diary .segs .seg-btn, #s-diary .segs .lchip')];
      const act = chips.find(c => c.classList.contains('active'));
      const cs = act ? getComputedStyle(act) : null;
      return {
        n: chips.length,
        h: act ? Math.round(act.getBoundingClientRect().height) : 0,
        pl: cs ? cs.paddingLeft : '', pr: cs ? cs.paddingRight : '',
        fs: cs ? cs.fontSize : '', fw: cs ? cs.fontWeight : '',
        bg: cs ? cs.backgroundColor : '', fg: cs ? cs.color : '',
        emoji: chips.filter(c => /[\\u{1F300}-\\u{1FAFF}\\u{2600}-\\u{27BF}]/u.test(c.textContent)).length,
        texts: chips.map(c => c.textContent.trim())
      };
    }""")
    check("칩 높이 32px · 좌우 14px · 13px",
          chip["h"] == 32 and chip["pl"] == "14px" and chip["pr"] == "14px" and chip["fs"] == "13px", chip)
    check("활성 칩 --btn 바탕 · --btn-text 글자",
          chip["bg"] == "rgb(17, 17, 17)" and chip["fg"] == "rgb(255, 255, 255)", (chip["bg"], chip["fg"]))
    check("칩에 이모지 없음 (이름만)", chip["emoji"] == 0, chip["texts"])

    # ==================================================================
    # 3. 노트 카드
    # ==================================================================
    card = page.evaluate("""() => {
      const c = document.querySelector('#s-diary .ncard:not(.new)');
      const hd = c.querySelector('.nc-hd'), t = c.querySelector('.nc-t');
      const items = c.querySelector('.nc-items'), cx = c.querySelector('.cti .cx');
      const hcs = getComputedStyle(hd), tcs = getComputedStyle(t);
      return {
        headBg: hcs.backgroundColor, headBorder: hcs.borderBottomWidth + ' ' + hcs.borderBottomStyle + ' ' + hcs.borderBottomColor,
        tSize: tcs.fontSize, tWeight: tcs.fontWeight,
        gap: items ? getComputedStyle(items).rowGap : '',
        cxSize: cx ? getComputedStyle(cx).fontSize : '', cxWeight: cx ? getComputedStyle(cx).fontWeight : '',
        headInlineBg: hd.getAttribute('style')
      };
    }""")
    check("노트 카드 머리 — 파스텔 배경 없음(투명)",
          card["headBg"] in ("rgba(0, 0, 0, 0)", "transparent") and not card["headInlineBg"], (card["headBg"], card["headInlineBg"]))
    check("노트 카드 머리 아래 0.5px solid var(--line) 구분선",
          re.search(r"\.nc-hd\{[^}]*border-bottom:0\.5px solid var\(--line\)", css, re.S) is not None
          and card["headBorder"].startswith(("0.5px", "1px"))
          and card["headBorder"].endswith("rgb(238, 238, 239)"), card["headBorder"])
    check("카드 제목 13px / 600", card["tSize"] == "13px" and card["tWeight"] == "600", (card["tSize"], card["tWeight"]))
    check("카드 목록 본문 14px · 항목 사이 8px",
          card["cxSize"] == "14px" and card["gap"] == "8px", (card["cxSize"], card["gap"]))

    # ==================================================================
    # 4. 사진첩 — 아이콘 · 4열 · +N · 날짜 머리 · 간격
    # ==================================================================
    page.evaluate("() => window.__app.go('photo')")
    page.wait_for_timeout(700)
    ph = page.evaluate("""() => {
      const btns = [...document.querySelectorAll('#s-photo .hdr .round-btn')];
      const b0 = btns[0], bcs = getComputedStyle(b0);
      const svg = b0.querySelector('svg');
      const allPolas = [...document.querySelectorAll('#s-photo .polas')];
      const polas = allPolas.find(b => b.querySelector('.pola-more')) || allPolas[0];
      const pcs = getComputedStyle(polas);
      const pic = polas.querySelector('.pola-pic');
      const day = document.querySelector('#s-photo .pday-hd .d');
      const tag = document.querySelector('#s-photo .pday-tag');
      const more = polas.querySelector('.pola-more');
      const cells = [...polas.querySelectorAll('.pola')];
      const moreCell = more ? cells.findIndex(c => c.querySelector('.pola-more')) : -1;
      const r = more ? more.getBoundingClientRect() : null, cr = moreCell >= 0 ? cells[moreCell].getBoundingClientRect() : null;
      return {
        btnBg: bcs.backgroundColor, btnBorder: bcs.borderTopWidth, svg: svg ? Math.round(svg.getBoundingClientRect().width) : 0,
        cols: pcs.gridTemplateColumns.split(' ').length, gap: pcs.columnGap,
        radius: getComputedStyle(pic).borderTopLeftRadius,
        aspect: getComputedStyle(pic).aspectRatio,
        daySize: getComputedStyle(day).fontSize, dayWeight: getComputedStyle(day).fontWeight,
        tagSize: tag ? getComputedStyle(tag).fontSize : '', tagColor: tag ? getComputedStyle(tag).color : '',
        moreText: more ? more.textContent.trim() : '', moreCell: moreCell, cells: cells.length,
        moreFill: r && cr ? Math.round(r.width) + 'x' + Math.round(r.height) + '/' + Math.round(cr.width) + 'x' + Math.round(cr.height) : '',
        dayGap: getComputedStyle(document.querySelector('#s-photo .pdays')).rowGap
      };
    }""")
    check("사진첩 머리 아이콘 — 배경·테두리 없이 22px",
          ph["btnBg"] in ("rgba(0, 0, 0, 0)", "transparent") and ph["btnBorder"] == "0px" and ph["svg"] == 22, ph)
    check("사진 그리드 4열 · 간격 2px", ph["cols"] == 4 and ph["gap"] == "2px", (ph["cols"], ph["gap"]))
    check("사진 칸 모서리 4px · 정사각형(1/1)",
          ph["radius"] == "4px" and ph["aspect"] in ("1 / 1", "1/1"), (ph["radius"], ph["aspect"]))
    check("날짜 15/600 · 기록 이름 13(--sub)",
          ph["daySize"] == "15px" and ph["dayWeight"] == "600" and ph["tagSize"] == "13px"
          and ph["tagColor"] == "rgb(138, 138, 142)", (ph["daySize"], ph["dayWeight"], ph["tagSize"], ph["tagColor"]))
    check("넘치는 사진은 마지막(4번째) 칸에 +N 오버레이",
          ph["moreText"].startswith("+") and ph["moreCell"] == 3 and ph["cells"] == 4,
          (ph["moreText"], ph["moreCell"], ph["cells"]))
    check("+N 은 칸을 가득 덮는 오버레이", ph["moreFill"].split("/")[0] == ph["moreFill"].split("/")[1], ph["moreFill"])
    check("날짜 섹션 사이 간격 20px", ph["dayGap"] == "20px", ph["dayGap"])

    # ==================================================================
    # 5. 캘린더 — 글자 · 오늘/고른 날 · 칩
    # ==================================================================
    page.evaluate("() => window.__app.go('cal')")
    page.wait_for_timeout(700)
    cal = page.evaluate("""() => {
      const month = document.querySelector('#s-cal .cal-month');
      const wk = [...document.querySelectorAll('#s-cal .cal-week span')];
      const dnum = document.querySelector('#s-cal .day:not(.today) .dnum');
      const todayD = document.querySelector('#s-cal .day.today .dnum');
      const tcs = todayD ? getComputedStyle(todayD) : null;
      const bar = document.querySelector('#s-cal .ebar');
      const bcs = bar ? getComputedStyle(bar) : null;
      const add = document.querySelector('#s-cal .ghost.add-big');
      const acs = getComputedStyle(add);
      const asvg = add.querySelector('svg');
      const panel = document.querySelector('#s-cal .daypanel-hd .d');
      return {
        monthSize: getComputedStyle(month).fontSize, monthWeight: getComputedStyle(month).fontWeight,
        wkSize: getComputedStyle(wk[1]).fontSize, wkWeight: getComputedStyle(wk[1]).fontWeight,
        wkSun: getComputedStyle(wk[0]).color, wkSub: getComputedStyle(wk[1]).color,
        dnumSize: getComputedStyle(dnum).fontSize, dnumWeight: getComputedStyle(dnum).fontWeight,
        todayW: Math.round(todayD.getBoundingClientRect().width), todayH: Math.round(todayD.getBoundingClientRect().height),
        todayBg: tcs.backgroundColor, todayFg: tcs.color, todayRadius: tcs.borderRadius,
        barSize: bcs ? bcs.fontSize : '', barWeight: bcs ? bcs.fontWeight : '',
        barH: bar ? Math.round(bar.getBoundingClientRect().height) : 0,
        barPl: bcs ? bcs.paddingLeft : '', barPr: bcs ? bcs.paddingRight : '',
        addH: Math.round(add.getBoundingClientRect().height), addRadius: acs.borderTopLeftRadius,
        addSize: acs.fontSize, addWeight: acs.fontWeight, addBorder: acs.borderTopWidth + ' ' + acs.borderTopStyle,
        addIcon: asvg ? Math.round(asvg.getBoundingClientRect().width) : 0,
        panelSize: panel ? getComputedStyle(panel).fontSize : '', panelWeight: panel ? getComputedStyle(panel).fontWeight : ''
      };
    }""")
    check("달 제목 20px / 600", cal["monthSize"] == "20px" and cal["monthWeight"] == "600", (cal["monthSize"], cal["monthWeight"]))
    check("요일 12px / 500 (일요일 --danger, 나머지 --sub)",
          cal["wkSize"] == "12px" and cal["wkWeight"] == "500"
          and cal["wkSun"] == "rgb(217, 72, 59)" and cal["wkSub"] == "rgb(138, 138, 142)", cal)
    check("날짜 숫자 14px / 500", cal["dnumSize"] == "14px" and cal["dnumWeight"] == "500", (cal["dnumSize"], cal["dnumWeight"]))
    check("오늘 — 28px 원 · --btn 바탕 · --btn-text 글자",
          cal["todayW"] == 28 and cal["todayH"] == 28 and cal["todayBg"] == "rgb(17, 17, 17)"
          and cal["todayFg"] == "rgb(255, 255, 255)", (cal["todayW"], cal["todayH"], cal["todayBg"]))
    check("일정 칩 11px / 500 · 높이 16px · 좌우 4px",
          cal["barSize"] == "11px" and cal["barWeight"] == "500" and cal["barH"] == 16
          and cal["barPl"] == "4px" and cal["barPr"] == "4px", cal)
    check("아래 고른 날 제목 15px / 600", cal["panelSize"] == "15px" and cal["panelWeight"] == "600",
          (cal["panelSize"], cal["panelWeight"]))
    check("「일정 추가」 44px · 모서리 12px · 14/500 · 아이콘 18px · 0.5px 테두리",
          cal["addH"] == 44 and cal["addRadius"] == "12px" and cal["addSize"] == "14px"
          and cal["addWeight"] == "500" and cal["addIcon"] == 18
          and cal["addBorder"] in ("0.5px solid", "1px solid")
          and re.search(r"\.ghost\.add-big\{[^}]*border:0\.5px solid var\(--line\)", css, re.S) is not None, cal)

    # 공휴일 이름 10px --danger (12월 25일 성탄절)
    hol = page.evaluate("""() => {
      const h = document.querySelector('#s-cal .day .dhol');
      if (!h) return null;
      const cs = getComputedStyle(h);
      return { t: h.textContent, size: cs.fontSize, color: cs.color };
    }""")
    check("공휴일 이름 10px · --danger", hol and hol["size"] == "10px" and hol["color"] == "rgb(217, 72, 59)", hol)

    # 4~5글자 일정이 잘리지 않는지 — 막대 안 글자가 막대 폭 안에 다 들어오는지
    fit = page.evaluate("""() => {
      const out = [];
      document.querySelectorAll('#s-cal .ebar').forEach(b => {
        const it = b.querySelector('i');
        if (!it) return;
        const br = b.getBoundingClientRect(), ir = it.getBoundingClientRect();
        out.push({ t: it.textContent, fits: ir.right <= br.right - 1.5, w: Math.round(br.width), tw: Math.round(ir.width) });
      });
      return out;
    }""")
    short_fail = [x for x in fit if len(x["t"]) <= 5 and not x["fits"]]
    check("일정 칩 — 4~5글자 제목은 잘리지 않고 온전히 보임", not short_fail, short_fail[:4])

    # 칩 글자색은 배경 명도에 맞춰 (어두운 배경 → 흰 글자)
    chip_col = page.evaluate("""() => {
      const b = document.querySelector('#s-cal .ebar');
      const cs = getComputedStyle(b);
      return { bg: cs.backgroundColor, fg: cs.color };
    }""")
    check("일정 칩 글자색 — 배경에 맞춘 대비 (어두운 배경이면 흰 글자)",
          chip_col["bg"] == "rgb(98, 90, 127)" and chip_col["fg"] == "rgb(255, 255, 255)", chip_col)

    # ==================================================================
    # 6. 선택한 날짜 표시 — «아래 머리 = 지금 고른 날» · 달을 넘기면 함께 이동
    # ==================================================================
    def head():
        return page.evaluate("""() => ({
          month: document.querySelector('#s-cal .cal-month').textContent.trim(),
          panel: (document.querySelector('#s-cal .daypanel-hd .d') || {}).textContent,
          sel: window.__app.state.ui.selDate,
          selDay: [...document.querySelectorAll('#s-cal .day.sel')].map(d => d.getAttribute('data-date'))
        })""")

    # 일부러 «12월 화면 + 9월 24일» 이라는 옛 상태를 만들고 다시 그림
    page.evaluate("""() => {
      const s = window.__app.state; s.ui.calMonth = '2026-12'; s.ui.selDate = '2026-09-24';
      window.__app.go('cal');
    }""")
    page.wait_for_timeout(500)
    h0 = head()
    check("옛 날짜가 남아 있어도 「아래 고른 날」이 보고 있는 달(12월)로 맞춰짐",
          h0["month"] == "12월" and h0["panel"].startswith("2026년 12월") and h0["sel"].startswith("2026-12"), h0)
    check("처음 열면 오늘이 골라져 있음", h0["sel"] == "2026-12-02" and h0["selDay"] == ["2026-12-02"], h0)

    page.click('#s-cal .day[data-date="2026-12-15"]')
    page.wait_for_timeout(400)
    h1 = head()
    check("날짜를 누르면 아래 머리도 그 날짜",
          h1["panel"] == "2026년 12월 15일" and h1["selDay"] == ["2026-12-15"], h1)
    sel_circle = page.evaluate("""() => {
      const d = document.querySelector('#s-cal .day.sel:not(.today) .dnum');
      const cs = getComputedStyle(d);
      return { w: Math.round(d.getBoundingClientRect().width), border: cs.borderTopWidth + ' ' + cs.borderColor,
               radius: cs.borderRadius };
    }""")
    check("고른 날은 1.5px --accent 원",
          sel_circle["w"] == 28 and sel_circle["border"] in ("1px rgb(17, 17, 17)", "1.5px rgb(17, 17, 17)")
          and sel_circle["radius"] == "50%"
          and re.search(r"\.day\.sel:not\(\.today\) \.dnum\{[^}]*border:1\.5px solid var\(--accent\)", css, re.S) is not None,
          sel_circle)

    page.click('#s-cal [data-act="calNext"]')
    page.wait_for_timeout(450)
    h2 = head()
    check("다음 달로 넘기면 고른 날도 그 달 1일로 함께 이동",
          h2["month"] == "1월" and h2["panel"] == "2027년 1월 1일" and h2["sel"] == "2027-01-01", h2)
    page.click('#s-cal [data-act="calPrev"]')
    page.wait_for_timeout(450)
    h3 = head()
    check("이번 달로 돌아오면 오늘로 — 머리와 달력이 같은 날",
          h3["month"] == "12월" and h3["panel"] == "2026년 12월 2일" and h3["selDay"] == ["2026-12-02"], h3)
    page.click('#s-cal [data-act="calPrev"]')
    page.wait_for_timeout(450)
    h4 = head()
    check("지난 달로 넘기면 그 달 1일", h4["month"] == "11월" and h4["panel"] == "2026년 11월 1일", h4)

    empty = page.evaluate("""() => {
      const e = document.querySelector('#s-cal .daylist .empty');
      if (!e) return null;
      const cs = getComputedStyle(e);
      return { t: e.textContent.trim(), size: cs.fontSize, color: cs.color };
    }""")
    if empty:
        check("빈 일정 안내 13px · --sub",
              empty["size"] == "13px" and empty["color"] == "rgb(138, 138, 142)", empty)

    page.evaluate("() => window.__app.go('cal')")
    page.wait_for_timeout(400)

    # ==================================================================
    # 7. 「카테고리 관리」 시트
    # ==================================================================
    page.evaluate("() => window.__app.go('diary')")
    page.wait_for_timeout(500)
    page.click("#s-diary .note-add")
    page.wait_for_timeout(800)

    cat = page.evaluate("""() => {
      const sh = document.getElementById('sheet'), cs = getComputedStyle(sh);
      const hd = sh.querySelector('.sheet-hd'), h2 = hd.querySelector('h2'), x = hd.querySelector('[data-close]');
      const sc = sh.querySelector('#catScroll'), line = sh.querySelector('#catLine');
      const inp = sh.querySelector('.cat-new'), inpEl = sh.querySelector('.nord-new');
      const addBtn = sh.querySelector('.nord-add-btn'), hint = sh.querySelector('.cat-hint');
      const row = sh.querySelector('#noteOrderList .nord-row');
      const rcs = getComputedStyle(row), rIn = row.querySelector('.nord-nm'), g = row.querySelector('.nord-grip');
      const save = sh.querySelector('.cat-save');
      const scs = getComputedStyle(save), ics = getComputedStyle(inpEl);
      return {
        title: h2.textContent.trim(), titleSize: getComputedStyle(h2).fontSize, titleWeight: getComputedStyle(h2).fontWeight,
        xPos: getComputedStyle(hd).position, shOverflow: cs.overflowY,
        scrollOverflow: sc ? getComputedStyle(sc).overflowY : '', lineOpacity: line ? getComputedStyle(line).opacity : '',
        lineH: line ? getComputedStyle(line).height : '',
        inpBg: getComputedStyle(inp).backgroundColor, inpH: Math.round(inp.getBoundingClientRect().height),
        inpRadius: getComputedStyle(inp).borderTopLeftRadius, inBorder: ics.borderBottomWidth,
        ph: inpEl.getAttribute('placeholder'), inSize: ics.fontSize,
        addColor: getComputedStyle(addBtn).color, addSize: getComputedStyle(addBtn).fontSize,
        addWeight: getComputedStyle(addBtn).fontWeight,
        hint: hint ? hint.textContent.trim() : '', hintSize: hint ? getComputedStyle(hint).fontSize : '',
        rowH: Math.round(row.getBoundingClientRect().height), rowBg: rcs.backgroundColor, rowBorder: rcs.borderTopWidth,
        rowRadius: rcs.borderTopLeftRadius, nameSize: getComputedStyle(rIn).fontSize, nameWeight: getComputedStyle(rIn).fontWeight,
        gripColor: getComputedStyle(g).color,
        rowEmoji: /[\\u{1F300}-\\u{1FAFF}\\u{2600}-\\u{27BF}]/u.test(sh.querySelector('#noteOrderList').textContent),
        saveH: Math.round(save.getBoundingClientRect().height), saveRadius: scs.borderTopLeftRadius,
        saveBg: scs.backgroundColor, saveFg: scs.color,
        delBase: [...sh.querySelectorAll('#noteOrderList .nord-row')].filter(r => !r.getAttribute('data-title'))
          .map(r => { const d = r.querySelector('.nord-del'); return d ? getComputedStyle(d).display : 'none'; })
      };
    }""")
    check("시트 제목 「카테고리 관리」 20px/600 · 오른쪽 ✕ 는 고정(머리 sticky)",
          cat["title"] == "카테고리 관리" and cat["titleSize"] == "20px" and cat["titleWeight"] == "600"
          and cat["xPos"] == "sticky", cat)
    check("목록 영역만 스크롤", cat["shOverflow"] == "hidden" and cat["scrollOverflow"] in ("auto", "scroll"), cat)
    check("스크롤 전에는 머리 아래 구분선이 숨겨져 있음 (0.5px)",
          cat["lineOpacity"] == "0" and cat["lineH"] in ("0.5px", "1px"), (cat["lineOpacity"], cat["lineH"]))
    check("입력칸 44px · 모서리 12px · var(--surface) 바탕",
          cat["inpH"] == 44 and cat["inpRadius"] == "12px" and cat["inpBg"] == "rgb(244, 244, 245)", cat)
    check("「추가」는 입력칸 안 오른쪽 글자 버튼 — --accent 14/600",
          cat["addColor"] == "rgb(17, 17, 17)" and cat["addSize"] == "14px" and cat["addWeight"] == "600", cat)
    check("placeholder 「새 카테고리 이름」", cat["ph"] == "새 카테고리 이름", cat["ph"])
    check("안내 한 줄 「탭 순서는 ≡를 끌어 바꿔요.」 13px",
          cat["hint"] == "탭 순서는 ≡를 끌어 바꿔요." and cat["hintSize"] == "13px", (cat["hint"], cat["hintSize"]))
    check("카테고리 줄 48px · 모서리 12px · 테두리 없음 · var(--surface)",
          cat["rowH"] == 48 and cat["rowRadius"] == "12px" and cat["rowBorder"] == "0px"
          and cat["rowBg"] == "rgb(244, 244, 245)", cat)
    check("카테고리 이름 15px/500 · ≡ 는 --sub · 이모지 없음",
          cat["nameSize"] == "15px" and cat["nameWeight"] == "500"
          and cat["gripColor"] == "rgb(138, 138, 142)" and not cat["rowEmoji"], cat)
    check("저장하기 48px · 모서리 14px · --btn/--btn-text",
          cat["saveH"] == 48 and cat["saveRadius"] == "14px"
          and cat["saveBg"] == "rgb(17, 17, 17)" and cat["saveFg"] == "rgb(255, 255, 255)", cat)
    check("기본 카테고리(메모·버킷리스트·영화·먹방)는 삭제 버튼 숨김",
          cat["delBase"] and all(d == "none" for d in cat["delBase"]), cat["delBase"])


    # 줄을 누르면 속지 카드가 아코디언으로 펼쳐진다
    page.locator("#sheet #noteOrderList .nord-row").first.click()
    page.wait_for_timeout(500)
    panel = page.evaluate("""() => {
      const p = document.querySelector('#sheet .nk-panel');
      const lbl = p.querySelector('#nkindLbl');
      const cards = [...p.querySelectorAll('.nk-card')];
      const act = cards.find(c => c.classList.contains('active')) || cards[0];
      const acs = getComputedStyle(act), ck = act.querySelector('.nk-ck');
      const d = act.querySelector('.nk-d');
      return {
        open: p.classList.contains('open') && !p.hidden,
        label: lbl ? lbl.textContent.trim() : '', labelSize: lbl ? getComputedStyle(lbl).fontSize : '',
        labelWeight: lbl ? getComputedStyle(lbl).fontWeight : '',
        n: cards.length, cols: getComputedStyle(p.querySelector('.nkind')).gridTemplateColumns.split(' ').length,
        radius: acs.borderTopLeftRadius, bg: acs.backgroundColor,
        tSize: getComputedStyle(act.querySelector('.nk-n')).fontSize,
        tWeight: getComputedStyle(act.querySelector('.nk-n')).fontWeight,
        dSize: d ? getComputedStyle(d).fontSize : '', dColor: d ? getComputedStyle(d).color : '',
        dClamp: d ? getComputedStyle(d).webkitLineClamp : '',
        border: acs.borderTopWidth + ' ' + acs.borderTopColor,
        ck: ck ? getComputedStyle(ck).color : '',
        hintText: (p.querySelector('.nkind-hint') || {}).textContent || ''
      };
    }""")
    check("줄을 누르면 속지가 아래로 펼쳐짐 · 제목 「속지 선택」 13/600",
          panel["open"] and panel["label"] == "속지 선택" and panel["labelSize"] == "13px"
          and panel["labelWeight"] == "600", panel)
    check("속지 카드 2열 · 모서리 12px · var(--surface)",
          panel["cols"] == 2 and panel["radius"] == "12px" and panel["bg"] == "rgb(244, 244, 245)", panel)
    check("속지 카드 제목 14/600 · 설명 12(--sub) 두 줄 제한",
          panel["tSize"] == "14px" and panel["tWeight"] == "600" and panel["dSize"] == "12px"
          and panel["dColor"] == "rgb(138, 138, 142)" and panel["dClamp"] == "2", panel)
    check("고른 속지는 --accent 1.5px 테두리 + 오른쪽 위 체크(--accent)",
          panel["border"] in ("1px rgb(17, 17, 17)", "1.5px rgb(17, 17, 17)")
          and panel["ck"] == "rgb(17, 17, 17)"
          and re.search(r"#sheet \.nk-card\{?[^{]*border:1\.5px solid transparent", css, re.S) is not None, panel)
    check("속지 설명 문장(「…에 쓸 속지를 골라요.」)은 없음", "골라요" not in panel["hintText"], panel["hintText"])

    # 테스트용 카테고리 이름을 더하고 저장 — 데이터가 그대로 남는지
    page.fill("#sheet .nord-new", "요우아아아")
    page.click("#sheet .nord-add-btn")
    page.wait_for_timeout(400)
    page.fill("#sheet .nord-new", "ㅏㅏㅏ")
    page.click("#sheet .nord-add-btn")
    page.wait_for_timeout(400)
    added = page.evaluate("""() => [...document.querySelectorAll('#sheet #noteOrderList .nord-row')].map(r => r.querySelector('.nord-nm').value)""")
    check("「추가」로 목록에 새 줄이 붙음 (요우아아아 · ㅏㅏㅏ)",
          "요우아아아" in added and "ㅏㅏㅏ" in added, added[-3:])
    page.locator("#sheet .cat-save").click()
    page.wait_for_timeout(800)
    saved = page.evaluate("""() => window.__app.state.lists.map(l => l.title)""")
    check("저장하면 카테고리로 저장되고 이름이 그대로 보존됨",
          "요우아아아" in saved and "ㅏㅏㅏ" in saved, saved)
    chips_now = page.evaluate("""() => [...document.querySelectorAll('#s-diary .segs .seg-btn, #s-diary .segs .lchip')].map(c => c.textContent.trim())""")
    check("노트 탭 칩에도 두 카테고리가 이름 그대로", "요우아아아" in chips_now and "ㅏㅏㅏ" in chips_now, chips_now)

    # 목록이 길어지면 그 안만 스크롤되고, 스크롤하면 머리 아래 구분선이 나타난다
    page.evaluate("() => window.__app.go('diary')")
    page.wait_for_timeout(400)
    page.click("#s-diary .note-add")
    page.wait_for_timeout(700)
    for i in range(10):
        page.fill("#sheet .nord-new", "임시 %d" % i)
        page.click("#sheet .nord-add-btn")
        page.wait_for_timeout(120)
    box = page.evaluate("""() => { const s = document.getElementById('catScroll');
      return { sh: s.scrollHeight, ch: s.clientHeight, canScroll: s.scrollHeight > s.clientHeight + 2 }; }""")
    page.evaluate("""() => { const s = document.getElementById('catScroll'); s.scrollTop = 60; s.dispatchEvent(new Event('scroll')); }""")
    page.wait_for_timeout(300)
    line_on = page.evaluate("() => getComputedStyle(document.querySelector('#catLine')).opacity")
    check("목록이 길면 그 안만 스크롤 · 스크롤하면 머리 아래 0.5px 구분선이 나타남",
          box["canScroll"] and line_on == "1", (box, line_on))
    close_sheet(page)      # 임시 줄은 저장하지 않고 닫으면 사라져요
    page.wait_for_timeout(400)
    kept = page.evaluate("() => window.__app.state.lists.map(l => l.title)")
    check("임시 줄은 저장하지 않고 닫으면 목록에 남지 않음",
          not any(t.startswith("임시 ") for t in kept), kept)

    # ==================================================================
    # 8. 설정 「계정」 그룹 · 「계정」 시트 · 위험 확인
    # ==================================================================
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(500)
    acct = page.evaluate("""() => {
      const row = document.querySelector('#s-set [data-act="accountSheet"]');
      if (!row) return null;
      const t = row.querySelector('.mt'), v = row.querySelector('.val'), mc = row.querySelector('.mc');
      const cs = getComputedStyle(row);
      return { title: t.textContent.trim(), val: v ? v.textContent.trim() : '',
               chevron: mc ? mc.textContent.trim() : '', h: Math.round(row.getBoundingClientRect().height),
               old: !!document.querySelector('#s-set [data-act="logout"]') };
    }""")
    check("설정에 「계정」 한 줄 (값 + 오른쪽 화살표) · 예전 계정 관리 줄은 없어짐",
          acct and acct["title"] == "계정" and acct["val"] and acct["chevron"] == "›" and not acct["old"], acct)
    check("계정 값은 이메일 일부 마스킹 (*** 포함 또는 로컬 안내)",
          acct and ("***" in acct["val"] or "이 기기" in acct["val"]), acct and acct["val"])

    page.click('#s-set [data-act="accountSheet"]')
    page.wait_for_timeout(700)
    sheet = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      const rows = [...sh.querySelectorAll('.menu-row')].map(r => {
        const mt = r.querySelector('.mt'), ms = r.querySelector('.ms');
        return { t: mt.textContent.trim(), s: ms ? ms.textContent.trim() : '',
                 color: getComputedStyle(mt).color, danger: r.classList.contains('danger'),
                 h: Math.round(r.getBoundingClientRect().height) };
      });
      const groups = [...sh.querySelectorAll('.set-group')];
      const g1 = groups[0].getBoundingClientRect(), g2 = groups[1] ? groups[1].getBoundingClientRect() : null;
      return { title: sh.querySelector('.sheet-hd h2').textContent.trim(), rows,
               gap: g2 ? Math.round(g2.top - g1.bottom) : null };
    }""")
    check("「계정」 시트 — 로그아웃 · 커플 연결 해제 · 회원 탈퇴",
          sheet["title"] == "계정" and [r["t"] for r in sheet["rows"]] == ["로그아웃", "커플 연결 해제", "회원 탈퇴"], sheet["rows"])
    check("로그아웃 보조 안내 「이 기기에서만 로그아웃해요.」",
          sheet["rows"][0]["s"] == "이 기기에서만 로그아웃해요.", sheet["rows"][0])
    check("위험 항목 두 개는 --danger 색 · 안내 문구 그대로",
          sheet["rows"][1]["color"] == "rgb(217, 72, 59)" and sheet["rows"][1]["s"] == "연결을 끊어요. 기록은 남아요."
          and sheet["rows"][2]["color"] == "rgb(217, 72, 59)" and sheet["rows"][2]["s"] == "계정과 모든 기록이 삭제돼요.",
          sheet["rows"][1:])
    check("로그아웃과 위험 항목 사이 10px 구분", sheet["gap"] == 10, sheet["gap"])

    # 위험 항목 → 한 번 더 확인 (취소가 기본 강조 · 실행은 --danger 글자)
    page.click('#sheet [data-act="deleteAccount"]')
    page.wait_for_timeout(700)
    danger = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      const cancel = sh.querySelector('.danger-cancel'), go = sh.querySelector('.btn-danger-text');
      const cc = cancel ? getComputedStyle(cancel) : null, gc = go ? getComputedStyle(go) : null;
      return { title: sh.querySelector('.sheet-hd h2').textContent.trim(),
               body: sh.querySelector('.sheet-sub').textContent.trim(),
               cancel: cancel ? cancel.textContent.trim() : '', cancelBg: cc ? cc.backgroundColor : '',
               cancelFg: cc ? cc.color : '', go: go ? go.textContent.trim() : '', goFg: gc ? gc.color : '',
               goBg: gc ? gc.backgroundColor : '' };
    }""")
    check("회원 탈퇴 — 삭제될 내용을 알린 확인 시트가 한 번 더",
          danger["title"] == "회원 탈퇴" and "기록" in danger["body"] and "삭제" in danger["body"], danger)
    check("확인 시트 — 취소가 진한 기본 버튼, 실행은 --danger 글자",
          danger["cancel"] == "취소" and danger["cancelBg"] == "rgb(17, 17, 17)"
          and danger["goFg"] == "rgb(217, 72, 59)" and danger["goBg"] in ("rgba(0, 0, 0, 0)", "transparent"), danger)
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)

    # ==================================================================
    # 9. 「프로필」 시트 (통합)
    # ==================================================================
    page.evaluate("() => window.__app.go('home')")
    page.wait_for_timeout(400)
    page.click("#s-home .home-profile")
    page.wait_for_timeout(800)
    prof = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      const h2 = sh.querySelector('.sheet-hd h2');
      const tabs = [...sh.querySelectorAll('.prof-tab')];
      const act = tabs.find(t => t.classList.contains('active')), off = tabs.find(t => !t.classList.contains('active'));
      const av = sh.querySelector('.prof-avbtn'), cam = sh.querySelector('.prof-cam');
      const initials = sh.querySelector('.prof-initial');
      const fields = [...sh.querySelectorAll('.prof-field')];
      const save = sh.querySelector('.prof-save');
      const acs = getComputedStyle(av), ccs = cam ? getComputedStyle(cam) : null;
      const f0 = fields[0], fcs = getComputedStyle(f0);
      return {
        title: h2.textContent.trim(), titleSize: getComputedStyle(h2).fontSize, titleWeight: getComputedStyle(h2).fontWeight,
        close: !!sh.querySelector('.sheet-hd [data-close]'),
        bottomClose: [...sh.querySelectorAll('.btn-line')].some(b => b.textContent.trim() === "닫기"),
        tabs: tabs.map(t => t.textContent.trim()),
        tabH: Math.round(act.getBoundingClientRect().height), tabSize: getComputedStyle(act).fontSize,
        actBg: getComputedStyle(act).backgroundColor, actFg: getComputedStyle(act).color,
        offBg: getComputedStyle(off).backgroundColor, offFg: getComputedStyle(off).color,
        avW: Math.round(av.getBoundingClientRect().width), avRadius: acs.borderRadius,
        camW: cam ? Math.round(cam.getBoundingClientRect().width) : 0, camBg: ccs ? ccs.backgroundColor : '',
        camBorder: ccs ? ccs.borderTopWidth : '',
        plus: !!sh.querySelector('.pr-plus'), del: !!sh.querySelector('.pr-del'),
        initial: initials ? { t: initials.textContent.trim(), size: getComputedStyle(initials).fontSize,
                              weight: getComputedStyle(initials).fontWeight, color: getComputedStyle(initials).color } : null,
        fieldBg: fcs.backgroundColor, fieldRadius: fcs.borderTopLeftRadius,
        fieldPad: fcs.paddingTop + " " + fcs.paddingLeft,
        labels: fields.map(f => f.querySelector('.prof-lb').textContent.trim()),
        labelSize: getComputedStyle(fields[0].querySelector('.prof-lb')).fontSize,
        valSize: getComputedStyle(fields[0].querySelector('.prof-in')).fontSize,
        underline: getComputedStyle(fields[0].querySelector('.prof-in')).borderBottomWidth,
        bdayIcon: !!sh.querySelector('.prof-field-bday .prof-cal'),
        hint: (sh.querySelector('.prof-hint') || {}).textContent || '',
        hintSize: sh.querySelector('.prof-hint') ? getComputedStyle(sh.querySelector('.prof-hint')).fontSize : '',
        saveH: save ? Math.round(save.getBoundingClientRect().height) : 0,
        saveRadius: save ? getComputedStyle(save).borderTopLeftRadius : '',
        saveBg: save ? getComputedStyle(save).backgroundColor : '',
        saveFg: save ? getComputedStyle(save).color : '',
        colorRow: !!sh.querySelector('.pr-color')
      };
    }""")
    check("프로필 시트 — 제목 「프로필」 20/600 · 오른쪽 ✕ · 아래 닫기 버튼 없음",
          prof["title"] == "프로필" and prof["titleSize"] == "20px" and prof["titleWeight"] == "600"
          and prof["close"] and not prof["bottomClose"], prof)
    check("상단 소영 · 준영 알약 탭 (32px · 13px · 선택 --btn/--btn-text · 나머지 --surface/--sub)",
          prof["tabs"][0] and prof["tabH"] == 32 and prof["tabSize"] == "13px"
          and prof["actBg"] == "rgb(17, 17, 17)" and prof["actFg"] == "rgb(255, 255, 255)"
          and prof["offBg"] == "rgb(244, 244, 245)" and prof["offFg"] == "rgb(138, 138, 142)", prof)
    check("아바타 96px 원 · 오른쪽 아래 32px 카메라 버튼(--bg · 0.5px --line)",
          prof["avW"] == 96 and prof["avRadius"] == "50%" and prof["camW"] == 32
          and prof["camBg"] == "rgb(255, 255, 255)" and prof["camBorder"] in ("0.5px", "1px"), prof)
    check("사진 위 ✕·＋ 배지는 없어짐", not prof["plus"] and not prof["del"], prof)
    check("사진이 없으면 이름 첫 글자 32/500 (--sub)",
          prof["initial"] and prof["initial"]["size"] == "32px" and prof["initial"]["weight"] == "500"
          and prof["initial"]["color"] == "rgb(138, 138, 142)", prof["initial"])
    check("입력칸 — var(--surface) · 모서리 12px · 라벨 12(--sub) · 값 15px · 밑줄 없음",
          prof["fieldBg"] == "rgb(244, 244, 245)" and prof["fieldRadius"] == "12px"
          and prof["labels"] == ["닉네임", "생일"] and prof["labelSize"] == "12px"
          and prof["valSize"] == "15px" and prof["underline"] == "0px", prof)
    check("생일 칸 오른쪽 달력 아이콘 · 안내 「홈 D-day에는 월·일만 보여요.」 12px",
          prof["bdayIcon"] and prof["hint"] == "홈 D-day에는 월·일만 보여요." and prof["hintSize"] == "12px", prof)
    check("저장하기 — 48px · 모서리 14px · --btn/--btn-text",
          prof["saveH"] == 48 and prof["saveRadius"] == "14px"
          and prof["saveBg"] == "rgb(17, 17, 17)" and prof["saveFg"] == "rgb(255, 255, 255)", prof)
    check("프로필 컬러 고르기(12색 원)는 없어짐", not prof["colorRow"])

    # 상대 프로필 — 보기만, 저장 버튼 없음 + 안내
    page.click('#sheet [data-act="profTab"][data-who="you"]')
    page.wait_for_timeout(700)
    partner = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      return { save: !!sh.querySelector('.prof-save'),
               note: (sh.querySelector('.prof-note') || {}).textContent || '',
               readonly: [...sh.querySelectorAll('.prof-in')].every(i => i.hasAttribute('readonly')),
               tab: (sh.querySelector('.prof-tab.active') || {}).textContent };
    }""")
    check("상대 프로필 탭 — 읽기만 · 저장 버튼 없음 · 「상대 폰에서만 수정 가능」",
          not partner["save"] and partner["readonly"] and partner["note"] == "상대 폰에서만 수정 가능", partner)
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)

    # 닉네임 저장이 실제로 반영되는지 (데모 값을 잠시 바꿨다가 되돌립니다)
    page.click("#s-home .home-profile")
    page.wait_for_timeout(700)
    before_name = page.evaluate("() => window.__app.state.couple.me")
    page.fill("#sheet #personName", "소영이")
    page.click("#sheet .prof-save")
    page.wait_for_timeout(700)
    saved_name = page.evaluate("() => window.__app.state.couple.me")
    home_name = page.evaluate("() => (document.querySelector('#s-home .hm-cap') || {}).textContent || ''")
    check("닉네임을 바꿔 저장하면 앱에 그대로 반영됨", saved_name == "소영이" and "소영이" in home_name, (saved_name, home_name))
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(400)
    page.click('#s-set [data-act="personSheet"][data-who="me"]')
    page.wait_for_timeout(600)
    page.fill("#sheet #personName", before_name)
    page.click("#sheet .prof-save")
    page.wait_for_timeout(600)

    # ==================================================================
    # 10. 「우리 정보」 · 「기념일」 시트
    # ==================================================================
    # 두 사람 생일이 있는 상태로 (기념일 목록의 생일 줄까지 확인)
    page.evaluate("""() => {
      window.__app.state.couple.birthdays = { me: '1992-06-26', you: '1995-03-03' };
      window.__app.rerender();
    }""")
    page.wait_for_timeout(400)
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(400)
    page.click('#s-set [data-act="openDday"]')
    page.wait_for_timeout(800)
    couple = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      const cs = getComputedStyle(sh);
      const seg = sh.querySelector('.dday-seg');
      const segs = [...sh.querySelectorAll('.dday-seg .seg-btn')];
      const act = segs.find(b => b.classList.contains('active'));
      const acs = getComputedStyle(act);
      const row = sh.querySelector('.dday-anniv');
      const rcs = row ? getComputedStyle(row) : null;
      const nm = row ? row.querySelector('.da-nm') : null;
      const c = row ? row.querySelector('.da-c') : null;
      const go = row ? row.querySelector('.da-go') : null;
      const save = sh.querySelector('.dday-foot .btn-primary');
      return {
        title: sh.querySelector('.sheet-hd h2').textContent.trim(),
        fits: sh.scrollHeight <= sh.clientHeight + 1,
        segBg: getComputedStyle(seg).backgroundColor,
        labels: segs.map(b => b.textContent.trim()),
        segSize: getComputedStyle(segs[0]).fontSize,
        actBg: acs.backgroundColor, actFg: acs.color, actWeight: acs.fontWeight,
        actBorder: acs.borderTopWidth + ' ' + acs.borderTopColor, actRadius: acs.borderTopLeftRadius,
        rowH: row ? Math.round(row.getBoundingClientRect().height) : 0,
        rowBorder: rcs ? rcs.borderTopWidth : '',
        nmSize: nm ? getComputedStyle(nm).fontSize : '',
        cntSize: c ? getComputedStyle(c).fontSize : '', cntColor: c ? getComputedStyle(c).color : '',
        goSize: go ? getComputedStyle(go).fontSize : '',
        saveH: save ? Math.round(save.getBoundingClientRect().height) : 0,
        saveRadius: save ? getComputedStyle(save).borderTopLeftRadius : '',
        hasDesc: !!sh.querySelector('.dday-form .sheet-sub')
      };
    }""")
    check("「우리 정보」 — 한 화면에 스크롤 없이 들어옴", couple["fits"], couple)
    check("D-day 표기 — 트랙 var(--surface) · 칸 글자 14px · 실제 값 두 개",
          couple["segBg"] == "rgb(244, 244, 245)" and couple["segSize"] == "14px"
          and couple["labels"][0].startswith("D+") and couple["labels"][0].endswith("일")
          and "년" in couple["labels"][1] and couple["labels"][1].endswith("째"), couple["labels"])
    check("선택된 칸 — var(--bg) · --text · 500 · 0.5px --line · 모서리 8px",
          couple["actBg"] == "rgb(255, 255, 255)" and couple["actWeight"] == "500"
          and couple["actBorder"].startswith(("0.5px", "1px")) and couple["actRadius"] == "8px", couple)
    check("부가 설명 문장은 없음", not couple["hasDesc"])
    check("「기념일」 줄 — 52px · 위 0.5px 선 · 이름 15 · 개수 13(--sub) · 화살표 16",
          couple["rowH"] == 52 and couple["rowBorder"] in ("0.5px", "1px")
          and couple["nmSize"] == "15px" and couple["cntSize"] == "13px"
          and couple["cntColor"] == "rgb(138, 138, 142)" and couple["goSize"] == "16px", couple)
    check("저장하기 — 48px · 모서리 14px (아래 고정)",
          couple["saveH"] == 48 and couple["saveRadius"] == "14px", couple)

    page.click('#sheet [data-act="annivSheet"]')
    page.wait_for_timeout(800)
    anniv = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      const add = sh.querySelector('.anniv-add');
      const rows = [...sh.querySelectorAll('.anniv-row')].map(r => {
        const nm = r.querySelector('.an-nm'), d = r.querySelector('.an-d'), x = r.querySelector('.an-x');
        return { t: nm.textContent.trim(), nmW: Math.round(nm.getBoundingClientRect().width),
                 nmSize: getComputedStyle(nm).fontSize, dSize: getComputedStyle(d).fontSize,
                 dColor: getComputedStyle(d).color, xSize: getComputedStyle(x).fontSize,
                 xWeight: getComputedStyle(x).fontWeight, right: Math.round(r.getBoundingClientRect().right - x.getBoundingClientRect().right),
                 h: Math.round(r.getBoundingClientRect().height), go: !!r.querySelector('.an-go'),
                 who: r.getAttribute('data-who') };
      });
      return { title: sh.querySelector('.sheet-hd h2').textContent.trim(),
               close: !!sh.querySelector('.sheet-hd [data-close]'),
               add: add.textContent.trim(), addColor: getComputedStyle(add).color,
               addSize: getComputedStyle(add).fontSize, addWeight: getComputedStyle(add).fontWeight, rows };
    }""")
    check("「기념일」 시트 — 제목 · ✕ · 「+ 기념일 추가」(--accent 14/600)",
          anniv["title"] == "기념일" and anniv["close"] and anniv["add"] == "+ 기념일 추가"
          and anniv["addColor"] == "rgb(17, 17, 17)" and anniv["addSize"] == "14px" and anniv["addWeight"] == "600", anniv)
    check("기념일 행 48px · 이름 84px/15px · 날짜 13(--sub) · D-day 오른쪽 13/500",
          anniv["rows"] and all(r["h"] == 48 and r["nmW"] == 84 and r["nmSize"] == "15px"
                                and r["dSize"] == "13px" and r["dColor"] == "rgb(138, 138, 142)"
                                and r["xSize"] == "13px" and r["xWeight"] == "500" and r["right"] < 22
                                for r in anniv["rows"]), anniv["rows"][:3])
    check("주년 · 생일이 모두 목록에 있음",
          any("주년" in r["t"] for r in anniv["rows"]) and any("생일" in r["t"] for r in anniv["rows"]), [r["t"] for r in anniv["rows"]])
    bday_row = [r for r in anniv["rows"] if "생일" in r["t"]]
    check("생일 행은 › 로 프로필 탭에 바로 연결", bday_row and bday_row[0]["go"] and bday_row[0]["who"] in ("me", "you"), bday_row)

    # + 기념일 추가 → 이름·날짜로 실제 추가
    page.click('#sheet [data-act="annivAdd"]')
    page.wait_for_timeout(700)
    page.fill("#annivForm input[name='name']", "첫 여행")
    page.fill("#annivForm input[name='date']", "2027-03-14")
    page.click("#annivForm button[type='submit']")
    page.wait_for_timeout(800)
    added = page.evaluate("""() => ({
      names: [...document.querySelectorAll('#sheet .anniv-row .an-nm')].map(n => n.textContent.trim()),
      state: (window.__app.state.anniv || []).map(a => a.name) })""")
    check("「+ 기념일 추가」로 이름·날짜를 넣으면 목록에 더해짐",
          "첫 여행" in added["names"] and "첫 여행" in added["state"], added)

    # 생일 행 → 프로필 시트의 그 사람 탭
    page.click('#sheet .anniv-row[data-who="you"], #sheet .anniv-row[data-who="me"]')
    page.wait_for_timeout(700)
    jump = page.evaluate("""() => ({
      title: (document.querySelector('#sheet .sheet-hd h2') || {}).textContent,
      tab: (document.querySelector('#sheet .prof-tab.active') || {}).textContent })""")
    check("생일 행을 누르면 프로필 시트의 그 사람 탭이 열림", jump["title"] == "프로필" and jump["tab"], jump)
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)

    # 프로필 컬러 → 일정 색 이전 (저장된 컬러 값은 그대로 남겨 둡니다)
    ctx2 = new_ctx(browser)
    ctx2.add_init_script("window.__TWOLOG_MODE = 'local';")
    p2 = ctx2.new_page()
    stub_route(p2)
    p2.goto(URL + "?sync=local", wait_until="networkidle")
    p2.wait_for_timeout(1000)
    p2.evaluate("""() => {
      const d = JSON.parse(JSON.stringify(window.__app.state));
      delete d.ui;
      d.couple = d.couple || {};
      d.couple.colors = Object.assign({}, d.couple.colors, { me: "#5B7048" });
      d.couple.sched = Object.assign({}, d.couple.sched, { me: "#9E636B" });   /* 아직 일정 색을 안 고른 상태 */
      d.mig = d.mig || {};
      delete d.mig.profColor;
      localStorage.setItem("twolog:v1:state", JSON.stringify(d));
      const lt = JSON.parse(localStorage.getItem("twolog:v1:localTheme") || "{}");
      lt.colors = Object.assign({}, lt.colors, { me: "#5B7048" });
      lt.sched = Object.assign({}, lt.sched, { me: "#9E636B" });
      delete lt.profColor;
      localStorage.setItem("twolog:v1:localTheme", JSON.stringify(lt));
    }""")
    p2.reload(wait_until="networkidle")
    p2.wait_for_timeout(1300)
    mig = p2.evaluate("""() => ({ colors: window.__app.state.couple.colors.me,
      sched: window.__app.state.couple.sched.me })""")
    check("프로필 컬러 값은 지우지 않고, 일정 색 미지정이면 그 색을 일정 색 초기값으로",
          mig["colors"] == "#5B7048" and mig["sched"] == "#5B7048", mig)
    ctx2.close()
    page.bring_to_front()

    # ==================================================================
    # 11. 라이트 · 다크 — 시야 · 잘림 · 스크린샷
    # ==================================================================
    shots = []
    for mode in ("light", "dark"):
        page.evaluate("(m) => window.__app.setMode(m)", mode)
        page.wait_for_timeout(350)
        for tab, name in (("home", "home"), ("cal", "cal"), ("diary", "note"), ("photo", "photo"), ("set", "set")):
            page.evaluate("(t) => window.__app.go(t)", tab)
            page.wait_for_timeout(600)
            audit(page, "%s/%s" % (mode, name))
            clip_audit(page, "%s/%s" % (mode, name))
            path = os.path.join(SHOT, "v62-%s-%s.png" % (name, mode))
            page.screenshot(path=path)
            shots.append(path)
        # 카테고리 관리 시트
        page.evaluate("() => window.__app.go('diary')")
        page.wait_for_timeout(500)
        page.click("#s-diary .note-add")
        page.wait_for_timeout(800)
        audit(page, "%s/cat-sheet" % mode)
        clip_audit(page, "%s/cat-sheet" % mode)
        page.screenshot(path=os.path.join(SHOT, "v62-cat-sheet-%s.png" % mode))
        # 속지 펼친 모습도 한 장
        page.locator("#sheet #noteOrderList .nord-row").first.click()
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(SHOT, "v62-cat-sheet-open-%s.png" % mode))
        close_sheet(page)
        # 계정 · 프로필 · 우리 정보 · 기념일 시트
        page.evaluate("() => window.__app.go('set')")
        page.wait_for_timeout(500)
        page.click('#s-set [data-act="accountSheet"]')
        page.wait_for_timeout(700)
        audit(page, "%s/account" % mode)
        clip_audit(page, "%s/account" % mode)
        page.screenshot(path=os.path.join(SHOT, "v62-set-account-%s.png" % mode))
        close_sheet(page)

        page.evaluate("() => window.__app.go('home')")
        page.wait_for_timeout(400)
        page.click("#s-home .home-profile")
        page.wait_for_timeout(700)
        audit(page, "%s/profile" % mode)
        clip_audit(page, "%s/profile" % mode)
        page.screenshot(path=os.path.join(SHOT, "v62-profile-sheet-%s.png" % mode))
        close_sheet(page)

        page.evaluate("() => window.__app.go('set')")
        page.wait_for_timeout(400)
        page.click('#s-set [data-act="openDday"]')
        page.wait_for_timeout(800)
        audit(page, "%s/couple" % mode)
        clip_audit(page, "%s/couple" % mode)
        page.screenshot(path=os.path.join(SHOT, "v62-couple-sheet-%s.png" % mode))
        page.click('#sheet [data-act="annivSheet"]')
        page.wait_for_timeout(800)
        audit(page, "%s/anniv" % mode)
        clip_audit(page, "%s/anniv" % mode)
        page.screenshot(path=os.path.join(SHOT, "v62-anniv-sheet-%s.png" % mode))
        close_sheet(page)

        # 사진 날짜 모아보기
        page.evaluate("() => window.__app.go('photo')")
        page.wait_for_timeout(600)
        page.locator("#s-photo .pola").last.click()
        page.wait_for_timeout(600)
        audit(page, "%s/photoday" % mode)
        clip_audit(page, "%s/photoday" % mode)
        page.screenshot(path=os.path.join(SHOT, "v62-photoday-%s.png" % mode))
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)

    check("라이트·다크 스크린샷 저장 (홈·캘린더·노트·사진첩·설정 10장 + 시트·모아보기)",
          len(shots) == 10 and os.path.exists(os.path.join(SHOT, "v62-cat-sheet-light.png"))
          and os.path.exists(os.path.join(SHOT, "v62-cat-sheet-dark.png")), len(shots))
    check("콘솔/페이지 오류 0건", not errs, errs[:4])
    ctx.close()
    browser.close()

print()
print("실패:", fails if fails else "없음")
import sys
sys.exit(1 if fails else 0)
