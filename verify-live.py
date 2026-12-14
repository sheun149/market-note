"""마켓 노트 라이브 배포 검증 (https://sheun149.github.io/market-note/)

- 390×844 모바일: 전체/메르 블로그/한국경제/매일경제 탭 전환, 날짜 칩 필터, 카드 상세 모달
- 1280×800 데스크톱: 레일 + 읽기 패널
결과: downloads/market-note-live/*.png, report.json
"""
import os, json

os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs:" + os.environ.get("LD_LIBRARY_PATH", "")
from playwright.sync_api import sync_playwright

URL = "https://sheun149.github.io/market-note/"
OUT = "/workspace/downloads/market-note-live"
os.makedirs(OUT, exist_ok=True)

MER_TOP = "mer-2026-12-14-224514578748"   # 실제 메르 블로그 분석
HK_EX = "hankyung-2026-12-15-0730-example"
MK_EX = "mk-2026-12-15-0730-example"

report = {"url": URL, "console_errors": [], "pageerrors": [], "failed_requests": [], "checks": {}, "shots": []}


def shot(page, name, full=False):
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=full)
    report["shots"].append(path)
    return path


def cards(page):
    return page.evaluate("document.querySelectorAll('.card').length")


def texts(page, sel):
    return page.evaluate(
        "(s) => [...document.querySelectorAll(s)].map(e => e.textContent.replace(/\\s+/g,' ').trim())", sel
    )


