"""투로그 v68 확인 — 프로필 · 노트 · 일정 추가 · 사진첩 일괄 개편

    python3 tests/v68.py

1) 버전 — sw.js «twolog-v68» · app.js APP_VERSION "v68" · 설정 맨 위 「버전 v68」
2) 프로필 (Supabase 스텁 · 소영 폰)
   · 소영 탭 — 닉네임·생일 고치기 가능 · 저장하기 있음
   · 준영 탭 — 닉네임은 읽기 전용(회색) + 자물쇠 + "준영 폰에서만 사진·닉네임을 바꿀 수 있어요"
     · 사진은 카메라 대신 자물쇠 · 생일은 고치기 가능 · 저장하기 있음
     · 「상대 폰에서만 수정 가능」 옛 문구는 사라짐
   · 준영 생일을 넣어 저장하면 로컬·서버(settings key=birthdays)에 남고 새로고침해도 그대로
   · 연도 없이 저장된 예전 값(«6월 26일»)은 그냥 저장해도 지워지지 않음 (+안내 한 줄)
   · 준영 폰(swap)에서도 같은 생일이 보이고, 거기서 저장해도 값이 뒤집히지 않음
   · 서버 저장이 실패하면 «저장했어요» 대신 실패를 알려 줌
3) 노트 — 카테고리 칩 줄이 화면 오른쪽 끝까지 · 마지막 칩까지 온전히 보임
   · 카드 제목 가운데 정렬 · 선택 칩은 노트 포인트 색(진한 톤) + 흰 글씨
   · 「새 리스트」 카드 — 모양·크기 그대로, 바탕은 포인트 색 14% · ＋/글씨는 진한 톤 · 연한 색이면 얇은 테두리
   · 「새 다이어리」 버튼도 포인트 색 · 삭제 버튼은 빨강 유지
4) 일정 추가 — 「추가하기/저장하기」 버튼과 선택한 함께/소영/준영 칩 테두리가 캘린더 포인트 색
   · 홈에서 열어도 캘린더 색
5) 사진첩 — 진입 시 위·아래 같은 높이의 흰 여백 + 온전한 최근 3일 + 위쪽에 잘린 사진 0
   · 위로 스크롤하면 이전 날짜가 화면 위(아이콘 줄 아래)까지 이어짐 (숨김이 풀림 · 빈 틈 없음)
   · 사진이 적을 때(3일)도 위·아래 대칭
6) 다크 모드 — 같은 규칙이 어두운 화면에서도 (글씨 대비 · 사진 여백 대칭 · 일정 버튼 글씨)
7) 콘솔/페이지 오류 0건

스크린샷 → downloads/twolog-screens/ (v68-*.png)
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
    page.route(ESM, lambda route: route.fulfill(status=200, content_type="application/javascript", body=STUB))


# ---------------------------------------------------------------- 프로필(원격)
CID, USO, UJUN = "couple-v68", "user-v68-so", "user-v68-jun"
DB = {
    "users": {USO: {"id": USO, "email": "so@twolog.app", "password": "pw123456"},
              UJUN: {"id": UJUN, "email": "jun@twolog.app", "password": "pw123456"}},
    "couples": [{"id": CID, "invite_code": "867276", "members": [USO, UJUN],
                 "me": "소영", "you": "준영", "since": "2026-02-25",
                 "phrase": "준영이가 소영이 쫓아다닌지", "fmt": "D",
                 "colors": {"me": "#9E636B", "you": "#3D5C82"},
                 "sched": {"me": "#9E636B", "you": "#3D5C82", "both": "#625A7F"}}],
    "events": [], "photos": [], "notes": [],
    "settings": [{"couple_id": CID, "key": "birthdays", "value": {"me": "6월 26일", "you": "3월 15일"}}],
    "uploads": [], "seq": 7,
}


def seed_js(uid, email, db=None):
    return """(() => {
      if (localStorage.getItem('stub-sb-db')) return;
      localStorage.setItem('stub-sb-db', %s);
      localStorage.setItem('stub-sb-session', JSON.stringify({
        access_token: 't', refresh_token: 'r', user: { id: %s, email: %s } }));
    })();""" % (json.dumps(json.dumps(db or DB, ensure_ascii=False)), json.dumps(uid), json.dumps(email))


def open_remote(browser, uid, errs, db=None, **kw):
    ctx = new_ctx(browser, **kw)
    ctx.add_init_script(seed_js(uid, DB["users"][uid]["email"], db))
    ctx.add_init_script("window.__TWOLOG_MODE = 'remote';")
    page = ctx.new_page()
    watch(page, errs)
    stub_route(page)
    page.goto(URL, wait_until="domcontentloaded")
    page.wait_for_selector("#tabbar .tab", timeout=25000)
    page.wait_for_timeout(2400)
    return ctx, page


def open_profile(page, who="me"):
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(350)
    page.click('#s-set .cc-side[data-who="me"]')
    page.wait_for_timeout(500)
    if who != "me":
        page.click('#sheet [data-act="profTab"][data-who="%s"]' % who)
        page.wait_for_timeout(450)


PROFILE_JS = """() => {
  const f = document.getElementById('personForm');
  if (!f) return null;
  const n = f.querySelector('[name=name]'), d = f.querySelector('[name=bday]');
  const cam = f.querySelector('[data-act="pickPic"]');
  return {
    who: f.getAttribute('data-who'),
    nameRo: !!(n && n.readOnly), bdayRo: !!(d && d.readOnly),
    name: n ? n.value : '', bday: d ? d.value : '',
    lock: !!f.querySelector('.prof-lock'),
    camLock: !cam && !!f.querySelector('.prof-cam.lock'),
    note: (f.querySelector('.prof-locknote') || {}).innerText || '',
    oldHint: (f.querySelector('.prof-hint-old') || {}).innerText || '',
    hint: (f.querySelector('.prof-hint:not(.prof-hint-old)') || {}).innerText || '',
    oldNote: [...f.querySelectorAll('.prof-note')].map(e => e.innerText).join('|'),
    save: !!f.querySelector('.prof-save')
  };
}"""


def bd_of(page, who):
    return page.evaluate("(w) => (window.__app.state.couple.birthdays || {})[w]", who)


def server_bd(page):
    return page.evaluate("() => ((window.__stub.settings.find(x => x.key === 'birthdays') || {}).value) || null")


with sync_playwright() as p:
    browser = launch(p)

    # ==================================================================
    # 0. 버전
    # ==================================================================
    c0 = new_ctx(browser)
    p0 = c0.new_page()
    sw = p0.request.get(URL + "sw.js").text()
    app_js = p0.request.get(URL + "app.js").text()
    check("sw.js 캐시 twolog-v68", 'const VERSION = "twolog-v68"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v68", 'var APP_VERSION = "v68"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    p0.close()
    c0.close()

    # ==================================================================
    # 1. 프로필 — 소영 폰
    # ==================================================================
    errs = []
    ctx, page = open_remote(browser, USO, errs, color_scheme="light")
    open_profile(page, "me")
    me = page.evaluate(PROFILE_JS)
    check("소영 탭 — 닉네임 고치기 가능", me and me["nameRo"] is False and me["name"] == "소영", me)
    check("소영 탭 — 생일 고치기 가능", me and me["bdayRo"] is False, me)
    check("소영 탭 — 저장하기 보임 · 잠금 안내 없음", me and me["save"] and not me["lock"] and not me["note"], me)
    check("연도 없는 예전 생일은 안내 한 줄로 보여 줌",
          me and "6월 26일" in me["oldHint"], me["oldHint"] if me else "")
    check("「홈 D-day에는 월·일만 보여요.」 문구 유지",
          me and me["hint"].strip() == "홈 D-day에는 월·일만 보여요.", me["hint"] if me else "")

    # 예전 값 그대로 저장 → 지워지지 않아야
    page.click("#sheet .prof-save")
    page.wait_for_timeout(1400)
    check("연도 없는 예전 생일 — 그냥 저장해도 지워지지 않음",
          bd_of(page, "me") == "6월 26일", bd_of(page, "me"))

    open_profile(page, "you")
    you = page.evaluate(PROFILE_JS)
    check("준영 탭 — 닉네임은 읽기 전용(회색)", you and you["nameRo"] is True and you["name"] == "준영", you)
    check("준영 탭 — 닉네임 칸에 자물쇠", you and you["lock"] is True, you)
    check("준영 탭 — 사진은 카메라 대신 자물쇠", you and you["camLock"] is True, you)
    check("준영 탭 — 잠금 안내 문구",
          you and you["note"].strip() == "준영 폰에서만 사진·닉네임을 바꿀 수 있어요", you["note"] if you else "")
    check("준영 탭 — 생일은 고치기 가능 (잠금 해제)", you and you["bdayRo"] is False, you)
    check("준영 탭 — 저장하기 있음", you and you["save"] is True, you)
    check("옛 「상대 폰에서만 수정 가능」 문구 삭제", you and you["oldNote"].strip() == "", you["oldNote"] if you else "")
    check("준영 탭 — 저장된 생일 안내(연도 없음)", you and "3월 15일" in you["oldHint"], you["oldHint"] if you else "")
    page.screenshot(path=os.path.join(SHOT, "v68-profile-you.png"))

    # 준영 생일 입력 → 저장
    page.fill("#personBday", "1994-03-15")
    page.click("#sheet .prof-save")
    page.wait_for_timeout(1800)
    check("준영 생일이 로컬에 저장", bd_of(page, "you") == "1994-03-15", bd_of(page, "you"))
    check("준영 생일이 서버(settings birthdays)에 저장",
          (server_bd(page) or {}).get("you") == "1994-03-15", server_bd(page))
    check("소영 생일은 그대로", (server_bd(page) or {}).get("me") == "6월 26일", server_bd(page))

    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector("#tabbar .tab", timeout=25000)
    page.wait_for_timeout(2600)
    check("새로고침해도 준영 생일 유지", bd_of(page, "you") == "1994-03-15", bd_of(page, "you"))
    open_profile(page, "you")
    check("다시 열어도 준영 생일 칸에 그 값",
          page.evaluate("() => document.querySelector('#personBday').value") == "1994-03-15",
          page.evaluate("() => document.querySelector('#personBday').value"))
    check("연도를 넣었으니 예전 값 안내는 사라짐",
          page.evaluate("() => !!document.querySelector('.prof-hint-old')") is False)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)

    # 저장 실패 알림
    page.evaluate("() => { window.__STUB_FAIL_WRITE = true; }")
    open_profile(page, "you")
    page.fill("#personBday", "1994-03-16")
    page.click("#sheet .prof-save")
    page.wait_for_timeout(2200)
    toast_txt = page.evaluate("() => (document.querySelector('#toast') || {}).innerText || ''")
    check("저장이 실패하면 실패를 알려 줌 (조용히 넘어가지 않음)",
          "저장하지 못했어요" in toast_txt, toast_txt)
    page.evaluate("() => { window.__STUB_FAIL_WRITE = false; }")
    dbA = page.evaluate("() => JSON.parse(JSON.stringify(window.__stub))")
    ctx.close()

    # 준영 폰 (swap = true) — 소영 폰이 저장한 서버 상태 그대로
    errs_b = []
    ctxB, pageB = open_remote(browser, UJUN, errs_b, db=dbA, color_scheme="light")
    check("준영 폰 — me/you 가 뒤집혀 보임",
          bd_of(pageB, "me") == "1994-03-15" and bd_of(pageB, "you") == "6월 26일",
          pageB.evaluate("() => window.__app.state.couple.birthdays"))
    open_profile(pageB, "me")
    check("준영 폰 — 내 탭 생일칸에 내 생일",
          pageB.evaluate("() => document.querySelector('#personBday').value") == "1994-03-15",
          pageB.evaluate("() => document.querySelector('#personBday').value"))
    pageB.keyboard.press("Escape")
    pageB.wait_for_timeout(400)
    open_profile(pageB, "you")
    check("준영 폰 — 소영 탭도 생일 고치기 가능(잠금은 닉네임·사진만)",
          pageB.evaluate(PROFILE_JS)["bdayRo"] is False)
    pageB.fill("#personBday", "1992-06-26")
    pageB.click("#sheet .prof-save")
    pageB.wait_for_timeout(1600)
    check("준영 폰에서 소영 생일 저장 — 서버 값 뒤집히지 않음",
          (server_bd(pageB) or {}).get("me") == "1992-06-26" and (server_bd(pageB) or {}).get("you") == "1994-03-15",
          server_bd(pageB))
    ctxB.close()

    # ==================================================================
    # 2~5. 로컬 데모 — 노트 · 일정 · 사진첩
    # ==================================================================
    ACC = {"home": "#EFD353", "cal": "#B4D8D4", "diary": "#D2CBE3", "photo": "#F2CFC9"}
    for mode in ("light", "dark"):
        errs2 = []
        ctx2 = new_ctx(browser, color_scheme=mode)
        ctx2.add_init_script("window.__TWOLOG_MODE = 'local';")
        pg = ctx2.new_page()
        watch(pg, errs2)
        stub_route(pg)
        pg.goto(URL + "?demo=1", wait_until="networkidle")
        pg.wait_for_timeout(1300)
        pg.evaluate("(acc) => { window.__app.state.theme.tabAccents = acc; window.__app.rerender(); }", ACC)
        pg.wait_for_timeout(500)
        sfx = "" if mode == "light" else " (다크)"
        # 포인트 색이 화면에 칠해지는 톤: 라이트는 흰 바탕에서 또렷하게 «진하게», 다크는 «밝게»
        want_note = "rgb(115, 112, 124)" if mode == "light" else "rgb(210, 203, 227)"
        want_note_ink = "rgb(255, 255, 255)" if mode == "light" else "rgb(17, 17, 17)"
        want_cal = "rgb(98, 119, 116)" if mode == "light" else "rgb(180, 216, 212)"
        want_cal_ink = "rgb(255, 255, 255)" if mode == "light" else "rgb(17, 17, 17)"

        # 설정 맨 위 버전
        pg.evaluate("() => window.__app.go('set')")
        pg.wait_for_timeout(350)
        ver = pg.evaluate("() => (document.querySelector('#s-set .app-ver') || {}).textContent || ''")
        check("설정 맨 위 「버전 v68」" + sfx, ver.strip() == "버전 v68", ver)

        # ---------- 노트 ----------
        pg.evaluate("() => window.__app.go('diary')")
        pg.wait_for_timeout(650)
        note = pg.evaluate("""() => {
          const segs = document.querySelector('#s-diary .note-segs');
          const chips = [...segs.querySelectorAll('.lchip, .seg-btn')];
          const sr = segs.getBoundingClientRect();
          const last = chips[chips.length - 1].getBoundingClientRect();
          const cs = getComputedStyle(segs);
          const on = document.querySelector('#s-diary .seg-btn.active, #s-diary .lchip.active');
          const card = document.querySelector('#s-diary .ncard.new');
          const normal = document.querySelector('#s-diary .ncard:not(.new)');
          const title = document.querySelector('#s-diary .nc-t');
          const ccs = getComputedStyle(card), ncs = normal ? getComputedStyle(normal) : null;
          return {
            right: Math.round(sr.right), width: window.innerWidth,
            padRight: cs.paddingRight, marginRight: cs.marginRight,
            scrollable: segs.scrollWidth > segs.clientWidth + 2,
            lastRight: Math.round(last.right), lastLeft: Math.round(last.left),
            chipBg: getComputedStyle(on).backgroundColor, chipInk: getComputedStyle(on).color,
            cardBg: ccs.backgroundColor, cardInk: ccs.color, cardShadow: ccs.boxShadow,
            cardW: Math.round(card.getBoundingClientRect().width),
            cardH: Math.round(card.getBoundingClientRect().height),
            cardR: ccs.borderTopLeftRadius,
            apColor: getComputedStyle(card.querySelector('.ap')).color,
            normalW: normal ? Math.round(normal.getBoundingClientRect().width) : null,
            normalH: normal ? Math.round(normal.getBoundingClientRect().height) : null,
            titleAlign: title ? getComputedStyle(title).textAlign : '',
            accent: getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(),
            iconPts: [...document.querySelectorAll('#s-diary .tabbar .tab.active')].length
          };
        }""")
        check("노트 칩 줄이 화면 오른쪽 끝까지" + sfx,
              note["right"] == note["width"] and note["marginRight"] in ("0px", "0"),
              (note["right"], note["width"], note["marginRight"]))
        check("노트 칩 줄 오른쪽 안쪽 여백 20px" + sfx, note["padRight"] == "20px", note["padRight"])
        pg.evaluate("() => { const s = document.querySelector('#s-diary .note-segs'); s.scrollLeft = s.scrollWidth; }")
        pg.wait_for_timeout(400)
        lastv = pg.evaluate("""() => { const segs = document.querySelector('#s-diary .note-segs');
          const chips = [...segs.querySelectorAll('.lchip, .seg-btn')];
          const r = chips[chips.length - 1].getBoundingClientRect();
          return {right: Math.round(r.right), left: Math.round(r.left), w: window.innerWidth,
                  vis: r.right <= window.innerWidth + 0.5 && r.left >= 0}; }""")
        check("끝까지 밀면 마지막 칩이 잘리지 않고 온전히 보임" + sfx,
              lastv["vis"] and lastv["right"] <= lastv["w"] - 10, lastv)
        check("카드 제목 가운데 정렬" + sfx, note["titleAlign"] == "center", note["titleAlign"])
        check("선택 칩 = 노트 포인트 색 · 글씨는 바탕 밝기에 따라 자동" + sfx,
              note["chipBg"] == want_note and note["chipInk"] == want_note_ink,
              (note["chipBg"], note["chipInk"]))
        # rgba(포인트, 14%) 바탕 · 글씨·＋ 는 진한 톤 · 모양(폭/모서리) 그대로
        m = re.match(r"rgba?\(([^)]+)\)", note["cardBg"])
        alpha = float(m.group(1).split(",")[3]) if m and len(m.group(1).split(",")) == 4 else 1.0
        check("「새 리스트」 바탕 = 포인트 색 14% 연한 톤" + sfx, abs(alpha - 0.14) < 0.02, note["cardBg"])
        check("「새 리스트」 ＋·글씨는 진한 톤 (포인트 색)" + sfx,
              note["cardInk"] == note["apColor"] and note["cardInk"] == want_note,
              (note["cardInk"], note["apColor"]))
        check("연한 포인트 색이면 얇은(0.5px) 테두리" + sfx,
              "0.5px" in note["cardShadow"] and "inset" in note["cardShadow"], note["cardShadow"])
        check("「새 리스트」 모양·크기 그대로 (다른 카드와 같은 폭 · 모서리 16px · 높이 96px 이상)" + sfx,
              note["cardW"] == note["normalW"] and note["cardR"] == "16px" and note["cardH"] >= 96,
              (note["cardW"], note["normalW"], note["cardR"], note["cardH"]))
        if mode == "light":
            pg.screenshot(path=os.path.join(SHOT, "v68-note-accent.png"))

        # 다이어리형 카테고리 — 새 다이어리 버튼 색
        pg.evaluate("""() => { const l = window.__app.state.lists.find(x => x.kind === 'memo');
          window.__app.state.ui.seg = 'list:' + l.id; window.__app.rerender(); }""")
        pg.wait_for_timeout(650)
        d41 = pg.evaluate("""() => { const b = document.querySelector('#s-diary .d41-new');
          if (!b) return null; const cs = getComputedStyle(b);
          return {bg: cs.backgroundColor, ink: cs.color, sh: cs.boxShadow,
                  h: Math.round(b.getBoundingClientRect().height)}; }""")
        check("「새 다이어리」 버튼 = 노트 포인트 색 · 글씨는 밝기에 따라" + sfx,
              d41 and d41["bg"] == want_note and d41["ink"] == want_note_ink
              and d41["h"] == 52, d41)
        check("「새 다이어리」도 얇은 테두리" + sfx, d41 and "0.5px" in d41["sh"], d41["sh"] if d41 else "")
        if mode == "light":
            pg.screenshot(path=os.path.join(SHOT, "v68-diary-accent.png"))

        # 삭제 버튼은 빨강 유지
        pg.evaluate("""() => { const l = window.__app.state.lists.find(x => x.kind === 'memo');
          const it = l.items[0];
          document.querySelector('#s-diary .d41-card[data-id="' + it.id + '"]').click(); }""")
        pg.wait_for_timeout(900)
        delc = pg.evaluate("""() => { const b = [...document.querySelectorAll('#sheet .btn-del, #sheet .card-acts .btn-del')][0];
          return b ? getComputedStyle(b).color : ''; }""")
        if delc:
            check("삭제 버튼은 포인트 색과 무관하게 빨강" + sfx,
                  delc in ("rgb(217, 72, 59)", "rgb(255, 107, 94)"), delc)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(400)

        # ---------- 일정 추가 ----------
        pg.evaluate("() => window.__app.go('cal')")
        pg.wait_for_timeout(550)
        pg.evaluate("""() => { const b = document.querySelector('#s-cal [data-act="addEvent"]') || document.querySelector('#s-cal .cal-add');
          if (b) b.click(); }""")
        pg.wait_for_timeout(750)
        ev = pg.evaluate("""() => { const btn = document.querySelector('#sheet .btn-primary');
          const w = document.querySelector('#sheet .wopt.active');
          const ws = [...document.querySelectorAll('#sheet .wopt')].map(x => getComputedStyle(x).borderColor);
          return btn ? {txt: btn.textContent.trim(), bg: getComputedStyle(btn).backgroundColor,
                        ink: getComputedStyle(btn).color,
                        border: getComputedStyle(w).borderColor, shadow: getComputedStyle(w).boxShadow,
                        all: ws} : null; }""")
        check("일정 「추가하기」 = 캘린더 포인트 색" + sfx,
              ev and ev["txt"] == "추가하기" and ev["bg"] == want_cal, ev)
        check("일정 「추가하기」 글씨는 배경 밝기에 따라" + sfx, ev and ev["ink"] == want_cal_ink, ev)
        check("선택한 「함께」 칩 테두리 = 캘린더 포인트 색" + sfx,
              ev and ev["border"] == want_cal and want_cal.replace("rgb", "").strip("()") in ev["shadow"], ev)
        if mode == "light":
            pg.screenshot(path=os.path.join(SHOT, "v68-event-sheet.png"))
        # 홈에서 열어도 캘린더 색
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(350)
        pg.evaluate("() => window.__app.go('home')")
        pg.wait_for_timeout(450)
        pg.evaluate("() => window.__app.state.ui.selDate = window.__app.state.ui.selDate")
        pg.evaluate("""() => { const b = document.querySelector('#s-home [data-act="addEvent"]');
          if (b) b.click(); }""")
        pg.wait_for_timeout(700)
        evh = pg.evaluate("""() => { const btn = document.querySelector('#sheet .btn-primary');
          return btn ? getComputedStyle(btn).backgroundColor : ''; }""")
        if evh:
            check("홈에서 연 일정 시트도 캘린더 포인트 색" + sfx, evh == want_cal, evh)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)

        # ---------- 하단 4탭 — 탭마다 그 포인트 색 ----------
        tabs = {}
        for tname in ("home", "cal", "diary", "photo"):
            pg.evaluate("(t) => window.__app.go(t)", tname)
            pg.wait_for_timeout(420)
            tabs[tname] = pg.evaluate("""() => { const a = document.querySelector('#tabbar .tab.active');
              const ic = a.querySelector('.ic');
              return {tab: a.getAttribute('data-screen'), ic: getComputedStyle(ic).color,
                      lb: getComputedStyle(a.querySelector('.lb')).color,
                      accent: getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()}; }""")
        check("하단 탭 4개의 활성 아이콘·글이 탭마다 그 포인트 색" + sfx,
              [tabs[k]["tab"] for k in tabs] == ["home", "cal", "diary", "photo"]
              and len(set(tabs[k]["ic"] for k in tabs)) == 4
              and all(tabs[k]["ic"] == tabs[k]["lb"] for k in tabs),
              {k: tabs[k]["ic"] for k in tabs})
        # 연한 색(#F2CFC9·#D2CBE3)도 흰 바탕 대비 4.5:1 이상으로 진하게 칠해짐
        def _lum(rgb):
            v = [int(x) / 255 for x in re.findall(r"\d+", rgb)[:3]]
            f = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in v]
            return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]

        if mode == "light":
            ratios = {}
            for k in tabs:
                L = _lum(tabs[k]["ic"])
                ratios[k] = round((1.05) / (L + 0.05), 2)
            check("연한 포인트 색도 흰 바탕에서 4.5:1 이상 (글씨 가시성)" + sfx,
                  all(r >= 4.5 for r in ratios.values()), ratios)

        # ---------- 사진첩 ----------
        pg.evaluate("() => window.__app.go('home')")
        pg.wait_for_timeout(400)
        pg.evaluate("""() => { const S = window.__app.state; const t = S.ui.selDate;
          const add = (d, n) => { for (let i = 0; i < n; i++) S.photos.push({id: 'x' + d + i, date: d, album: '기록 ' + d, art: i, memo: ''}); };
          const base = new Date(t + 'T00:00:00');
          [2, 9, 16, 21, 30, 45, 60, 75, 90].forEach((back) => {
            const d = new Date(base.getTime() - back * 86400000);
            add(d.toISOString().slice(0, 10), 3);
          });
          window.__app.go('photo'); }""")
        pg.wait_for_timeout(1400)
        ph = pg.evaluate("""() => { const scr = document.getElementById('screens'), sec = document.getElementById('s-photo');
          const hdr = sec.querySelector('.hdr'), days = [...sec.querySelectorAll('.pday')];
          const hr = hdr.getBoundingClientRect(), sr = scr.getBoundingClientRect();
          const fit = Number(sec.getAttribute('data-pfit') || 0);
          const first = days[days.length - fit];
          const fr = first.getBoundingClientRect();
          const lastR = days[days.length - 1].getBoundingClientRect();
          const topGap = Math.round(fr.top - hr.bottom);
          const botGap = Math.round(sr.bottom - lastR.bottom);
          const cut = days.filter(d => { const r = d.getBoundingClientRect();
            return r.bottom > hr.bottom + 1 && r.top < fr.top - 1 &&
                   getComputedStyle(d).visibility !== 'hidden'; }).length;
          const shown = days.slice(days.length - fit).map(d => { const r = d.getBoundingClientRect();
            return {top: Math.round(r.top), bottom: Math.round(r.bottom),
                    inside: r.top >= hr.bottom - 1 && r.bottom <= sr.bottom + 1}; });
          return {fit: fit, topGap: topGap, botGap: botGap, cut: cut, shown: shown,
                  days: days.length, hidden: days.filter(d => getComputedStyle(d).visibility === 'hidden').length,
                  scrollTop: Math.round(scr.scrollTop), max: Math.round(scr.scrollHeight - scr.clientHeight)}; }""")
        check("사진첩 진입 — 최근 3일만 온전히" + sfx,
              ph["fit"] == 3 and all(s["inside"] for s in ph["shown"]), ph)
        check("사진첩 진입 — 위·아래 여백이 같은 높이 (±2px)" + sfx,
              abs(ph["topGap"] - ph["botGap"]) <= 2 and ph["topGap"] >= 12, (ph["topGap"], ph["botGap"]))
        check("사진첩 진입 — 위쪽에 잘린 이전 날짜 사진 0개" + sfx, ph["cut"] == 0, ph["cut"])
        check("사진첩 진입 — 이전 날짜는 숨김" + sfx, ph["hidden"] == ph["days"] - ph["fit"], ph["hidden"])
        if mode == "light":
            pg.screenshot(path=os.path.join(SHOT, "v68-photo-entry.png"))

        pg.evaluate("() => { const s = document.getElementById('screens'); s.scrollTop = s.scrollTop - 420; }")
        pg.wait_for_timeout(900)
        sc = pg.evaluate("""() => { const scr = document.getElementById('screens'), sec = document.getElementById('s-photo');
          const hdr = sec.querySelector('.hdr'), hr = hdr.getBoundingClientRect(), sr = scr.getBoundingClientRect();
          const days = [...sec.querySelectorAll('.pday')].map(d => d.getBoundingClientRect());
          const vis = days.filter(r => r.bottom > hr.bottom + 1 && r.top < sr.bottom);
          const gaps = [];
          for (let i = 1; i < vis.length; i++) gaps.push(Math.round(vis[i].top - vis[i - 1].bottom));
          return {hidden: sec.querySelectorAll('.pday.phide').length, n: vis.length,
                  top: vis.length ? Math.round(vis[0].top - hr.bottom) : null,
                  gaps: gaps.filter(g => g > 0), snap: scr.classList.contains('photo-snap')}; }""")
        check("위로 스크롤 — 숨겨 둔 이전 날짜가 풀림" + sfx, sc["hidden"] == 0, sc)
        check("위로 스크롤 — 이전 날짜가 아이콘 줄 아래까지 이어짐" + sfx,
              sc["n"] >= 2 and sc["top"] is not None and sc["top"] <= 40, sc)
        check("위로 스크롤 — 날짜 사이에 빈 틈 없음 (간격 20px)" + sfx,
              all(abs(g - 20) <= 2 for g in sc["gaps"][:4]), sc["gaps"])
        if mode == "light":
            pg.screenshot(path=os.path.join(SHOT, "v68-photo-scrolled.png"))

        # 아이폰 주소창이 바뀌듯 화면 높이가 바뀌어도 — 한 번 꺼낸 이전 날짜는 다시 숨기지 않음
        pg.set_viewport_size({"width": 390, "height": 780})
        pg.wait_for_timeout(700)
        rs = pg.evaluate("() => document.querySelectorAll('#s-photo .pday.phide').length")
        pg.set_viewport_size({"width": 390, "height": 844})
        pg.wait_for_timeout(500)
        check("화면 높이가 바뀌어도 이전 날짜가 다시 숨지 않음" + sfx, rs == 0, rs)

        check("콘솔/페이지 오류 없음" + sfx, len(errs2) == 0, errs2[:4])
        ctx2.close()

    # 사진이 적을 때(3일)도 위·아래 대칭
    ctx3 = new_ctx(browser, color_scheme="light")
    ctx3.add_init_script("window.__TWOLOG_MODE = 'local';")
    p3 = ctx3.new_page()
    e3 = []
    watch(p3, e3)
    stub_route(p3)
    p3.goto(URL + "?demo=1", wait_until="networkidle")
    p3.wait_for_timeout(1200)
    p3.evaluate("() => window.__app.go('photo')")
    p3.wait_for_timeout(1200)
    short = p3.evaluate("""() => { const scr = document.getElementById('screens'), sec = document.getElementById('s-photo');
      const hdr = sec.querySelector('.hdr'), hr = hdr.getBoundingClientRect(), sr = scr.getBoundingClientRect();
      const days = [...sec.querySelectorAll('.pday')];
      if (!days.length) return null;
      return {n: days.length, fit: Number(sec.getAttribute('data-pfit')),
              topGap: Math.round(days[0].getBoundingClientRect().top - hr.bottom),
              botGap: Math.round(sr.bottom - days[days.length-1].getBoundingClientRect().bottom)}; }""")
    check("사진이 3일뿐일 때도 위·아래 여백 대칭",
          short and abs(short["topGap"] - short["botGap"]) <= 2, short)
    check("사진첩 짧은 목록 — 오류 없음", len(e3) == 0, e3[:3])
    ctx3.close()

    check("소영 폰 프로필 테스트 콘솔/페이지 오류 없음", len(errs) == 0, errs[:4])
    check("준영 폰 프로필 테스트 콘솔/페이지 오류 없음", len(errs_b) == 0, errs_b[:4])
    browser.close()

print("")
if fails:
    print("실패 %d건:" % len(fails))
    for f in fails:
        print(" - " + f)
    sys.exit(1)
print("v68 전 항목 PASS")
