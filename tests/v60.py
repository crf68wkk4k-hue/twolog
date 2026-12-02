"""투로그 v60 확인 — 설정 화면 UI 다듬기(기능 그대로, 스타일만).

1) 버전: sw.js 캐시 twolog-v60 · APP_VERSION v60 · 설정 맨 위 「버전 v60」 · 예전 v59 문자열 없음
2) 이모지 → 얇은 라인 아이콘
   · 설정 화면 메뉴 줄(.menu-row)마다 .mi 안에 <svg> (stroke-width 1.7 · stroke=currentColor)
   · 설정 화면에 🔒 🎨 🔔 📄 이모지가 더 이상 없음 (커플 카드 가운데 🤎 하트는 그대로)
   · 「잠금 · 보관」 시트의 두 줄도 같은 선 아이콘
3) iOS 설정 스타일 그룹 카드
   · 카드(.set-group)는 둥근 모서리 14px · 좌우 20px · 1px 테두리
   · 한 카드 안의 줄 사이는 얇은 1px 실선(var(--line)) — 계정 관리 카드로 확인
   · 섹션 이름: 계정 및 커플 연결 · 잠금 · 보관 · 꾸미기 · 알림 설정 · 계정 관리 · 앱 정보
4) 커플 카드
   · 이메일은 앞 3글자만 — 5_clock@naver.com → 5_c***@naver.com (전체 주소는 안 보임)
   · 상대 사진 안내(「사진은 ○○ 폰에서」 자리)는 13px 회색 캡션(.cc-sub.cc-cap)
5) 화면 잠금 = 토글 스위치
   · 「잠금 · 보관」 시트의 화면 잠금 줄은 › 대신 .tgl 스위치 (role=switch · aria-checked)
   · 끈 상태에서 누르면 기존 4자리 비밀번호 설정 시트가 열림
   · 1234 두 번 적고 저장하면 시트가 「잠금 · 보관」으로 돌아오고 스위치가 켜짐(on · aria-checked=true)
   · 켜진 상태에서 누르면 확인을 받고 꺼짐 — 저장값(on:false)과 화면이 함께 바뀜
6) 맨 아래 「계정 관리」·「앱 정보」
   · 로그아웃(기존 logout 동작) · 커플 연결 해제(빨간 글씨 var(--danger))
   · 커플 연결 해제를 누르면 확인 시트 — 취소하면 그대로, 확인하면 해제되고 그 줄이 사라짐
   · 앱 정보: 버전 v60 · 문의하기를 누르면 문의 시트(내용 적고 복사하기)가 열려 빈 클릭이 아님
7) 다크 모드 · 콘솔/페이지 오류 0건
   · 스크린샷 set-v60-top.png / set-v60-bottom.png / set-v60-lock-sheet.png (+ dark)

    python3 tests/v60.py            # 스크린샷은 downloads/twolog-screens/ 에 저장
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
                device_scale_factor=2, permissions=["clipboard-read", "clipboard-write"])
    args.update(kw)
    return browser.new_context(**args)


def stub_route(page):
    page.route(ESM, lambda route: route.fulfill(status=200, content_type="application/javascript", body=STUB))


def watch(page, bucket):
    page.on("pageerror", lambda e: bucket.append("pageerror: " + str(e)))
    page.on("console", lambda m: bucket.append("console: " + m.text) if m.type == "error" else None)


def tab(page, idx, wait=700):
    if idx == 4:
        # v61: 설정은 하단 탭이 아니라 홈 오른쪽 위 프로필 — 화면 이동으로 연다
        page.evaluate("() => window.__app.go('set')")
        page.wait_for_timeout(wait)
        return
    page.locator("#tabbar .tab").nth(idx).click()
    page.wait_for_timeout(wait)


def open_set(page):
    # v61: 설정은 하단 탭이 아니라 홈 오른쪽 위 프로필 아이콘
    page.evaluate("() => window.__app.go('set')")
    page.wait_for_timeout(700)


SET_STATE = """() => {
  const set = document.getElementById('s-set');
  const cs = e => getComputedStyle(e);
  const groups = [...set.querySelectorAll('.set-group')];
  const rows = [...set.querySelectorAll('.menu-row')].map(r => {
    const mi = r.querySelector('.mi');
    const svg = mi ? mi.querySelector('svg') : null;
    const mt = r.querySelector('.mt');
    const tgl = r.querySelector('.tgl');
    return {
      act: r.getAttribute('data-act') || '',
      tag: r.tagName,
      title: mt ? mt.textContent : '',
      sub: (r.querySelector('.ms') || {}).textContent || '',
      miText: mi ? mi.textContent.trim() : '',
      hasSvg: !!svg,
      svgStroke: svg ? svg.getAttribute('stroke') : '',
      svgW: svg ? svg.getAttribute('stroke-width') : '',
      borderTop: cs(r).borderTopWidth + ' ' + cs(r).borderTopColor,
      titleColor: mt ? cs(mt).color : '',
      miColor: mi ? cs(mi).color : '',
      right: r.querySelector('.mc') ? 'chevron' : (tgl ? 'toggle' : (r.querySelector('.val') ? 'value' : ''))
    };
  });
  const cap = set.querySelector('.cc-sub.cc-cap');
  return {
    groups: groups.map(g => ({
      cls: g.className,
      radius: cs(g).borderTopLeftRadius,
      ml: cs(g).marginLeft, mr: cs(g).marginRight,
      border: cs(g).borderTopWidth + ' ' + cs(g).borderTopColor,
      rows: g.querySelectorAll('.menu-row').length
    })),
    rows: rows,
    sections: [...set.querySelectorAll('.sec h2')].map(h => h.textContent),
    more: [...set.querySelectorAll('.sec .more')].map(m => m.textContent),
    text: set.innerText,
    ccSub: (set.querySelector('.cc-side .cc-sub') || {}).textContent || '',
    ccCap: cap ? { txt: cap.textContent, fs: cs(cap).fontSize, color: cs(cap).color, fw: cs(cap).fontWeight } : null,
    heart: !!set.querySelector('.cc-heart'),
    linked: (set.querySelector('.couple-card') || { getAttribute: () => null }).getAttribute('data-linked'),
    ver: (set.querySelector('.app-ver') || {}).textContent || '',
    val: (set.querySelector('.menu-row .val') || {}).textContent || '',
    h1: (set.querySelector('.hdr h1') || {}).textContent || ''
  };
}"""

SHEET_STATE = """() => {
  const sh = document.getElementById('sheet');
  const wrap = document.getElementById('sheetWrap');
  const row = sh.querySelector('.lock-row');
  const tgl = sh.querySelector('.lock-row .tgl');
  const cs = e => getComputedStyle(e);
  return {
    open: wrap.classList.contains('open'),
    head: (sh.querySelector('.sheet-hd h2') || {}).textContent || '',
    text: sh.innerText,
    lockRow: !!row,
    role: row ? row.getAttribute('role') : '',
    checked: row ? row.getAttribute('aria-checked') : '',
    toggle: !!tgl,
    toggleOn: tgl ? tgl.classList.contains('on') : null,
    toggleRadius: tgl ? cs(tgl).borderTopLeftRadius : '',
    chevron: row ? !!row.querySelector('.mc') : null,
    icons: [...sh.querySelectorAll('.set-group .mi svg')].length,
    groups: sh.querySelectorAll('.set-group').length,
    radius: sh.querySelector('.set-group') ? cs(sh.querySelector('.set-group')).borderTopLeftRadius : '',
    pdf: !!sh.querySelector('[data-act="exportSheet"]')
  };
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
    check("sw.js 캐시 버전 twolog-v61", 'const VERSION = "twolog-v61"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v61", 'var APP_VERSION = "v61"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("예전 v59 문자열이 남아 있지 않음",
          "twolog-v59" not in sw and 'APP_VERSION = "v59"' not in app_js)

    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(1000)
    # 이메일 마스킹 확인용 — 로그인한 계정처럼 내 이메일을 넣어 둡니다
    page.evaluate("() => { window.__app.state.auth.email = '5_clock@naver.com'; window.__app.rerender(); }")
    page.wait_for_timeout(400)
    open_set(page)

    st = page.evaluate(SET_STATE)
    check("설정 맨 위에 「버전 v60」", st["ver"].strip() == "버전 v61", st["ver"])
    check("화면 제목은 「설정」", st["h1"] == "설정", st["h1"])

    # ==================================================================
    # 2. 섹션 구조 — iOS 설정식 그룹 카드
    # ==================================================================
    check("섹션 이름 — 계정 및 커플 연결 · 잠금 · 보관 · 꾸미기 · 알림 설정 · 계정 관리 · 앱 정보",
          st["sections"] == ["계정 및 커플 연결", "잠금 · 보관", "꾸미기", "알림 설정", "계정 관리", "앱 정보"],
          st["sections"])
    check("둥근 그룹 카드(.set-group)가 7장 (화면 모드 카드 포함)", len(st["groups"]) == 7, [g["cls"] for g in st["groups"]])
    check("카드 모서리가 둥글다 (border-radius 14px)",
          all(g["radius"] == "14px" for g in st["groups"]), [g["radius"] for g in st["groups"]])
    check("카드는 화면 좌우 20px 안쪽", all(g["ml"] == "20px" and g["mr"] == "20px" for g in st["groups"]),
          [(g["ml"], g["mr"]) for g in st["groups"]])
    check("카드 테두리는 얇은 1px", all(g["border"].startswith("1px") for g in st["groups"]),
          [g["border"] for g in st["groups"]])
    check("계정 관리 카드 한 장에 두 줄 (로그아웃 · 커플 연결 해제)",
          [g["rows"] for g in st["groups"]][5] == 2,
          [g["rows"] for g in st["groups"]])
    acc_rows = [r for r in st["rows"] if r["act"] in ("logout", "unlink")]
    check("앱 정보 카드 한 장에 버전 · 문의하기 두 줄",
          [g["rows"] for g in st["groups"]][6] == 2, [g["rows"] for g in st["groups"]])
    check("한 카드 안의 줄 사이는 얇은 1px 실선 구분선(var(--line) = 238,238,239)",
          len(acc_rows) == 2 and acc_rows[1]["borderTop"] == "1px rgb(238, 238, 239)",
          [(r["act"], r["borderTop"]) for r in acc_rows])
    check("첫 줄에는 위쪽 구분선이 없음", acc_rows[0]["borderTop"].startswith("0px"), acc_rows[0]["borderTop"])

    # ==================================================================
    # 3. 이모지 → 얇은 라인 아이콘
    # ==================================================================
    check("설정 메뉴 줄마다 .mi 안에 SVG 아이콘이 있음",
          all(r["hasSvg"] for r in st["rows"]), [(r["act"], r["hasSvg"]) for r in st["rows"]])
    check("아이콘은 얇은 선(1.7px · currentColor)",
          all(r["svgW"] == "1.7" and r["svgStroke"] == "currentColor" for r in st["rows"]),
          [(r["act"], r["svgW"], r["svgStroke"]) for r in st["rows"]])
    check("아이콘 자리에 이모지 글자가 남아 있지 않음",
          all(r["miText"] == "" for r in st["rows"]), [(r["act"], r["miText"]) for r in st["rows"]])
    check("설정 화면에 🔒 🎨 🔔 📄 이모지가 없음",
          not any(e in st["text"] for e in ["🔒", "🎨", "🔔", "📄"]),
          [e for e in ["🔒", "🎨", "🔔", "📄"] if e in st["text"]])
    check("커플 카드 가운데 하트(🤎)는 그대로", st["heart"] is True)
    acts = [r["act"] for r in st["rows"]]
    check("메뉴 줄 차례 — 프로필·기념일 / 잠금·보관 / 테마 / 알림 / 로그아웃 / 연결 해제 / 문의하기(+버전 줄)",
          acts == ["openDday", "lockArchiveSheet", "openThemeManager", "openNotifSheet",
                   "logout", "unlink", "", "inquirySheet"], acts)

    # ==================================================================
    # 4. 커플 카드 — 이메일 마스킹 · 회색 캡션
    # ==================================================================
    check("이메일은 앞 3글자만 (5_c***@naver.com)", st["ccSub"] == "5_c***@naver.com", st["ccSub"])
    check("전체 이메일(5_clock@naver.com)은 화면에 보이지 않음", "5_clock" not in st["text"])
    check("상대 사진 안내 자리는 13px 회색 캡션(.cc-sub.cc-cap)",
          st["ccCap"] is not None and st["ccCap"]["fs"] == "13px"
          and st["ccCap"]["color"] == "rgb(138, 138, 142)" and st["ccCap"]["fw"] == "400",
          st["ccCap"])
    page.wait_for_timeout(1700)      # 안내(toast)가 사라진 뒤에 찍어요
    page.screenshot(path=os.path.join(SHOT, "set-v60-top.png"))

    # ==================================================================
    # 5. 화면 잠금 토글 스위치 — 끄기 → 켜기 → 끄기
    # ==================================================================
    page.locator('#s-set [data-act="lockArchiveSheet"]').click()
    page.wait_for_timeout(650)
    la = page.evaluate(SHEET_STATE)
    check("「잠금 · 보관」 시트가 둥근 카드 한 장에 두 줄",
          la["open"] is True and la["head"] == "잠금 · 보관" and la["groups"] == 1
          and la["radius"] == "14px" and la["pdf"] is True, la)
    check("시트 안 두 줄도 선 아이콘(2개)", la["icons"] == 2, la["icons"])
    check("화면 잠금은 › 대신 토글 스위치 (role=switch · aria-checked=false · .tgl)",
          la["lockRow"] is True and la["role"] == "switch" and la["checked"] == "false"
          and la["toggle"] is True and la["toggleOn"] is False and la["chevron"] is False, la)
    check("스위치는 둥근 모양(pill)", la["toggleRadius"].startswith("999px"), la["toggleRadius"])

    # 끈 상태에서 누르면 → 기존 4자리 비밀번호 설정 시트
    page.locator("#sheet .lock-row").click()
    page.wait_for_timeout(650)
    lk = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      return { head: (sh.querySelector('.sheet-hd h2') || {}).textContent || '',
               text: sh.innerText,
               pin: !!sh.querySelector('#lockForm input[name="pin"]'),
               pin2: !!sh.querySelector('#lockForm input[name="pin2"]'),
               boxes: sh.querySelectorAll('#pinFlow .pin-box').length };
    }""")
    check("스위치를 켜면 4칸 PIN 시트가 열림 (입력칸 2개 → 4칸)",
          lk["head"] == "화면 잠금" and lk["boxes"] == 4 and lk["pin"] is False and lk["pin2"] is False, lk)
    for k in "1234":
        page.locator('#sheet [data-act="pinKey"][data-k="%s"]' % k).click()
        page.wait_for_timeout(80)
    for k in "1234":
        page.locator('#sheet [data-act="pinKey"][data-k="%s"]' % k).click()
        page.wait_for_timeout(80)
    page.wait_for_timeout(800)
    on = page.evaluate(SHEET_STATE)
    saved = page.evaluate("() => localStorage.getItem('twolog:v1:lock')")
    check("비밀번호를 정하면 잠금 · 보관 시트로 돌아오고 스위치가 켜짐",
          on["open"] is True and on["head"] == "잠금 · 보관" and on["toggleOn"] is True
          and on["checked"] == "true", on)
    check("이 기기에만 잠금이 저장됨 (on:true · pin 1234)",
          saved is not None and '"on":true' in saved.replace(" ", "") and "1234" in saved, saved)
    page.wait_for_timeout(1700)      # 안내(toast)가 사라진 뒤에 찍어요
    page.screenshot(path=os.path.join(SHOT, "set-v60-lock-sheet.png"))

    # 켜진 상태에서 누르면 → 확인 후 끄기
    page.locator("#sheet .lock-row").click()
    page.wait_for_timeout(650)
    cf = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      return { head: (sh.querySelector('.sheet-hd h2') || {}).textContent || '', text: sh.innerText };
    }""")
    check("켜진 스위치를 누르면 끄기 확인 창이 뜸", cf["head"] == "화면 잠금 끄기" and "비밀번호" in cf["text"], cf)
    page.click('#sheet form button[type="submit"]')
    page.wait_for_timeout(700)
    off = page.evaluate("""() => ({ lock: localStorage.getItem('twolog:v1:lock'),
                                  hidden: document.getElementById('lockScreen').hidden })""")
    st2 = page.evaluate(SET_STATE)
    check("확인하면 잠금이 꺼지고 화면에도 반영됨 (저장 on:false · 잠금 화면 없음)",
          off["lock"] is not None and '"on":false' in off["lock"].replace(" ", "") and off["hidden"] is True, off)
    check("설정 카드 설명도 「화면 잠금 · 기록 PDF 보내기」로 돌아감",
          any(r["act"] == "lockArchiveSheet" and r["sub"] == "화면 잠금 · 기록 PDF 보내기" for r in st2["rows"]),
          [r for r in st2["rows"] if r["act"] == "lockArchiveSheet"])

    # ==================================================================
    # 6. 앱 정보 — 버전 · 문의하기
    # ==================================================================
    page.evaluate("() => { document.getElementById('screens').scrollTop = 99999; }")
    page.wait_for_timeout(1900)      # 안내(toast)·스크롤이 끝난 뒤에 찍어요
    check("앱 정보 줄에 버전 v60", st2["val"] == "v61", st2["val"])
    page.screenshot(path=os.path.join(SHOT, "set-v60-bottom.png"))

    page.locator('#s-set [data-act="inquirySheet"]').click()
    page.wait_for_timeout(650)
    iq = page.evaluate("""() => {
      const sh = document.getElementById('sheet');
      return { open: document.getElementById('sheetWrap').classList.contains('open'),
               head: (sh.querySelector('.sheet-hd h2') || {}).textContent || '',
               ta: !!sh.querySelector('#inquiryForm textarea[name="body"]'),
               btn: !!sh.querySelector('#inquiryForm button[type="submit"]'),
               text: sh.innerText };
    }""")
    check("문의하기를 누르면 문의 시트가 열림 (빈 클릭 아님)",
          iq["open"] is True and iq["head"] == "문의하기" and iq["ta"] and iq["btn"], iq)
    page.click('#inquiryForm button[type="submit"]')
    page.wait_for_timeout(400)
    t0 = page.evaluate("() => document.getElementById('toast').textContent")
    check("내용 없이 누르면 안내가 뜸", t0 == "문의할 내용을 적어 주세요", t0)
    page.fill('#inquiryForm textarea[name="body"]', "설정 화면 아주 깔끔해요")
    page.click('#inquiryForm button[type="submit"]')
    page.wait_for_timeout(600)
    t1 = page.evaluate("() => document.getElementById('toast').textContent")
    clip = page.evaluate("() => navigator.clipboard.readText()")
    check("적은 내용을 복사하면 앱 버전과 함께 복사됨",
          t1 == "문의 내용을 복사했어요" and "설정 화면 아주 깔끔해요" in clip and "v61" in clip,
          (t1, clip[:60]))
    page.locator("#sheet [data-close]").first.click()
    page.wait_for_timeout(400)

    # ==================================================================
    # 7. 다크 모드 · 오류
    # ==================================================================
    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'dark'); }")
    page.wait_for_timeout(500)
    dk = page.evaluate(SET_STATE)
    check("다크 모드에서도 둥근 카드·선 아이콘 그대로",
          all(g["radius"] == "14px" for g in dk["groups"]) and all(r["hasSvg"] for r in dk["rows"]),
          [g["radius"] for g in dk["groups"]])
    page.evaluate("() => { document.getElementById('screens').scrollTop = 0; }")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOT, "set-v60-top-dark.png"))
    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'light'); }")
    page.wait_for_timeout(300)
    check("콘솔/페이지 오류 0건", not errs, errs[:4])
    ctx.close()

    # ==================================================================
    # 8. 계정 관리 — 로그아웃 · 커플 연결 해제(빨간 글씨 · 확인 창)
    # ==================================================================
    ctx2 = new_ctx(browser)
    ctx2.add_init_script("window.__TWOLOG_MODE = 'local';")
    page2 = ctx2.new_page()
    errs2 = []
    watch(page2, errs2)
    stub_route(page2)
    page2.goto(URL + "?demo=1", wait_until="networkidle")
    page2.wait_for_timeout(1000)
    open_set(page2)

    g2 = page2.evaluate(SET_STATE)
    unl = [r for r in g2["rows"] if r["act"] == "unlink"][0]
    check("커플 연결 해제는 빨간 글씨 (#D9483B = 217,72,59)",
          unl["titleColor"] == "rgb(217, 72, 59)" and unl["title"] == "커플 연결 해제", unl)
    check("같은 카드의 로그아웃은 검정 글씨 그대로",
          [r for r in g2["rows"] if r["act"] == "logout"][0]["titleColor"] == "rgb(17, 17, 17)",
          [r for r in g2["rows"] if r["act"] == "logout"][0]["titleColor"])

    # 로그아웃 줄 → 기존 로그아웃 확인 시트
    page2.locator('#s-set [data-act="logout"]').click()
    page2.wait_for_timeout(600)
    lo = page2.evaluate("() => ({ head: (document.querySelector('#sheet .sheet-hd h2')||{}).textContent||'', text: document.getElementById('sheet').innerText })")
    check("로그아웃 줄을 누르면 기존 로그아웃 확인 시트", lo["head"] == "로그아웃" and "기록은 지워지지" in lo["text"], lo)
    page2.locator("#sheet [data-close]").first.click()
    page2.wait_for_timeout(400)

    # 커플 연결 해제 → 확인 창 → 취소
    page2.locator('#s-set [data-act="unlink"]').click()
    page2.wait_for_timeout(650)
    uc = page2.evaluate("""() => {
      const sh = document.getElementById('sheet');
      return { open: document.getElementById('sheetWrap').classList.contains('open'),
               head: (sh.querySelector('.sheet-hd h2') || {}).textContent || '',
               btn: (sh.querySelector('form button[type="submit"]') || {}).textContent || '',
               text: sh.innerText };
    }""")
    check("커플 연결 해제를 누르면 확인 창이 뜬다",
          uc["open"] is True and uc["head"] == "커플 연결 해제" and uc["btn"] == "연결 해제"
          and "기록은 지워지지" in uc["text"], uc)
    page2.locator("#sheet [data-close]").first.click()
    page2.wait_for_timeout(400)
    still = page2.evaluate(SET_STATE)
    check("취소하면 그대로 연결돼 있음", still["linked"] == "1" and still["more"][0] == "연결됨",
          (still["linked"], still["more"]))

    page2.locator('#s-set [data-act="unlink"]').click()
    page2.wait_for_timeout(600)
    page2.click('#sheet form button[type="submit"]')
    page2.wait_for_timeout(900)
    gone = page2.evaluate(SET_STATE)
    check("확인하면 연결이 해제됨 (미연결 · 가운데가 연결하기)",
          gone["linked"] == "0" and gone["more"][0] == "미연결"
          and gone["text"].count("연결하기") >= 1, (gone["linked"], gone["more"]))
    check("해제한 뒤에는 「커플 연결 해제」 줄이 사라짐",
          not any(r["act"] == "unlink" for r in gone["rows"]), [r["act"] for r in gone["rows"]])
    check("로그아웃 줄은 그대로 남음", any(r["act"] == "logout" for r in gone["rows"]))
    check("해제 뒤 콘솔/페이지 오류 0건", not errs2, errs2[:4])
    ctx2.close()

    browser.close()

print()
if fails:
    print("FAILED %d — %s" % (len(fails), fails))
    raise SystemExit(1)
print("ALL PASS — v60 (v61 기준 갱신)")
