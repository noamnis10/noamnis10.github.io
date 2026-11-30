"""Home screen: the day strip and today's card come first, then alerts, key figures, chart and the rest."""
import datetime

SEED = """()=>{(__kis.M['2026-11']=__kis.M['2026-11']||[]).push({id:'h1',d:'2026-11-26',amt:30,t:'exp',m:'now',cat:'food',note:'',n:1,c:Date.now(),src:''},
  {id:'h2',d:'2026-11-25',amt:45.5,t:'exp',m:'now',cat:'food',note:'',n:1,c:Date.now(),src:''})}"""


def top(app, sel):
    return app.p.evaluate("s=>document.querySelector(s).getBoundingClientRect().top", sel)


def test_the_day_strip_and_todays_card_are_the_first_thing_on_home(app):
    app.open(); app.onboard()
    assert app.p.evaluate("document.querySelector('#app').firstElementChild.id") == "daysc"
    assert app.p.locator(".hero").count() == 0  # the old banner is gone, the card replaces it
    box = app.p.evaluate("(()=>{const r=document.querySelector('#dvallow').getBoundingClientRect();return {b:r.bottom,h:window.innerHeight}})()")
    assert box["b"] < box["h"] - 70  # the whole card is visible above the tab bar, no scrolling
    assert app.p.evaluate("document.querySelector('nav [data-v=home]').getAttribute('aria-current')") == "page"


def test_sections_follow_in_a_sensible_order(app):
    app.open(); app.onboard()
    order = ["#daysc", ".duo", "#fig"]
    tops = [top(app, s) for s in order]
    assert tops == sorted(tops) and len(set(tops)) == 3
    headings = app.p.eval_on_selector_all("#app .card h3", "els=>els.map(e=>e.firstChild.textContent)")
    assert headings.index("היתרה הצפויה") < headings.index("בשבועיים הקרובים") < headings.index("השבוע במשפט") < headings.index("מה נשמר בצד")


def test_alerts_sit_right_under_the_card(app):
    app.open(); app.onboard()
    app.p.clock.set_system_time(datetime.datetime(2026, 12, 4, 9, 0))  # 8 days later: the weekly bank check is due
    app.p.reload(); app.p.wait_for_selector("#dstrip")
    assert top(app, "#daysc") < top(app, '[data-a="recon"]') < top(app, ".duo")


def test_key_figures_in_the_card(app):
    app.open(); app.onboard(); app.p.evaluate(SEED); app.tab("home")
    c = app.p.evaluate("(()=>{const c=__kis.compute();return {avail:c.avail,daily:c.daily,safe:c.safe}})()")
    figs = app.p.inner_text("#dvallow .tc-stats")
    assert "תקציב יומי" in figs and "הוצאת היום" in figs and "פנוי עד 16 בדצמ׳" in figs
    assert float(app.p.get_attribute("#dvtot", "data-total")) == 30
    assert float(app.p.get_attribute("#dvfree", "data-free")) == c["avail"]
    assert round(c["daily"]) == int(app.p.inner_text("#dvallow .tc-stats div:first-child b").replace("₪", "").replace(",", ""))


def test_card_says_when_money_is_missing_not_free(app):
    app.open(); app.onboard(); app.add("1200", "shop"); app.tab("home")
    assert "חסר עד 16 בדצמ׳" in app.p.inner_text("#dvfree") and "₪300" in app.p.inner_text("#dvfree b")
    assert float(app.p.get_attribute("#dvfree", "data-free")) == -300


def test_without_an_income_the_free_money_is_for_30_days(app):
    app.open(); app.onboard(income=None); app.tab("home")
    assert "פנוי ל-30 ימים" in app.p.inner_text("#dvfree")


def test_calendar_opens_from_the_home_card_and_adding_updates_it(app):
    app.open(); app.onboard()
    app.p.click('[data-a="cal"]'); app.p.wait_for_selector("#sheet .calg")
    app.p.click("#sheet [data-close]"); app.p.wait_for_selector("#sheet", state="hidden")
    before = app.calc()["safe"]
    app.add("30", "food")  # the home re-renders with the new expense
    assert float(app.p.get_attribute("#dvallow", "data-safe")) == app.calc()["safe"] == before - 30
    assert float(app.p.get_attribute("#dvtot", "data-total")) == 30
    assert app.p.locator("#dvday [data-tx]").count() == 1


def test_selected_day_card_stays_when_coming_back_to_home(app):
    app.open(); app.onboard(); app.p.evaluate(SEED); app.tab("home")
    app.p.click('#dstrip [data-day="2026-11-25"]')
    app.tab("more"); app.tab("home")
    assert app.p.get_attribute('#dstrip [data-day="2026-11-25"]', "aria-pressed") == "true"
    assert "יום רביעי" in app.p.inner_text("#dvhead") and float(app.p.get_attribute("#dvtot", "data-total")) == 45.5


def test_header_row_shows_the_picked_date_and_the_calendar_button(app):
    app.open(); app.onboard(); app.tab("home")
    assert "יום חמישי, 26 בנובמבר" in app.p.inner_text("#dvhead") and "היום" in app.p.inner_text("#dvhead")
    assert app.p.evaluate("document.querySelector('.dhead [data-a=cal]').getBoundingClientRect().height") >= 44
    app.p.click('#dstrip [data-day="2026-11-24"]')
    assert "שלשום" in app.p.inner_text("#dvhead")


def test_transaction_rows_do_not_repeat_the_category(app):
    app.open(); app.onboard(); app.add("30", "food", method="now"); app.add("20", "bus")
    app.p.click('#fab'); app.p.wait_for_selector("#save")
    for ch in "12":
        app.p.click(f'.pad [data-k="{ch}"]')
    app.p.click('[data-cat="food"]'); app.p.fill("#nt", "קפה עם נועה"); app.p.click('[data-m="now"]'); app.p.click("#save"); app.p.wait_for_selector("#sheet", state="hidden")
    rows = app.p.eval_on_selector_all("#dvday [data-tx]", "els=>els.map(e=>[e.querySelector('b').textContent,e.querySelector('.t span').textContent])")
    assert len(rows) == 3
    assert all(title != sub.split(" · ")[0] for title, sub in rows)  # a title is never repeated in its own subtitle
    by_title = dict(rows)
    assert by_title["אוכל בחוץ"] == "ירד מיד"  # no note: the category is the title, the payment is the subtitle
    assert by_title["תחבורה"].startswith("יחויב")  # card purchase: when it is charged
    assert by_title["קפה עם נועה"] == "אוכל בחוץ · ירד מיד"  # with a note: the category moves to the subtitle


def test_no_install_instructions_in_the_app(app):
    app.open(); app.onboard()
    text = app.p.inner_text("#app")
    assert "להתקנה" not in text and "הוסף למסך הבית" not in text and "כפתור השיתוף" not in text
    assert app.p.locator('[data-a="hideinst"]').count() == 0 and app.p.locator(".alert").count() == 0
    # data saved by older versions (which stored that the hint was dismissed) loads and stays untouched
    app.p.evaluate("()=>{__kis.S.hideInstall=1}"); app.tab("more"); app.tab("home")
    assert app.p.evaluate("__kis.S.hideInstall") == 1 and "להתקנה" not in app.p.inner_text("#app")
