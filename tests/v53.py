"""투로그 v54 확인 — 지출·정산 «그래프» 탭 + 카테고리 컬러 이모지.

1) 버전: sw.js 캐시 twolog-v58 · APP_VERSION v58 · My 탭 「버전 v60」
2) 탭 세 개 — 내역 | 달력 | 그래프 (그래프를 누르면 그래프 화면)
3) 그래프 화면
   · 「{N}월 지출 그래프」 + 오른쪽 총 지출 · 아래 수입/잔액 요약
   · 그 달 지출(txType !== deposit)만 카테고리별로 합산한 파이(SVG) — 조각 수·색
   · 비중 큰 조각(20도 이상, 최대 4개)의 바깥 콜아웃: 얇은 선 + 동그란 이모지 배지
   · 지난달 대비 증가/감소 알약 두 개
   · 카테고리 카드: 금액 내림차순 · 비중 % · 이번 달 금액(늘면 레드/줄면 블루/같거나 지난달 0이면 검정)
     + «지난달 | …» 자동 계산
   · 아래 + 입금하기 / - 지출하기 는 그래프 탭에서도 그대로
4) ‹ › 달 이동 — 그 달 데이터로 그래프·카드·전월 비교가 다시 계산, 지출 없는 달은 빈 상태
5) 시트에서 지출을 더하면 그래프·카드에 바로 반영
6) 카테고리 컬러 이모지 — 시트 타일 12 + 입금 💵 + 직접 입력 📌,
   내역 줄·그래프 배지·카테고리 카드 아이콘까지 같은 이모지
7) 다크 모드 · 콘솔/페이지 오류 0건

    python3 tests/v54.py            # 스크린샷은 downloads/twolog-screens/ 에 저장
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
  st.lists = (st.lists || []).concat([{
    id: 'Lexp', title: '우리 통장', emoji: '', kind: 'expense',
    items: [
      {id:'e1', text:'입금', cat:'입금', txType:'deposit', who:'me', amount:1000000, date:'2026-11-01', memo:'11월 월급'},
      {id:'e2', text:'입금', cat:'입금', txType:'deposit', who:'you', amount:1000000, date:'2026-11-02', memo:''},
      {id:'e3', text:'식비', cat:'식비', txType:'expense', who:'me', amount:45000, date:'2026-11-21', memo:'한강 라면'},
      {id:'e4', text:'생활용품', cat:'생활용품', txType:'expense', who:'you', amount:32000, date:'2026-11-20', memo:'세제'},
      {id:'e5', text:'데이트', cat:'데이트', txType:'expense', who:'both', amount:20000, date:'2026-11-15', memo:'영화'},
      {id:'e6', text:'교통', cat:'교통', txType:'expense', who:'me', amount:10000, date:'2026-12-03', memo:'택시'},
      {id:'e7', text:'점심', amount:7000, date:'2026-11-22', who:'me'},
      {id:'e8', text:'카페', cat:'카페', txType:'expense', who:'both', amount:18000, date:'2026-10-12', memo:'커피'},
      {id:'e9', text:'카페', cat:'카페', txType:'expense', who:'both', amount:12000, date:'2026-11-05', memo:'커피'},
      {id:'e10', text:'쇼핑', cat:'쇼핑', txType:'expense', who:'me', amount:12000, date:'2026-11-08', memo:'옷'},
      {id:'e11', text:'식비', cat:'식비', txType:'expense', who:'both', amount:5000, date:'2026-10-20', memo:'김밥'}
    ]
  }]);
  st.noteOrder = (st.noteOrder || []).filter(k => k !== 'list:Lexp').concat(['list:Lexp']);
  return JSON.stringify(st);
}"""


def seed_expense(page):
    page.goto(URL + "?demo=1", wait_until="networkidle")
    page.wait_for_timeout(700)
    seed = page.evaluate(SEED_JS)
    page.evaluate("(s) => localStorage.setItem('twolog:v1:state', s)", seed)
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(900)
    tab(page, 2, 700)
    page.locator("#s-diary .lchip", has_text="우리 통장").first.click()
    page.wait_for_timeout(600)


