"""투로그 v74 확인 — 캘린더 머리 아이콘 「찾기 · 달력」 + 달력 세로 확장 · 사진첩 댓글 수정

    python3 tests/v74.py

1) 버전 — sw.js «twolog-v74» · app.js APP_VERSION "v74" · 설정 맨 위 「버전 v74」
2) 캘린더 머리 — 오른쪽 두 아이콘이 [찾기][달력] 순서 · 22px · var(--text) 로 진하게
   (v73 은 [달력][돋보기] · 19/20px · --ink-2)
3) 달력 세로 — 한 주 92px(74 → 92) · 빈 주를 뺀 모든 주 85px 이상 · 격자 높이도 늘어남
   · 날짜 칸·주 여백·달력 아래 여백이 함께 넓어짐 · 연속 보기에서도 같은 높이
4) 댓글 줄 — 내 댓글·내 답글은 「답글 · 수정 · 삭제」, 상대 댓글은 「답글」만
5) 수정 — 누르면 댓글 칸에 기존 글 · 「수정」 버튼 · 「댓글 수정 중 · 수정 취소 ×」
   · 취소하면 적던 글로 복귀 · 제출하면 그 댓글 글만 바뀌고 「수정됨」 표시 · 새 댓글은 안 늘어남
6) 로컬 모드에서도 저장 — 고친 댓글이 새로 열어도 그대로 (수정됨 포함)
7) 스크린샷 → downloads/twolog-screens/v74-cal-expanded.png · v74-photo-cmt-edit.png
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


def stub_route(page):
    page.route(ESM, lambda route: route.fulfill(status=200,
                                                content_type="application/javascript", body=STUB))


# 로컬 모드 사진 업로드에 쓸 그림 (저장소 아이콘)
PHOTO_FILE = os.path.join(ROOT, "icons", "icon-192.png")

PARTICIPANT = None  # 준영 이름 (데모 기준) — 아래에서 채웁니다


# --- 공용 JS -----------------------------------------------------------------
CAL_JS = """() => {
  const sec = document.getElementById('s-cal');
  const acts = sec.querySelector('.cal-acts');
  const btns = [...acts.querySelectorAll('button')].map(b => {
    const r = b.getBoundingClientRect();
    const sv = b.querySelector('svg');
    const s = sv ? getComputedStyle(sv) : null;
    return {act: b.getAttribute('data-act'), label: b.getAttribute('aria-label'),
            left: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width),
            svgW: sv ? Math.round(sv.getBoundingClientRect().width) : 0,
            svgCss: s ? s.width : null, stroke: s ? s.strokeWidth : null,
            color: getComputedStyle(b).color};
  });
  const rows = [...sec.querySelectorAll('.cal-row')].map((r, i) => ({
    i, h: Math.round(r.getBoundingClientRect().height),
    bars: r.querySelectorAll('.ebar').length,
    days: r.querySelectorAll('.day:not(.blank)').length
  }));
  const grid = sec.querySelector('.cal-grid');
  const week = sec.querySelector('.cal-week') || sec.querySelector('.cal-week-stick');
  const cal = sec.querySelector('.cal');
  const cs = cal ? getComputedStyle(cal) : null;
  return {
    btns,
    order: btns.map(b => b.act),
    rows,
    full: rows.filter(r => r.i < rows.length - 1 || r.bars > 0),
    gridH: grid ? Math.round(grid.getBoundingClientRect().height) : null,
    weekPad: week ? getComputedStyle(week).paddingBottom : null,
    calPadTop: cs ? cs.paddingTop : null, calPadBottom: cs ? cs.paddingBottom : null,
    calMarginTop: cs ? cs.marginTop : null,
    monthColor: (sec.querySelector('.cal-month') ? getComputedStyle(sec.querySelector('.cal-month')).color : null),
    dayH: Math.round(sec.querySelector('.day:not(.blank)').getBoundingClientRect().height),
    topH: Math.round(sec.querySelector('.cal-top').getBoundingClientRect().height)
  };
}"""

CMT_JS = """() => {
  const rows = [...document.querySelectorAll('#s-photo .dcmt-day .cmt')];
  return rows.map(r => ({
    cid: r.getAttribute('data-cid'), pid: r.getAttribute('data-pid'),
    text: (r.querySelector('.cmt-t') || {}).textContent || '',
    head: (r.querySelector('.cmt-h') || {}).textContent || '',
    edited: !!r.querySelector('.cmt-ed'),
    acts: [...r.querySelectorAll('.cmt-acts button')].map(b => ({
      act: b.getAttribute('data-act'), t: b.textContent.trim()
    }))
  }));
}"""

FORM_JS = """() => {
  const f = document.querySelector('#s-photo .dcmt-day .cmt-form');
  const bar = document.querySelector('#s-photo .dcmt-day .cmt-editbar');
  const tin = f ? f.querySelector('.cmt-in') : null;
  return {
    val: tin ? tin.value : null, ph: tin ? tin.placeholder : null,
    send: f ? f.querySelector('.cmt-send').textContent : null,
    edit: f ? f.querySelector('input[name="edit"]').value : null,
    bar: bar ? {text: bar.textContent, cancel: !!bar.querySelector('[data-act="cmtEditCancel"]')} : null,
    focused: !!document.activeElement && document.activeElement.classList
             && document.activeElement.classList.contains('cmt-in'),
    h: tin ? tin.style.height : null
  };
}"""

STATE_CMT = """(cid) => {
  const S = window.__app.state;
  let out = null;
  S.photos.forEach(p => (p.comments || []).forEach(c => {
    if (c.id === cid) out = {text: c.text, edited: c.edited || 0, replies: (c.replies || []).length};
    (c.replies || []).forEach(r => { if (r.id === cid) out = {text: r.text, edited: r.edited || 0, to: r.to}; });
  }));
  return out;
}"""

INJECT = """() => {
  const S = window.__app.state;
  const sec = document.querySelector('#s-photo .dcmt-day');
  const day = sec.getAttribute('data-day');
  const rep = S.photos.find(p => String(p.date || '').slice(0, 10) === day) || S.photos[0];
  const at = (m) => new Date(Date.now() - m * 60000).toISOString();
  rep.comments = [
    {id: 'v74you', who: 'you', text: '여기 진짜 좋았다', at: at(60),
     replies: [{id: 'v74rep', who: 'me', text: '응 또 가자', at: at(30), to: '준영'}]},
    {id: 'v74me', who: 'me', text: '다음엔 저녁에 오자', at: at(10), replies: []}
  ];
  window.__app.rerender();
  return {pid: rep.id, day: day};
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
    check("sw.js 캐시 twolog-v74", 'const VERSION = "twolog-v74"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v74", 'var APP_VERSION = "v74"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("달력 한 주 최소 높이 ROW_MIN = 92 (v73 74)", "ROW_MIN = 92" in app_js)
    check("날짜 숫자 아래 여백 TOP_H = 44 (v73 38)", "TOP_H = 44" in app_js)
    p0.close()
    c0.close()

    # ==================================================================
    # 2~3. 캘린더 — 아이콘 순서·크기·진하기 · 세로 확장
    # ==================================================================
    errs = []
    ctx = new_ctx(browser, color_scheme="light")
    pg = ctx.new_page()
    watch(pg, errs)
    stub_route(pg)
    pg.goto(URL + "?demo=1", wait_until="networkidle")
    pg.wait_for_timeout(1400)
    pg.evaluate("() => window.__app.setMode('light')")
    pg.evaluate("() => window.__app.go('cal')")
    pg.wait_for_timeout(900)
    cal = pg.evaluate(CAL_JS)

    check("캘린더 머리 아이콘 순서 = [찾기][달력]", cal["order"] == ["calSearch", "calScrollToggle"],
          cal["order"])
    check("찾기 아이콘이 달력 아이콘 왼쪽", cal["btns"][0]["left"] < cal["btns"][1]["left"],
          [b["left"] for b in cal["btns"]])
    check("아이콘 두 개가 22px (20~22px)", all(20 <= b["svgW"] <= 22 for b in cal["btns"]),
          [b["svgW"] for b in cal["btns"]])
    check("아이콘 CSS 크기 22px", all(b["svgCss"] == "22px" for b in cal["btns"]),
          [b["svgCss"] for b in cal["btns"]])
    check("아이콘 굵기 stroke-width 1.7 (다른 탭과 같음)",
          all(b["stroke"] == "1.7px" for b in cal["btns"]), [b["stroke"] for b in cal["btns"]])
    check("아이콘 색 = var(--text) (진한 글씨색)", all(b["color"] == "rgb(17, 17, 17)" for b in cal["btns"]),
          [b["color"] for b in cal["btns"]])
    check("아이콘 색이 예전 회색(rgb(138,138,142))이 아님",
          all(b["color"] != "rgb(138, 138, 142)" for b in cal["btns"]), [b["color"] for b in cal["btns"]])
    check("아이콘 버튼 30~38px", all(30 <= b["w"] <= 38 for b in cal["btns"]), [b["w"] for b in cal["btns"]])
    check("머리 높이 40px 이상 (달력 화살표와 나란히)", cal["topH"] >= 40, cal["topH"])

    check("5~6주 달력", 5 <= len(cal["rows"]) <= 6, len(cal["rows"]))
    check("빈 주를 뺀 모든 주가 85px 이상",
          all(r["h"] >= 85 for r in cal["full"]), [(r["i"], r["h"]) for r in cal["rows"]])
    check("한 주가 92px 이상 (v73 74px) — 가장 작은 주도 85px 이상",
          min(r["h"] for r in cal["full"]) >= 92,
          [r["h"] for r in cal["rows"]])
    check("격자 높이 400px 이상 (v73 367px)", cal["gridH"] >= 400, cal["gridH"])
    check("날짜 칸 높이도 80px 이상", cal["dayH"] >= 80, cal["dayH"])
    check("주 요일 줄 아래 여백 10px (v73 6px)", cal["weekPad"] == "10px", cal["weekPad"])
    check("달력 위아래 여백 확장 (padding 8px / 14px)",
          cal["calPadTop"] == "8px" and cal["calPadBottom"] == "14px",
          (cal["calPadTop"], cal["calPadBottom"]))
    check("설정 맨 위 「버전 v74」",
          pg.evaluate("""() => { window.__app.go('set'); return (document.querySelector('#s-set .app-ver') || {}).textContent || ''; }""").strip() == "버전 v74")
    pg.evaluate("() => window.__app.go('cal')")
    pg.wait_for_timeout(800)
    pg.screenshot(path=os.path.join(SHOT, "v74-cal-expanded.png"))

    # 연속 보기에서도 같은 높이
    pg.evaluate("() => document.querySelector('#s-cal .cal-cont-btn').click()")
    pg.wait_for_timeout(1000)
    cont = pg.evaluate(CAL_JS)
    check("연속 보기 — 일정이 있는 주는 모두 92px 이상",
          all(r["h"] >= 92 for r in cont["rows"] if r["bars"] > 0),
          [(r["i"], r["h"], r["bars"]) for r in cont["rows"][:10]])
    check("연속 보기 — 아이콘 순서 그대로 [찾기][달력]",
          cont["order"] == ["calSearch", "calScrollToggle"], cont["order"])
    pg.evaluate("() => document.querySelector('#s-cal .cal-cont-btn').click()")
    pg.wait_for_timeout(700)

    # 넓은 화면(아이폰 15 프로 맥스)에서도 주가 납작해지지 않음
    coarse = new_ctx(browser, viewport={"width": 430, "height": 932}, color_scheme="light")
    cg = coarse.new_page()
    watch(cg, errs)
    stub_route(cg)
    cg.goto(URL + "?demo=1", wait_until="networkidle")
    cg.wait_for_timeout(1300)
    cg.evaluate("() => window.__app.go('cal')")
    cg.wait_for_timeout(800)
    big = cg.evaluate(CAL_JS)
    check("430px 화면에서도 주 92px 이상",
          all(r["h"] >= 92 for r in big["full"]), [r["h"] for r in big["rows"]])
    coarse.close()

    # ==================================================================
    # 4~5. 사진첩 댓글 — 답글·수정·삭제 · 수정 모드
    # ==================================================================
    pg.evaluate("() => window.__app.go('photo')")
    pg.wait_for_timeout(900)
    pg.locator("#s-photo .pola").first.click()
    pg.wait_for_timeout(700)
    pg.locator("#s-photo .dg-cell").first.click()
    pg.wait_for_timeout(800)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    info = pg.evaluate(INJECT)
    pg.wait_for_timeout(900)
    rows = pg.evaluate(CMT_JS)
    byid = {r["cid"]: r for r in rows}
    check("댓글 3개(댓글·답글·댓글)가 그려짐", len(rows) == 3, [(r["cid"], r["text"]) for r in rows])
    check("상대 댓글(v74you)은 「답글」만",
          [a["t"] for a in byid["v74you"]["acts"]] == ["답글"],
          [a["t"] for a in byid["v74you"]["acts"]])
    check("내 댓글(v74me)은 「답글 · 수정 · 삭제」",
          [a["t"] for a in byid["v74me"]["acts"]] == ["답글", "수정", "삭제"],
          [a["t"] for a in byid["v74me"]["acts"]])
    check("내 답글(v74rep)도 「답글 · 수정 · 삭제」",
          [a["t"] for a in byid["v74rep"]["acts"]] == ["답글", "수정", "삭제"],
          [a["t"] for a in byid["v74rep"]["acts"]])
    check("수정 버튼은 data-act=cmtEdit", byid["v74me"]["acts"][1]["act"] == "cmtEdit",
          byid["v74me"]["acts"])
    check("댓글 줄에 사진 id(data-pid)가 붙어 있음", all(r["pid"] for r in rows), [r["pid"] for r in rows])

    # 수정 누르기
    pg.locator('#s-photo .dcmt-day .cmt[data-cid="v74me"] [data-act="cmtEdit"]').click()
    pg.wait_for_timeout(600)
    fm = pg.evaluate(FORM_JS)
    check("수정 — 입력칸에 기존 댓글 글", fm["val"] == "다음엔 저녁에 오자", fm["val"])
    check("수정 — 안내 문구 「댓글 수정」", fm["ph"] == "댓글 수정", fm["ph"])
    check("수정 — 버튼이 「수정」으로", fm["send"] == "수정", fm["send"])
    check("수정 — 입력칸에 커서", fm["focused"] is True, fm)
    check("수정 — 고칠 댓글 id 가 폼에 담김", fm["edit"] == "v74me", fm["edit"])
    check("수정 — 입력칸 위 「댓글 수정 중 · 수정 취소 ×」",
          fm["bar"] and "수정 취소" in fm["bar"]["text"] and fm["bar"]["cancel"], fm["bar"])
    pg.screenshot(path=os.path.join(SHOT, "v74-photo-cmt-edit.png"))

    # 취소 — 적던 글로 복귀 (수정 모드에서 먼저 빠져나온 뒤)
    pg.locator('#s-photo .dcmt-day .cmt-editbar [data-act="cmtEditCancel"]').click()
    pg.wait_for_timeout(400)
    pg.fill("#s-photo .dcmt-day .cmt-form .cmt-in", "적던 글")
    pg.locator('#s-photo .dcmt-day .cmt[data-cid="v74rep"] [data-act="cmtEdit"]').click()
    pg.wait_for_timeout(400)
    pg.locator('#s-photo .dcmt-day .cmt-editbar [data-act="cmtEditCancel"]').click()
    pg.wait_for_timeout(500)
    fc = pg.evaluate(FORM_JS)
    check("수정 취소 — 입력칸이 적던 글로 복귀", fc["val"] == "적던 글", fc["val"])
    check("수정 취소 — 버튼이 「등록」으로", fc["send"] == "등록", fc["send"])
    check("수정 취소 — 안내 줄 사라짐", fc["bar"] is None, fc["bar"])
    check("수정 취소 — 수정 id 비움", fc["edit"] == "", fc["edit"])

    # 다시 수정 → 저장
    pg.locator('#s-photo .dcmt-day .cmt-form .cmt-in').fill("")
    pg.locator('#s-photo .dcmt-day .cmt[data-cid="v74me"] [data-act="cmtEdit"]').click()
    pg.wait_for_timeout(500)
    pg.locator('#s-photo .dcmt-day .cmt-form .cmt-in').fill("다음엔 저녁에 꼭 오자")
    pg.locator('#s-photo .dcmt-day .cmt-form .cmt-send').click()
    pg.wait_for_timeout(900)
    after = pg.evaluate(CMT_JS)
    by2 = {r["cid"]: r for r in after}
    check("수정 저장 — 댓글 3개 그대로 (새 댓글이 늘지 않음)", len(after) == 3, len(after))
    check("수정 저장 — 고친 글로 바뀜", by2["v74me"]["text"] == "다음엔 저녁에 꼭 오자",
          by2["v74me"]["text"])
    check("수정 저장 — 시각 옆 「수정됨」 표시", by2["v74me"]["edited"] is True, by2["v74me"]["head"])
    st = pg.evaluate(STATE_CMT, "v74me")
    check("수정 저장 — 상태에 edited 시각이 남음", st and st["edited"] > 0, st)
    check("수정 저장 — 상태의 글도 바뀜", st and st["text"] == "다음엔 저녁에 꼭 오자", st)
    fm2 = pg.evaluate(FORM_JS)
    check("수정 저장 — 입력칸 비움 · 버튼 「등록」 복귀",
          fm2["val"] == "" and fm2["send"] == "등록", fm2)
    check("수정 저장 — 안내 줄 사라짐", fm2["bar"] is None, fm2["bar"])
    check("수정 저장 — 수정 id 비움", fm2["edit"] == "", fm2["edit"])

    # 상대 댓글에는 수정 버튼이 없어 눌러도 수정 모드가 되지 않음
    hasyou = pg.locator('#s-photo .dcmt-day .cmt[data-cid="v74you"] [data-act="cmtEdit"]').count()
    check("상대 댓글에는 수정 버튼 없음", hasyou == 0, hasyou)

    # 답글 모드와 수정 모드가 섞이지 않음
    pg.locator('#s-photo .dcmt-day .cmt[data-cid="v74you"] [data-act="cmtReply"]').click()
    pg.wait_for_timeout(400)
    rp = pg.evaluate("""() => {
      const f = document.querySelector('#s-photo .dcmt-day .cmt-form');
      return {re: f.querySelector('input[name="re"]').value,
              ph: f.querySelector('.cmt-in').placeholder,
              cancel: !!document.querySelector('#s-photo .dcmt-day .cmt-cancel')};
    }""")
    check("답글 모드 — 대상 댓글과 @이름 안내", rp["re"] == "v74you" and rp["ph"].startswith("@"), rp)
    check("답글 모드 — 「취소」 버튼", rp["cancel"] is True, rp)
    pg.locator('#s-photo .dcmt-day .cmt[data-cid="v74me"] [data-act="cmtEdit"]').click()
    pg.wait_for_timeout(500)
    mix = pg.evaluate("""() => {
      const f = document.querySelector('#s-photo .dcmt-day .cmt-form');
      return {re: f.querySelector('input[name="re"]').value,
              cancel: !!document.querySelector('#s-photo .dcmt-day .cmt-cancel'),
              edit: f.querySelector('input[name="edit"]').value};
    }""")
    check("수정을 누르면 답글 모드는 풀림",
          mix["re"] == "" and mix["cancel"] is False and mix["edit"] == "v74me", mix)
    pg.locator('#s-photo .dcmt-day .cmt-editbar [data-act="cmtEditCancel"]').click()
    pg.wait_for_timeout(300)
    pg.locator('#s-photo .dcmt-day .cmt-form .cmt-in').fill("")
    check("사진첩 콘솔 오류 없음", len(errs) == 0, errs[:4])
    ctx.close()

    # ==================================================================
    # 6. 로컬 모드 — 고친 댓글이 새로 열어도 그대로 (save)
    # ==================================================================
    errs = []
    jpg_path = PHOTO_FILE
    ctx = new_ctx(browser, color_scheme="light")
    ctx.add_init_script("window.__TWOLOG_MODE = 'local';")
    pg = ctx.new_page()
    watch(pg, errs)
    pg.goto(URL, wait_until="networkidle")
    pg.wait_for_timeout(800)

    pg.locator("#tabbar .tab").nth(3).click()
    pg.wait_for_timeout(500)
    pg.set_input_files("#photoInput", [jpg_path])
    pg.wait_for_timeout(600)
    pg.click('#sheetForm button[type="submit"]')
    pg.wait_for_timeout(1600)
    pg.locator("#s-photo .pola").first.click()
    pg.wait_for_timeout(700)
    check("로컬 — 그날 댓글 칸이 보임", pg.locator("#s-photo .dcmt-day .cmt-form").count() == 1,
          pg.locator("#s-photo .dcmt-day .cmt-form").count())

    pg.locator('#s-photo .dcmt-day .cmt-form .cmt-in').fill("처음 쓴 댓글")
    pg.locator('#s-photo .dcmt-day .cmt-form .cmt-send').click()
    pg.wait_for_timeout(900)
    rows = pg.evaluate(CMT_JS)
    check("로컬 — 댓글 한 개가 내 이름으로", len(rows) == 1 and [a["t"] for a in rows[0]["acts"]] == ["답글", "수정", "삭제"],
          rows)
    cid = rows[0]["cid"]

    pg.locator("#s-photo .dcmt-day .cmt [data-act=\"cmtEdit\"]").click()
    pg.wait_for_timeout(500)
    pg.locator('#s-photo .dcmt-day .cmt-form .cmt-in').fill("고쳐 쓴 댓글")
    pg.locator('#s-photo .dcmt-day .cmt-form .cmt-send').click()
    pg.wait_for_timeout(1000)
    check("로컬 — 화면에서 바로 바뀜",
          any(r["text"] == "고쳐 쓴 댓글" for r in pg.evaluate(CMT_JS)), pg.evaluate(CMT_JS))

    pg.reload(wait_until="networkidle")
    pg.wait_for_timeout(1200)
    pg.locator("#tabbar .tab").nth(3).click()
    pg.wait_for_timeout(700)
    pg.locator("#s-photo .pola").first.click()
    pg.wait_for_timeout(900)
    rows2 = pg.evaluate(CMT_JS)
    check("로컬 — 새로 열어도 고친 댓글이 남음", len(rows2) == 1 and rows2[0]["text"] == "고쳐 쓴 댓글",
          rows2)
    check("로컬 — 새로 열어도 「수정됨」 표시", rows2 and rows2[0]["edited"] is True, rows2)
    check("로컬 — 콘솔 오류 없음", len(errs) == 0, errs[:4])
    ctx.close()

    browser.close()

print()
print("실패:", fails if fails else "없음")
sys.exit(1 if fails else 0)