with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------------- mobile 390×844 ----------------
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
    page = ctx.new_page()
    page.on("console", lambda m: report["console_errors"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: report["pageerrors"].append(str(e)))
    page.on("requestfailed", lambda r: report["failed_requests"].append(f"{r.url} :: {r.failure}"))

    resp = page.goto(URL, wait_until="networkidle")
    report["checks"]["http_status"] = resp.status if resp else None
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(800)

    report["checks"]["title"] = page.title()
    report["checks"]["font_ok"] = page.evaluate("document.fonts.check('400 14px Pretendard')")
    report["checks"]["post_count"] = page.evaluate("__mn.posts.length")
    report["checks"]["tab_labels"] = texts(page, "#tabs .tab")
    report["checks"]["tab_counts"] = page.evaluate(
        "[...document.querySelectorAll('#tabs .n')].map(n => n.getAttribute('data-count') + ':' + n.textContent)"
    )
    report["checks"]["home_cards"] = cards(page)
    report["checks"]["day_heads"] = texts(page, ".dayhead h2")
    report["checks"]["date_chips"] = texts(page, ".dchip")
    report["checks"]["src_badges"] = texts(page, ".card .src")
    report["checks"]["scroll_overflow"] = page.evaluate(
        "document.documentElement.scrollWidth - document.documentElement.clientWidth"
    )
    shot(page, "01-home.png")

    # 아래로 스크롤: 12/14 날짜 섹션
    page.evaluate("""() => {
      const ls = document.querySelector('#listScroll'), st = document.querySelector('#sticky');
      const d = document.querySelector('.day[data-day="2026-12-14"]');
      if (d) ls.scrollTop = d.getBoundingClientRect().top + ls.scrollTop - st.offsetHeight - 10;
    }""")
    page.wait_for_timeout(400)
    shot(page, "01b-home-day2.png")
    page.evaluate("document.querySelector('#listScroll').scrollTop = 0")
    page.wait_for_timeout(250)

    # 탭 전환: 메르 / 한국경제 / 매일경제 / 전체
    for tab, label, fname in (
        ("mer", "메르 블로그", "02-tab-mer.png"),
        ("hankyung", "한국경제", "03-tab-hankyung.png"),
        ("mk", "매일경제", "04-tab-mk.png"),
        ("all", "전체", "05-tab-all.png"),
    ):
        page.click(f'#tabs .tab[data-tab="{tab}"]')
        page.wait_for_timeout(700)
        page.evaluate("document.querySelector('#listScroll').scrollTop = 0")
        page.wait_for_timeout(250)
        key = tab
        report["checks"][f"tab_{key}"] = {
            "label": label,
            "active": page.evaluate("__mn.state.tab"),
            "cards": cards(page),
            "badges": texts(page, ".card .src"),
            "days": page.evaluate("[...document.querySelectorAll('.day')].map(d => d.dataset.day)"),
            "date_chips": texts(page, ".dchip"),
        }
        shot(page, fname)

    # 날짜 칩 필터: 2026.12.15 → 2026.12.14
    page.click('.dchip[data-date="2026-12-15"]')
    page.wait_for_timeout(700)
    page.evaluate("""() => {
      const ls = document.querySelector('#listScroll'), st = document.querySelector('#sticky');
      const d = document.querySelector('.day');
      if (d) ls.scrollTop = d.getBoundingClientRect().top + ls.scrollTop - st.offsetHeight - 10;
    }""")
    page.wait_for_timeout(350)
    report["checks"]["date_1215"] = {
        "state": page.evaluate("__mn.state.date"),
        "cards": cards(page),
        "badges": texts(page, ".card .src"),
        "days": page.evaluate("[...document.querySelectorAll('.day')].map(d => d.dataset.day)"),
    }
    shot(page, "06-date-1215.png")

    page.click('.dchip[data-date="2026-12-14"]')
    page.wait_for_timeout(700)
    page.evaluate("""() => {
      const ls = document.querySelector('#listScroll'), st = document.querySelector('#sticky');
      const d = document.querySelector('.day');
      if (d) ls.scrollTop = d.getBoundingClientRect().top + ls.scrollTop - st.offsetHeight - 10;
    }""")
    page.wait_for_timeout(350)
    report["checks"]["date_1214"] = {
        "state": page.evaluate("__mn.state.date"),
        "cards": cards(page),
        "badges": texts(page, ".card .src"),
        "days": page.evaluate("[...document.querySelectorAll('.day')].map(d => d.dataset.day)"),
    }
    shot(page, "07-date-1214.png")

    # 날짜 전체로 되돌리기
    page.click('.dchip[data-date=""]')
    page.wait_for_timeout(500)

    # 카드 상세 모달 — 실제 메르 블로그 글 (카드 클릭으로 열기)
    page.click(f'.card[data-id="{MER_TOP}"]')
    page.wait_for_timeout(800)
    report["checks"]["detail_mer"] = {
        "pane_open": page.evaluate("document.querySelector('#readPane').classList.contains('open')"),
        "title": page.inner_text(".reader h1"),
        "source": page.evaluate("document.querySelector('.r-meta .src').textContent.trim()"),
        "summary_rows": texts(page, ".r-sum li, .r-sum .n"),
        "tickers": texts(page, ".tk"),
        "cta": page.evaluate("(document.querySelector('.r-foot .btn-primary') || {}).textContent || null"),
    }
    shot(page, "08-detail-mer.png")
    page.evaluate("document.querySelector('#readScroll').scrollTop = 99999")
    page.wait_for_timeout(400)
    shot(page, "08b-detail-mer-end.png")
    page.click("#backBtn")
    page.wait_for_timeout(500)
    report["checks"]["detail_closed"] = page.evaluate("!document.querySelector('#readPane').classList.contains('open')")

    # 상세 모달 — 한국경제 / 매일경제 예시 카드
    for pid, name in ((HK_EX, "09-detail-hankyung.png"), (MK_EX, "10-detail-mk.png")):
        page.click(f'.card[data-id="{pid}"]')
        page.wait_for_timeout(750)
        report["checks"][f"detail_{pid}"] = {
            "pane_open": page.evaluate("document.querySelector('#readPane').classList.contains('open')"),
            "title": page.inner_text(".reader h1"),
            "source": page.evaluate("document.querySelector('.r-meta .src').textContent.trim()"),
            "example_banner": page.evaluate(
                "!!document.querySelector('.r-example, .example-note')"
            ),
            "cta": page.evaluate("(document.querySelector('.r-foot .btn-primary') || {}).textContent || null"),
        }
        shot(page, name)
        page.click("#backBtn")
        page.wait_for_timeout(500)

    # ESC 로 닫히는지
    page.click(f'.card[data-id="{MER_TOP}"]')
    page.wait_for_timeout(600)
    page.keyboard.press("Escape")
    page.wait_for_timeout(500)
    report["checks"]["esc_closes"] = page.evaluate("!document.querySelector('#readPane').classList.contains('open')")

    ctx.close()

    # ---------------- desktop 1280×800 ----------------
    ctx2 = b.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2, locale="ko-KR")
    page2 = ctx2.new_page()
    page2.on("console", lambda m: report["console_errors"].append("[desk] " + m.text) if m.type == "error" else None)
    page2.on("pageerror", lambda e: report["pageerrors"].append("[desk] " + str(e)))
    page2.goto(URL, wait_until="networkidle")
    page2.evaluate("document.fonts.ready")
    page2.wait_for_timeout(800)
    report["checks"]["desk_grid"] = page2.evaluate("getComputedStyle(document.querySelector('.app')).gridTemplateColumns")
    report["checks"]["desk_rail"] = texts(page2, "#railNav .rnav")
    report["checks"]["desk_reader_src"] = page2.evaluate(
        "(document.querySelector('.r-meta .src') || {}).textContent"
    )
    shot(page2, "11-desktop.png")

    page2.click('#railNav .rnav[data-tab="hankyung"]')
    page2.wait_for_timeout(600)
    report["checks"]["desk_hankyung_cards"] = cards(page2)
    shot(page2, "12-desktop-hankyung.png")
    ctx2.close()
    b.close()

report["checks"]["console_error_count"] = len(report["console_errors"])
report["checks"]["pageerror_count"] = len(report["pageerrors"])
with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print(json.dumps(report, ensure_ascii=False, indent=1))