def graph_stat(page):
    return page.evaluate("""() => {
      const q = s => document.querySelector('#s-diary ' + s);
      const qa = s => [...document.querySelectorAll('#s-diary ' + s)];
      const txt = s => (q(s) || {}).textContent || '';
      return {
        tabs: qa('.exp-tab').map(b => [b.textContent.trim(), b.classList.contains('on'), b.getAttribute('data-v')]),
        title: txt('.exp-graph-hd > b'),
        total: txt('.exp-graph-total'),
        sum: txt('.exp-graph-sum'),
        empty: txt('.exp-graph-empty'),
        emptyCount: qa('.exp-graph-empty').length,
        slices: qa('.exp-pie-slice').map(p => ({
          cat: p.getAttribute('data-cat'),
          fill: (p.getAttribute('fill') || '').toUpperCase(),
          d: (p.getAttribute('d') || '').slice(0, 1),
          cx: p.getAttribute('cx') || ''
        })),
        lines: qa('.exp-pie-line').map(l => [l.getAttribute('x1'), l.getAttribute('y1'), l.getAttribute('x2'), l.getAttribute('y2')]),
        badges: qa('.exp-pie-badge').map(b => ({
          cat: b.getAttribute('data-cat'),
          emo: ((b.querySelector('.exp-emo') || {}).textContent || ''),
          left: b.style.left, top: b.style.top,
          w: b.getBoundingClientRect().width, h: b.getBoundingClientRect().height,
          round: getComputedStyle(b).borderRadius
        })),
        pills: qa('.exp-pill').map(p => [p.textContent.trim(), getComputedStyle(p).backgroundColor]),
        cards: qa('.exp-cat-card').map(c => ({
          cat: c.getAttribute('data-cat'),
          sum: c.getAttribute('data-sum'), prev: c.getAttribute('data-prev'),
          nm: (c.querySelector('.exp-cat-nm') || {}).textContent || '',
          share: (c.querySelector('.exp-cat-share') || {}).textContent || '',
          amt: (c.querySelector('.exp-cat-amt') || {}).textContent || '',
          cls: (c.querySelector('.exp-cat-amt') || {}).className || '',
          prevTxt: (c.querySelector('.exp-cat-prev') || {}).textContent || '',
          emo: ((c.querySelector('.exp-cat-ico .exp-emo') || {}).textContent || ''),
          icoBg: getComputedStyle(c.querySelector('.exp-cat-ico')).backgroundColor,
          icoRound: getComputedStyle(c.querySelector('.exp-cat-ico')).borderRadius
        })),
        acts: qa('.exp-acts .exp-act').map(b => b.textContent.trim()),
        fund: qa('.exp-fund').length,
        people: qa('.exp-people').length,
        month: txt('.exp-month b'),
        listRows: qa('.exp-row').length
      };
    }""")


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
    check("sw.js 캐시 버전 twolog-v58", 'const VERSION = "twolog-v61"' in sw,
          re.search(r'const VERSION = "[^"]+"', sw))
    check("app.js 버전 상수 v58", 'var APP_VERSION = "v61"' in app_js,
          re.search(r'var APP_VERSION = "[^"]+"', app_js))
    check("예전 v53 문자열이 남아 있지 않음",
          "twolog-v53" not in sw and 'APP_VERSION = "v53"' not in app_js)

    seed_expense(page)
    tab(page, 4, 620)
    ver = page.evaluate("(document.querySelector('#s-set .app-ver') || {}).textContent || ''")
    check("My 탭 맨 위에 「버전 v60」", ver.strip() == "버전 v61", ver)
    tab(page, 2, 620)
    page.locator("#s-diary .lchip", has_text="우리 통장").first.click()
    page.wait_for_timeout(560)

    # ==================================================================
    # 2. 탭 세 개 — 내역 | 달력 | 그래프
    # ==================================================================
    s1 = graph_stat(page)
    check("탭이 내역 · 달력 · 그래프 세 개 (처음엔 내역)",
          [t[0] for t in s1["tabs"]] == ["내역", "달력", "그래프"] and s1["tabs"][0][1] is True,
          s1["tabs"])
    check("탭 값이 list · cal · graph", [t[2] for t in s1["tabs"]] == ["list", "cal", "graph"], s1["tabs"])
    page.locator("#s-diary .exp-tab[data-v='graph']").click()
    page.wait_for_timeout(520)
    g1 = graph_stat(page)
    check("그래프를 누르면 그래프 탭이 켜짐", g1["tabs"][2][1] is True and g1["tabs"][0][1] is False, g1["tabs"])

    # ==================================================================
    # 3. 그래프 화면 — 제목·총액·요약·파이·배지·알약·카드
    # ==================================================================
    check("제목 «11월 지출 그래프» · 오른쪽 «지출 ₩128,000»",
          g1["title"] == "11월 지출 그래프" and g1["total"].replace(" ", "") == "지출₩128,000",
          (g1["title"], g1["total"]))
    check("아래 요약 «수입 ₩2,000,000 · 잔액 ₩1,872,000»",
          "수입 ₩2,000,000" in g1["sum"] and "잔액 ₩1,872,000" in g1["sum"], g1["sum"])
    check("그래프 탭에서는 함께 쓰는 돈 큰 카드·두 사람 칸 대신 요약 줄만",
          g1["fund"] == 0 and g1["people"] == 0, (g1["fund"], g1["people"]))
    check("파이 조각 6개 — 입금(1,000,000×2)은 빠지고 지출만",
          sorted(x["cat"] for x in g1["slices"]) == sorted(["식비", "생활용품", "데이트", "카페", "쇼핑", "점심"]),
          [x["cat"] for x in g1["slices"]])
    fills = {x["cat"]: x["fill"] for x in g1["slices"]}
    check("카테고리마다 정해진 뮤트 파스텔 색",
          fills["식비"] == "#F4D35E" and fills["카페"] == "#F7E8A4" and fills["생활용품"] == "#B59E7A"
          and fills["데이트"] == "#E6E8EC", fills)
    check("모든 조각이 파이 경로(path) 로 그려짐", all(x["d"] == "M" for x in g1["slices"]),
          [x["d"] for x in g1["slices"]])
    check("바깥 콜아웃 배지 4개 — 큰 조각부터 식비·생활용품·데이트·쇼핑",
          [b["cat"] for b in g1["badges"]] == ["식비", "생활용품", "데이트", "쇼핑"],
          [b["cat"] for b in g1["badges"]])
    check("배지마다 얇은 연결선이 하나씩", len(g1["lines"]) == len(g1["badges"]) == 4, (len(g1["lines"]), len(g1["badges"])))
    check("배지는 동그란 이모지 배지 (30×30 · 원)",
          all(abs(b["w"] - 30) < 0.6 and abs(b["h"] - 30) < 0.6 and "50%" in b["round"] for b in g1["badges"]),
          [(b["w"], b["h"], b["round"]) for b in g1["badges"]])
    check("배지 이모지가 카테고리와 맞음",
          [b["emo"] for b in g1["badges"]] == ["🍽️", "🧴", "❤️", "🛍️"],
          [b["emo"] for b in g1["badges"]])
    check("배지가 파이 바깥에 흩어져 서로 겹치지 않음",
          len(set((b["left"], b["top"]) for b in g1["badges"])) == 4, [(b["left"], b["top"]) for b in g1["badges"]])
    check("알약 두 개 «지난달 대비 증가» / «지난달 대비 감소»",
          [x[0] for x in g1["pills"]] == ["지난달 대비 증가", "지난달 대비 감소"], g1["pills"])
    check("증가는 레드 · 감소는 블루 계열",
          g1["pills"][0][1].startswith("rgb(224, 114, 91)") and g1["pills"][1][1].startswith("rgb(110, 133, 196)"),
          g1["pills"])
    check("카테고리 카드 6개 · 금액 내림차순",
          [c["cat"] for c in g1["cards"]] == ["식비", "생활용품", "데이트", "쇼핑", "카페", "점심"],
          [c["cat"] for c in g1["cards"]])
    check("카드마다 이번 달 합계·비중 %",
          [(c["amt"], c["share"]) for c in g1["cards"][:3]]
          == [("₩45,000", "35%"), ("₩32,000", "25%"), ("₩20,000", "16%")],
          [(c["amt"], c["share"]) for c in g1["cards"][:3]])
    check("카드 «지난달 |» 금액 자동 계산 (식비 5,000 · 카페 18,000 · 나머지 0원)",
          g1["cards"][0]["prevTxt"] == "지난달 | ₩5,000" and g1["cards"][4]["prevTxt"] == "지난달 | ₩18,000"
          and g1["cards"][1]["prevTxt"] == "지난달 | 0원",
          [(c["cat"], c["prevTxt"]) for c in g1["cards"]])
    check("늘어난 식비는 레드 · 줄어든 카페는 블루 · 지난달 0원은 검정",
          "up" in g1["cards"][0]["cls"].split() and "down" in g1["cards"][4]["cls"].split()
          and g1["cards"][1]["cls"].strip() == "exp-cat-amt", [c["cls"] for c in g1["cards"]])
    check("카드 아이콘은 동그란 이모지 (식비 🍽️ · 카페 ☕)",
          g1["cards"][0]["emo"] == "🍽️" and g1["cards"][4]["emo"] == "☕"
          and "50%" in g1["cards"][0]["icoRound"], [(c["emo"], c["icoRound"]) for c in g1["cards"]])
    check("아래 + 입금하기 / - 지출하기 는 그래프 탭에서도 그대로",
          g1["acts"] == ["+입금하기", "-지출하기"], g1["acts"])
    page.screenshot(path=os.path.join(SHOT, "expense-v54-graph.png"))

    # ==================================================================
    # 4. ‹ › 달 이동 — 그 달 기준으로 다시 계산 · 지출 없는 달은 빈 상태
    # ==================================================================
    page.locator("#s-diary .exp-nav[data-act='expPrev']").click()
    page.wait_for_timeout(480)
    g2 = graph_stat(page)
    check("‹ 이전 달 «10월» 로 — 제목·총액 바뀜",
          g2["month"] == "10월" and g2["title"] == "10월 지출 그래프" and g2["total"].replace(" ", "") == "지출₩23,000",
          (g2["month"], g2["title"], g2["total"]))
    check("10월 파이 2조각 (카페 18,000 · 식비 5,000)",
          sorted(x["cat"] for x in g2["slices"]) == ["식비", "카페"], [x["cat"] for x in g2["slices"]])
    check("10월 카드도 내림차순 · 지난달(9월)은 없어 «0원»",
          [c["cat"] for c in g2["cards"]] == ["카페", "식비"]
          and all(c["prevTxt"] == "지난달 | 0원" for c in g2["cards"]),
          [(c["cat"], c["prevTxt"]) for c in g2["cards"]])
    page.locator("#s-diary .exp-nav[data-act='expPrev']").click()
    page.wait_for_timeout(480)
    g3 = graph_stat(page)
    check("9월 — 지출이 없어 파이 대신 «9월에는 아직 지출 내역이 없어요»",
          g3["month"] == "9월" and g3["emptyCount"] == 1 and "9월에는 아직 지출 내역이 없어요" in g3["empty"]
          and len(g3["slices"]) == 0 and len(g3["cards"]) == 0,
          (g3["month"], g3["empty"], len(g3["slices"]), len(g3["cards"])))
    check("빈 달에서도 + 입금하기 / - 지출하기 는 남아 있음",
          g3["acts"] == ["+입금하기", "-지출하기"], g3["acts"])
    page.screenshot(path=os.path.join(SHOT, "expense-v54-graph-empty.png"))
    page.locator("#s-diary .exp-nav[data-act='expNext']").click()
    page.wait_for_timeout(400)
    page.locator("#s-diary .exp-nav[data-act='expNext']").click()
    page.wait_for_timeout(480)
    check("› 로 11월에 돌아오면 다시 그래프", graph_stat(page)["month"] == "11월")

    # ==================================================================
    # 5. 시트에서 지출을 더하면 그래프에 바로 반영
    # ==================================================================
    page.locator("#s-diary .exp-act[data-tx='expense']").click()
    page.wait_for_timeout(620)
    sh = page.evaluate("""() => {
      const q = s => document.querySelector('#sheet ' + s);
      const qa = s => [...document.querySelectorAll('#sheet ' + s)];
      return {
        open: document.getElementById('sheetWrap').classList.contains('open'),
        cats: qa('.exp-cat .nm').map(x => x.textContent),
        emos: qa('.exp-cat .ic .exp-emo').map(x => x.textContent),
        svgIcons: qa('.exp-cat:not(.exp-cat-more) .ic svg').length,
        more: (q('.exp-cat-more .nm') || {}).textContent || '',
        emoSize: getComputedStyle(document.querySelector('#sheet .exp-cat .exp-emo')).fontSize,
        emoFont: getComputedStyle(document.querySelector('#sheet .exp-cat .exp-emo')).fontFamily
      };
    }""")
    check("지출 시트가 열림", sh["open"])
    check("카테고리 타일 12개 이름 그대로",
          sh["cats"][:12] == ["식비", "카페", "생활용품", "데이트", "교통", "주거", "쇼핑", "여행", "건강", "통신", "공과금", "기타"],
          sh["cats"])
    check("타일이 모두 컬러 이모지 (12개 · 선 아이콘 0개)",
          sh["emos"][:12] == ["🍽️", "☕", "🧴", "❤️", "🚌", "🏠", "🛍️", "✈️", "💊", "📱", "💡", "📌"]
          and sh["svgIcons"] == 0, (sh["emos"], sh["svgIcons"]))
    check("«직접 입력» 은 그대로 + 아이콘", sh["more"] == "직접 입력", sh["more"])
    check("이모지 크기 21px · 컬러 이모지 글꼴",
          sh["emoSize"] == "21px" and "Emoji" in sh["emoFont"], (sh["emoSize"], sh["emoFont"]))
    page.screenshot(path=os.path.join(SHOT, "expense-v54-cat-emoji-sheet.png"))
    page.locator("#sheet .exp-cat", has_text="카페").first.click()
    page.wait_for_timeout(200)
    page.locator("#sheet input[name='amount']").fill("20000")
    page.wait_for_timeout(150)
    page.locator("#sheet #sheetForm button[type='submit']").click()
    page.wait_for_timeout(760)
    g4 = graph_stat(page)
    cafe = [c for c in g4["cards"] if c["cat"] == "카페"][0]
    check("카페 20,000 을 더하면 그래프 총액 148,000 · 카페 32,000",
          g4["total"].replace(" ", "") == "지출₩148,000" and cafe["amt"] == "₩32,000" and cafe["sum"] == "32000",
          (g4["total"], cafe))
    check("더한 뒤 카페는 지난달 18,000 보다 늘어 레드",
          "up" in cafe["cls"].split() and cafe["prevTxt"] == "지난달 | ₩18,000", cafe)
    check("그래프 탭이 그대로 유지됨", g4["tabs"][2][1] is True, g4["tabs"])

    # ==================================================================
    # 6. 내역 줄 · 입금 이모지
    # ==================================================================
    page.locator("#s-diary .exp-tab[data-v='list']").click()
    page.wait_for_timeout(480)
    rows = page.evaluate("""() => [...document.querySelectorAll('#s-diary .exp-row')].map(r => ({
      t: (r.querySelector('.exp-row-t') || {}).textContent || '',
      emo: ((r.querySelector('.exp-ic .exp-emo') || {}).textContent || ''),
      svg: r.querySelectorAll('.exp-ic svg').length
    }))""")
    emo_by_title = {r["t"]: r["emo"] for r in rows}
    check("내역 줄도 같은 이모지 (입금 💵 · 식비 🍽️ · 생활용품 🧴 · 카페 ☕)",
          emo_by_title.get("소영 입금") == "💵" and emo_by_title.get("준영 입금") == "💵"
          and emo_by_title.get("식비") == "🍽️" and emo_by_title.get("생활용품") == "🧴"
          and emo_by_title.get("카페") == "☕", rows)
    check("내역 줄에 선 아이콘(svg) 은 없음", all(r["svg"] == 0 for r in rows), [r["svg"] for r in rows])

    # ==================================================================
    # 7. 다크 모드
    # ==================================================================
    page.evaluate("() => { document.documentElement.setAttribute('data-mode', 'dark'); }")
    page.wait_for_timeout(160)
    page.locator("#s-diary .exp-tab[data-v='graph']").click()
    page.wait_for_timeout(520)
    dk = page.evaluate("""() => {
      const q = s => document.querySelector('#s-diary ' + s);
      const bg = getComputedStyle(document.body).backgroundColor;
      const card = getComputedStyle(q('.exp-cat-card')).backgroundColor;
      const badge = getComputedStyle(q('.exp-pie-badge')).backgroundColor;
      const slice = getComputedStyle(q('.exp-pie-slice')).stroke;
      const phone = getComputedStyle(document.querySelector('.phone')).backgroundColor;
      return {bg, card, badge, slice, phone};
    }""")
    check("다크 모드 — 카드·배지가 어두운 배경으로, 조각 구분선도 배경색",
          dk["card"] != "rgb(245, 245, 247)" and dk["badge"] == "rgb(28, 28, 30)"
          and dk["slice"] == "rgb(17, 17, 17)" and dk["phone"] == "rgb(17, 17, 17)", dk)
    page.screenshot(path=os.path.join(SHOT, "expense-v54-graph-dark.png"))
    page.evaluate("() => { document.documentElement.removeAttribute('data-mode'); }")
    page.wait_for_timeout(200)

    check("콘솔·페이지 오류 없음", not errs, errs[:4])
    browser.close()

print("")
if fails:
    print("FAILED %d — %s" % (len(fails), fails))
    raise SystemExit(1)
print("ALL PASS — v54")
