"""투로그 v70 확인 — 사진 검색 전면 개편 (상단 검색창 · 최근 검색 칩 · 3열 사진 결과)

    python3 tests/v70.py

1) 버전 — sw.js «twolog-v70» · app.js APP_VERSION "v70" · 설정 맨 위 「버전 v70」
2) 진입 — 사진첩 아이콘 줄(🔍 📅 +)에서 돋보기를 누르면 그 줄이 «상단 검색창»으로
   · input#photoSearchBarInput 이 생기고 바로 포커스 (모바일 키보드)
   · 연한 회색 바탕(--surface-2) · 왼쪽 돋보기 아이콘 · 오른쪽 「취소」
3) 입력 전 — 「최근 검색」 라벨 + 검색어 칩 (localStorage twolog_photo_recents)
   · 최근 검색이 없으면 영역 자체가 없음
   · 칩을 누르면 그 단어가 검색창에 채워지고 바로 결과
4) 입력 중 — 검색 버튼 없이 글자를 치는 동안 3열 정사각 사진 결과가 바로
   · 머리글은 「날짜 · 기록 이름」, 사진은 사진첩과 «똑같이» 정사각 · 각진 모서리 · 3px 간격
   · 3장을 넘는 날은 마지막 칸에 「+N」(기존과 동일)
   · 기록 이름(album)·장소(place)·제목(title) 모두 검색됨
5) 결과 없음 — 「검색 결과가 없어요」 한 줄 (가운데 정렬 · --sub)
6) 색 — 칩 바탕 = 사진첩 탭 포인트 색 · 글씨는 밝기에 따라 검정/흰색 자동
   · 입력 포커스 테두리도 사진첩 포인트 색 · 포인트 색을 바꾸면 칩도 바로 바뀜
7) 기존 팝업 정리 — #sheet 안의 「사진 검색」 시트·photoSearchIn·텍스트 줄 결과가 사라짐
8) 취소 — 원래 아이콘 줄과 사진첩 목록으로 복귀 · 결과를 본 검색어는 최근 검색에 저장
9) 다크 모드 — 같은 규칙 (바탕·글씨 대비·칩 색)
10) 콘솔/페이지 오류 0건

스크린샷 → downloads/twolog-screens/ (v70-photo-search-idle.png · v70-photo-search-results.png)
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


def stub_route(page):
    page.route(ESM, lambda route: route.fulfill(status=200,
                                                content_type="application/javascript", body=STUB))


ACC = {"home": "#EFD353", "cal": "#B4D8D4", "diary": "#D2CBE3", "photo": "#F2CFC9"}
# app.js tabPaint("photo") — 라이트: 흰 바탕에서 진하게 / 다크: 밝게, 글씨는 밝기에 따라 자동
WANT = {
    "light": {"chip": "rgb(132, 114, 110)", "ink": "rgb(255, 255, 255)",
              "bar": "rgb(244, 244, 245)"},
    "dark": {"chip": "rgb(242, 207, 201)", "ink": "rgb(17, 17, 17)",
             "bar": "rgb(42, 42, 44)"},
}
SEED_RECENTS = ["성수", "북한산", "강릉"]

SEARCH_JS = """() => {
  const sec = document.querySelector('#s-photo');
  const bar = sec.querySelector('.psb');
  const inp = document.getElementById('photoSearchBarInput');
  const cancel = sec.querySelector('.psb-cancel');
  const ic = sec.querySelector('.psb-ic');
  const bcs = bar ? getComputedStyle(bar) : null;
  const head = sec.querySelector('.hdr');
  return {
    hasInput: !!inp,
    inputValue: inp ? inp.value : null,
    placeholder: inp ? inp.getAttribute('placeholder') : null,
    focused: !!inp && document.activeElement === inp,
    iconSvg: !!ic && !!ic.querySelector('svg'),
    cancelText: cancel ? cancel.textContent.trim() : null,
    barBg: bcs ? bcs.backgroundColor : null,
    barRadius: bcs ? bcs.borderTopLeftRadius : null,
    barBorder: bcs ? bcs.borderTopColor : null,
    pointVar: head ? getComputedStyle(head).getPropertyValue('--psrch').trim() : '',
    icons: sec.querySelectorAll('.hdr-acts .round-btn').length,
    oldSheet: !!document.querySelector('#sheet #photoSearchIn'),
    oldRows: sec.querySelectorAll('.sres').length
  };
}"""

RECENTS_JS = """() => {
  const box = document.getElementById('photoSearchRecents');
  if (!box) return { on: false, n: 0, items: [] };
  const chips = [...box.querySelectorAll('.psrch-chip')];
  return {
    on: true, n: chips.length,
    label: (box.querySelector('.psrch-label') || {}).textContent || '',
    items: chips.map(c => ({
      q: c.getAttribute('data-q'), text: c.textContent.trim(),
      bg: getComputedStyle(c).backgroundColor, ink: getComputedStyle(c).color,
      radius: getComputedStyle(c).borderTopLeftRadius, h: Math.round(c.getBoundingClientRect().height)
    }))
  };
}"""

RESULTS_JS = """() => {
  const sec = document.querySelector('#s-photo');
  const days = [...sec.querySelectorAll('.psrch-days .pday')];
  const first = days[0];
  const grid = first ? first.querySelector('.polas') : null;
  const pics = first ? [...first.querySelectorAll('.pola .pola-pic')] : [];
  const more = first ? first.querySelector('.pola-more') : null;
  const gcs = grid ? getComputedStyle(grid) : null;
  const p0 = pics[0] ? pics[0].getBoundingClientRect() : null;
  const empty = sec.querySelector('.psrch-empty');
  return {
    nDays: days.length,
    heads: days.map(d => (d.querySelector('.pday-hd') || {}).textContent || ''),
    cols: gcs ? gcs.gridTemplateColumns : null,
    gap: gcs ? gcs.gap : null,
    pad: gcs ? gcs.paddingLeft : null,
    pics: pics.length,
    picRadius: pics[0] ? getComputedStyle(pics[0]).borderTopLeftRadius : null,
    square: p0 ? Math.abs(p0.width - p0.height) <= 1 : null,
    picW: p0 ? Math.round(p0.width) : null,
    more: more ? more.textContent.trim() : null,
    moreBg: more ? getComputedStyle(more).backgroundColor : null,
    empty: empty ? empty.textContent.trim() : null,
    emptyColor: empty ? getComputedStyle(empty).color : null,
    emptyAlign: empty ? getComputedStyle(empty).textAlign : null,
    bodyPadBottom: getComputedStyle(sec.querySelector('.pbody')).paddingBottom
  };
}"""


def search(pg):
    return pg.evaluate(SEARCH_JS)


def recents(pg):
    return pg.evaluate(RECENTS_JS)


def results(pg):
    return pg.evaluate(RESULTS_JS)


def open_photo(pg):
    pg.evaluate("() => window.__app.go('photo')")
    pg.wait_for_timeout(800)


def type_q(pg, q):
    pg.fill("#photoSearchBarInput", "")
    pg.wait_for_timeout(120)
    pg.fill("#photoSearchBarInput", q)
    pg.wait_for_timeout(350)


with sync_playwright() as p:
    browser = launch(p)

    # ==================================================================
    # 0. 버전
    # ==================================================================
    c0 = new_ctx(browser)
    p0 = c0.new_page()
    sw = p0.request.get(URL + "sw.js").text()
    app_js = p0.request.get(URL + "app.js").text()
    check("sw.js 캐시 twolog-v70", 'const VERSION = "twolog-v70"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v70", 'var APP_VERSION = "v70"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("옛 사진 검색 시트 코드가 남아 있지 않음",
          "formPhotoSearch" not in app_js and "photoSearchIn" not in app_js
          and "#photoSearchOut" not in app_js)
    p0.close()
    c0.close()

    # ==================================================================
    # 1~8. 라이트 · 다크 — 로컬 데모
    # ==================================================================
    for mode in ("light", "dark"):
        w = WANT[mode]
        sfx = "" if mode == "light" else " (다크)"
        errs = []
        ctx = new_ctx(browser, color_scheme=mode)
        ctx.add_init_script("window.__TWOLOG_MODE = 'local';")
        pg = ctx.new_page()
        watch(pg, errs)
        stub_route(pg)
        pg.goto(URL + "?demo=1", wait_until="networkidle")
        pg.wait_for_timeout(1300)
        pg.evaluate("(m) => window.__app.setMode(m)", mode)
        pg.wait_for_timeout(300)
        pg.evaluate("(acc) => { window.__app.state.theme.tabAccents = acc; window.__app.rerender(); }", ACC)
        pg.wait_for_timeout(450)

        # 설정 맨 위 버전
        pg.evaluate("() => window.__app.go('set')")
        pg.wait_for_timeout(400)
        ver = pg.evaluate("() => (document.querySelector('#s-set .app-ver') || {}).textContent || ''")
        check("설정 맨 위 「버전 v70」" + sfx, ver.strip() == "버전 v70", ver)

        open_photo(pg)
        before = search(pg)
        check("사진첩 아이콘 줄 3개 (🔍 📅 +)" + sfx, before["icons"] == 3, before["icons"])
        check("처음엔 검색창이 아니라 아이콘 줄" + sfx, not before["hasInput"])

        # ---------- 2. 들어가기 ----------
        pg.locator('#s-photo [data-act="photoSearch"]').click()
        pg.wait_for_timeout(500)
        s = search(pg)
        check("돋보기를 누르면 상단 검색창으로 바뀜" + sfx, s["hasInput"], s)
        check("검색창에 바로 포커스 (모바일 키보드)" + sfx, s["focused"], s)
        check("검색창 왼쪽에 돋보기 아이콘" + sfx, s["iconSvg"])
        check("오른쪽에 「취소」 글씨" + sfx, s["cancelText"] == "취소", s["cancelText"])
        check("placeholder 「기록 이름·장소로 검색」" + sfx,
              s["placeholder"] == "기록 이름·장소로 검색", s["placeholder"])
        check("검색창은 연한 회색 바탕(--surface-2)" + sfx, s["barBg"] == w["bar"], s["barBg"])
        check("검색창 모서리 라운딩(10px)" + sfx, s["barRadius"] == "10px", s["barRadius"])
        check("아이콘 줄은 사라짐 (검색창만)" + sfx, s["icons"] == 0, s["icons"])
        check("옛 「사진 검색」 팝업 시트는 열리지 않음" + sfx, not s["oldSheet"])
        check("옛 텍스트 줄 결과(.sres) 없음" + sfx, s["oldRows"] == 0, s["oldRows"])
        check("입력 포커스 테두리 = 사진첩 포인트 색" + sfx, s["barBorder"] == w["chip"], s["barBorder"])
        check("사진첩 포인트 색(--psrch) = 사진첩 탭 색" + sfx,
              s["pointVar"].upper() == ("#84726E" if mode == "light" else "#F2CFC9"), s["pointVar"])

        # ---------- 3. 최근 검색이 없을 때 — 영역 숨김 ----------
        r0 = recents(pg)
        check("최근 검색이 없으면 「최근 검색」 영역 자체가 없음" + sfx, not r0["on"], r0)

        # 최근 검색어를 심고 다시 열기
        pg.evaluate("(list) => localStorage.setItem('twolog_photo_recents', JSON.stringify(list))",
                    SEED_RECENTS)
        pg.locator('#s-photo [data-act="closePhotoSearch"]').click()
        pg.wait_for_timeout(500)
        back = search(pg)
        check("「취소」를 누르면 원래 아이콘 줄 3개로 복귀" + sfx, back["icons"] == 3, back["icons"])

        pg.locator('#s-photo [data-act="photoSearch"]').click()
        pg.wait_for_timeout(500)
        r = recents(pg)
        check("「최근 검색」 라벨 + 칩 3개" + sfx,
              r["on"] and r["n"] == 3 and r["label"].strip() == "최근 검색", r)
        check("최근 검색은 최신순 (성수 · 북한산 · 강릉)" + sfx,
              [x["text"] for x in r["items"]] == SEED_RECENTS, [x["text"] for x in r["items"]])
        check("칩 바탕 = 사진첩 탭 포인트 색" + sfx,
              all(x["bg"] == w["chip"] for x in r["items"]), [x["bg"] for x in r["items"]])
        check("칩 글씨는 밝기에 따라 검정/흰색 자동" + sfx,
              all(x["ink"] == w["ink"] for x in r["items"]), [x["ink"] for x in r["items"]])
        check("칩은 둥근 알약 모양 · 높이 34px" + sfx,
              all(x["radius"] == "999px" and 32 <= x["h"] <= 36 for x in r["items"]),
              [(x["radius"], x["h"]) for x in r["items"]])

        # ---------- 3b. 칩을 누르면 바로 검색 ----------
        pg.locator('#s-photo .psrch-chip[data-q="성수"]').click()
        pg.wait_for_timeout(500)
        c1 = search(pg)
        res1 = results(pg)
        check("칩을 누르면 그 단어가 검색창에 채워짐" + sfx, c1["inputValue"] == "성수", c1["inputValue"])
        check("칩을 누르면 바로 결과가 뜸 (3열 사진)" + sfx,
              res1["nDays"] >= 1 and res1["pics"] == 3, (res1["nDays"], res1["pics"]))

        # ---------- 4. 실시간 결과 (기록 이름 · 장소) ----------
        type_q(pg, "북한산")
        res2 = results(pg)
        check("기록 이름·장소로 검색 — 「북한산」 날짜 블록" + sfx,
              res2["nDays"] == 1 and "북한산" in res2["heads"][0], (res2["nDays"], res2["heads"]))
        check("결과 머리글은 「M월 D일 · 기록 이름」" + sfx,
              bool(re.match(r"\d{1,2}월 \d{1,2}일\s*·\s*북한산", res2["heads"][0].strip())),
              res2["heads"][0])

        type_q(pg, "성수")
        res3 = results(pg)
        check("「성수」는 같은 날 6장 → 블록 1개" + sfx, res3["nDays"] == 1, res3["nDays"])
        check("머리글에 기록 이름 「성수, 늦가을」" + sfx, "성수, 늦가을" in res3["heads"][0], res3["heads"][0])
        check("정사각 사진 3열" + sfx, res3["cols"] and len(res3["cols"].split()) == 3, res3["cols"])
        check("사진은 정사각형" + sfx, res3["square"], (res3["picW"], res3["square"]))
        check("모서리는 각지게(border-radius 0)" + sfx, res3["picRadius"] == "0px", res3["picRadius"])
        check("사진 사이 간격 3px · 좌우 20px" + sfx,
              res3["gap"] == "3px" and res3["pad"] == "20px", (res3["gap"], res3["pad"]))
        check("3장을 넘으면 마지막 칸에 「+3」" + sfx, res3["more"] == "+3", res3["more"])
        check("「+N」은 기존과 같은 검정 40% 막" + sfx, res3["moreBg"] == "rgba(0, 0, 0, 0.4)", res3["moreBg"])
        check("키보드 대비 아래 스크롤 여백 240px" + sfx,
              res3["bodyPadBottom"].startswith("240px"), res3["bodyPadBottom"])

        # 제목(title)로도 검색
        type_q(pg, "김밥")
        res4 = results(pg)
        check("사진 제목으로도 검색 — 「김밥」" + sfx,
              res4["nDays"] == 1 and "북한산" in res4["heads"][0], (res4["nDays"], res4["heads"]))

        # 결과를 고르면 그날 사진 모아보기 → 돌아오면 같은 결과
        pg.locator('#s-photo .psrch-days .pday .pola').first.click()
        pg.wait_for_timeout(600)
        gal = pg.evaluate("() => ({ grid: document.querySelectorAll('#s-photo .dgrid').length,"
                          " day: (document.querySelector('#s-photo .dgal-hd h1') || {}).textContent || '' })")
        check("결과 사진을 누르면 그날 사진 모아보기" + sfx, gal["grid"] == 1, gal)
        pg.locator('#s-photo [data-act="photoDayBack"]').click()
        pg.wait_for_timeout(600)
        back2 = search(pg)
        check("모아보기에서 돌아오면 검색 결과 그대로" + sfx,
              back2["hasInput"] and back2["inputValue"] == "김밥", back2)

        # ---------- 5. 결과 없음 ----------
        type_q(pg, "경주")
        none = results(pg)
        check("결과 없음 — 「검색 결과가 없어요」" + sfx, none["empty"] == "검색 결과가 없어요", none["empty"])
        check("결과 없음 안내는 가운데 정렬 · --sub" + sfx,
              none["emptyAlign"] == "center" and none["emptyColor"] == (
                  "rgb(138, 138, 142)" if mode == "light" else "rgb(154, 154, 159)"),
              (none["emptyAlign"], none["emptyColor"]))
        check("결과 없음일 때 사진 블록은 없음" + sfx, none["nDays"] == 0, none["nDays"])

        # ---------- 4b. 결과가 길 때 — 스크롤해도 검색창은 위에 붙어 있음 ----------
        if mode == "light":
            pg.evaluate("""() => {
              const S = window.__app.state, add = [];
              for (let i = 1; i <= 12; i++) {
                const d = new Date(); d.setDate(d.getDate() - (i * 4));
                add.push({ id: 'sct' + i, date: d.toISOString().slice(0, 10), album: '한강 ' + i,
                           title: '산책', place: '한강공원', memo: '', art: i % 12 });
              }
              S.photos = add.concat(S.photos); window.__app.rerender();
            }""")
            pg.wait_for_timeout(700)
            type_q(pg, "한강")
            long = pg.evaluate("""() => {
              const scr = document.getElementById('screens');
              const head = document.querySelector('#s-photo .hdr-psrch');
              const days = document.querySelectorAll('#s-photo .psrch-days .pday').length;
              scr.scrollTop = 600;
              const top = head.getBoundingClientRect().top - scr.getBoundingClientRect().top;
              return { days, top: Math.round(top), scrollTop: Math.round(scr.scrollTop),
                       scrollable: scr.scrollHeight > scr.clientHeight + 40,
                       end: Math.round(scr.scrollHeight - scr.scrollTop - scr.clientHeight) };
            }""")
            check("결과가 여러 날이면 그만큼 날짜 블록이 나옴", long["days"] == 12, long["days"])
            check("결과 목록은 끝까지 스크롤됨", long["scrollable"] and long["scrollTop"] > 0, long)
            check("스크롤해도 검색창은 위에 붙어 있음 (sticky)", abs(long["top"]) <= 1, long)
            pg.evaluate("""() => {
              const S = window.__app.state;
              S.photos = S.photos.filter(p => String(p.id).indexOf('sct') !== 0);
              window.__app.rerender();
            }""")
            pg.wait_for_timeout(500)

        # ---------- 7. 취소 → 원래 사진첩 + 최근 검색 저장 ----------
        type_q(pg, "북한산")
        pg.locator('#s-photo [data-act="closePhotoSearch"]').click()
        pg.wait_for_timeout(700)
        fin = search(pg)
        album = pg.evaluate("""() => ({
          icons: document.querySelectorAll('#s-photo .hdr-acts .round-btn').length,
          days: document.querySelectorAll('#s-photo .pdays .pday').length,
          chipSaved: JSON.parse(localStorage.getItem('twolog_photo_recents') || '[]')
        })""")
        check("「취소」 → 검색창이 사라지고 아이콘 줄 복원" + sfx,
              not fin["hasInput"] and album["icons"] == 3, (fin["hasInput"], album["icons"]))
        check("「취소」 → 기본 사진첩 목록 복원" + sfx, album["days"] >= 1, album["days"])
        check("결과를 본 검색어가 최근 검색 맨 앞에 저장" + sfx,
              album["chipSaved"][0] == "북한산" and len(album["chipSaved"]) <= 8, album["chipSaved"])

        # ---------- 6b. 포인트 색을 바꾸면 칩도 바로 ----------
        pg.evaluate("""() => { window.__app.state.theme.tabAccents.photo = '#C4C66A';
          window.__app.rerender(); }""")
        pg.wait_for_timeout(400)
        pg.locator('#s-photo [data-act="photoSearch"]').click()
        pg.wait_for_timeout(500)
        shot_color = pg.evaluate("""() => {
          const head = document.querySelector('#s-photo .hdr');
          const chip = document.querySelector('#s-photo .psrch-chip');
          return { psrch: getComputedStyle(head).getPropertyValue('--psrch').trim(),
                   chip: chip ? getComputedStyle(chip).backgroundColor : null,
                   ink: chip ? getComputedStyle(chip).color : null };
        }""")
        check("포인트 색을 바꾸면 칩 바탕도 바로 그 색" + sfx,
              shot_color["chip"] == "rgb(%d, %d, %d)" % tuple(
                  int(shot_color["psrch"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)),
              shot_color)
        check("바뀐 색 위 글씨도 밝기에 따라 자동" + sfx,
              shot_color["ink"] in ("rgb(17, 17, 17)", "rgb(255, 255, 255)"), shot_color)
        pg.evaluate("(acc) => { window.__app.state.theme.tabAccents = acc; window.__app.rerender(); }", ACC)
        pg.wait_for_timeout(400)

        # ---------- 스크린샷 ----------
        if mode == "light":
            pg.evaluate("() => localStorage.setItem('twolog_photo_recents', JSON.stringify(['성수', '북한산', '강릉']))")
            pg.locator('#s-photo [data-act="closePhotoSearch"]').click()
            pg.wait_for_timeout(500)
            pg.locator('#s-photo [data-act="photoSearch"]').click()
            pg.wait_for_timeout(600)
            pg.screenshot(path=os.path.join(SHOT, "v70-photo-search-idle.png"))
            type_q(pg, "성수")
            pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(SHOT, "v70-photo-search-results.png"))
            pg.keyboard.press("Escape")          # 검색 중 Esc → 검색만 닫힘
            pg.wait_for_timeout(500)
            esc = search(pg)
            check("검색 중 Esc 를 누르면 검색만 닫힘", not esc["hasInput"] and esc["icons"] == 3, esc)

        check("콘솔/페이지 오류 없음" + sfx, len(errs) == 0, errs[:4])
        ctx.close()

    browser.close()

print("")
if fails:
    print("실패 %d건:" % len(fails))
    for f in fails:
        print(" - " + f)
    sys.exit(1)
print("v70 전 항목 PASS")
