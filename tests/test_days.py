"""Spending by day: the last-7-days strip on the transactions tab and the calendar with a day picker.
The fixed test clock is Thursday 2026-11-26."""

SEED = """()=>{
  const add=(d,amt,t='exp',m='now',cat='food',src='')=>{const k=d.slice(0,7);(__kis.M[k]=__kis.M[k]||[]).push(
    {id:'s'+d+amt+t,d,amt,t,m,cat,note:'',n:1,c:Date.now(),src})};
  add('2026-11-26',30);add('2026-11-26',20,'exp','card','super');
  add('2026-11-25',45.5);add('2026-11-25',3000,'inc','now','inc');   // income must not count as spending
  add('2026-11-23',100,'exp','card','shop');                          // 3 days ago; nothing on the 24th
  add('2026-11-22',12);add('2026-11-22',8);
  add('2026-10-31',77);add('2026-11-01',1800,'exp','card','house','bill:b1');   // fixed bills count too
}"""


def seeded(app):
    app.open(); app.onboard()
    app.p.evaluate(SEED)
    app.tab("list")
    app.p.wait_for_selector("#daysc")


def sums(app):
    return [float(x) for x in app.p.eval_on_selector_all("[data-day]", "els=>els.map(e=>e.querySelector('[data-sum]').dataset.sum)")]


def open_cal(app, day=None):
    app.p.click(f'[data-day="{day}"]' if day else '[data-a="cal"]')
    app.p.wait_for_selector("#sheet .calg")


def total(app):
    return float(app.p.get_attribute("#caltot", "data-total"))


# ---------- the last 7 days ----------

def test_strip_shows_each_of_the_last_7_days_with_its_spending(app):
    seeded(app)
    rows = app.p.locator("[data-day]")
    assert rows.count() == 7
    labels = [rows.nth(i).locator("b").inner_text() for i in range(7)]
    assert labels == ["היום", "אתמול", "שלשום", "לפני 3 ימים", "לפני 4 ימים", "לפני 5 ימים", "לפני 6 ימים"]
    # 26: 30+20 | 25: 45.5 (income ignored) | 24: none | 23: 100 | 22: 12+8 | 21, 20: none
    assert sums(app) == [50, 45.5, 0, 100, 20, 0, 0]
    summary = app.p.inner_text("#daysc")
    assert "₪216" in summary and "₪31" in summary  # 215.5 in total, 30.8 a day on average
    assert rows.nth(1).inner_text().count("יום רביעי") == 1  # weekday of 2026-11-25


def test_adding_an_expense_for_yesterday_updates_yesterday(app):
    app.open(); app.onboard()
    app.p.click("#fab"); app.p.wait_for_selector("#save")
    for ch in "45":
        app.p.click(f'.pad [data-k="{ch}"]')
    app.p.click('[data-d="2026-11-25"]'); app.p.click("#save"); app.p.wait_for_selector("#sheet", state="hidden")
    app.tab("list")
    assert sums(app)[:2] == [0, 45]


def test_installment_purchase_counts_in_full_on_the_day_it_was_made(app):
    app.open(); app.onboard()
    app.add("1200", "shop", installments=6)
    app.tab("list")
    assert sums(app)[0] == 1200


def test_strip_hidden_while_searching(app):
    seeded(app)
    app.p.fill("#q", "45")
    assert not app.p.is_visible("#daysc")
    app.p.fill("#q", "")
    assert app.p.is_visible("#daysc")


# ---------- calendar ----------

def test_calendar_shows_month_grid_with_daily_amounts(app):
    seeded(app)
    open_cal(app)
    assert "נובמבר 2026" in app.p.inner_text(".calh")
    assert app.p.locator("[data-cd]").count() == 30
    assert app.p.locator(".calg i").count() == 0  # 1 Nov 2026 is a Sunday: no leading blanks
    assert app.p.get_attribute('[data-cd="2026-11-26"]', "aria-pressed") == "true"  # today is preselected
    amount = lambda d: app.p.inner_text(f'[data-cd="{d}"] span').strip()
    assert amount("2026-11-26") == "50" and amount("2026-11-22") == "20" and amount("2026-11-24") == ""
    assert amount("2026-11-01") == "1.8K"
    assert all(app.p.is_disabled(f'[data-cd="2026-11-{d}"]') for d in (27, 28, 29, 30))  # future days
    assert "סה\"כ בחודש" in app.p.inner_text("#calsum")


def test_picking_a_day_shows_how_much_was_spent_that_day(app):
    seeded(app)
    open_cal(app)
    assert total(app) == 50 and app.p.locator("#calday [data-tx]").count() == 2
    app.p.click('[data-cd="2026-11-25"]')
    assert total(app) == 45.5 and "הכנסות" in app.p.inner_text("#calday")
    assert app.p.locator("#calday [data-tx]").count() == 2  # the expense and the income are both listed
    assert app.p.get_attribute('[data-cd="2026-11-25"]', "aria-pressed") == "true"
    app.p.click('[data-cd="2026-11-24"]')
    assert total(app) == 0 and "לא הוצאת כלום" in app.p.inner_text("#caltot")
    assert app.p.locator("#calday [data-tx]").count() == 0
    app.p.click('[data-cd="2026-11-01"]')
    assert total(app) == 1800


def test_tapping_a_day_in_the_strip_opens_the_calendar_on_it(app):
    seeded(app)
    open_cal(app, "2026-11-23")
    assert app.p.get_attribute('[data-cd="2026-11-23"]', "aria-pressed") == "true"
    assert total(app) == 100 and "לפני 3 ימים" in app.p.inner_text("#calday")


def test_calendar_month_navigation(app):
    seeded(app)
    open_cal(app)
    assert app.p.is_disabled('[data-cn="1"]')  # cannot go past the current month
    app.p.click('[data-cn="-1"]')
    assert "אוקטובר 2026" in app.p.inner_text(".calh")
    assert app.p.locator("[data-cd]").count() == 31 and app.p.locator(".calg i").count() == 4  # 1 Oct 2026 is a Thursday
    assert not app.p.is_disabled('[data-cd="2026-10-31"]')
    app.p.click('[data-cd="2026-10-31"]')
    assert total(app) == 77
    app.p.click('[data-cn="-1"]')  # September: nothing recorded
    assert "ספטמבר 2026" in app.p.inner_text(".calh") and total(app) == 0
    assert app.p.locator("[data-cd] span").all_inner_texts() == [""] * 30
    app.p.click('[data-cn="1"]'); app.p.click('[data-cn="1"]')
    assert "נובמבר 2026" in app.p.inner_text(".calh") and app.p.is_disabled('[data-cn="1"]')
    assert app.p.get_attribute('[data-cd="2026-11-26"]', "aria-pressed") == "true"  # clamped back to today


def test_editing_an_expense_from_the_day_panel(app):
    seeded(app)
    open_cal(app, "2026-11-23")
    app.p.click("#calday [data-tx]"); app.p.wait_for_selector("#del")
    app.p.click("#del"); app.p.wait_for_selector("#sheet", state="hidden")
    assert sums(app)[3] == 0


def test_browsing_never_changes_the_data(app):
    seeded(app)
    before = app.state()
    open_cal(app)
    for d in ("2026-11-25", "2026-11-24"):
        app.p.click(f'[data-cd="{d}"]')
    app.p.click('[data-cn="-1"]'); app.p.click('[data-cn="1"]')
    app.p.click("#sheet [data-close]"); app.p.wait_for_selector("#sheet", state="hidden")
    assert app.state() == before


def test_day_views_are_at_least_44px_tall(app):
    seeded(app)
    h = lambda sel: app.p.evaluate("s=>[...document.querySelectorAll(s)].map(e=>e.getBoundingClientRect().height)", sel)
    assert min(h('[data-a="cal"], [data-day]')) >= 44
    open_cal(app)
    assert min(h("#sheet [data-cd], #sheet [data-cn], #sheet .x")) >= 44


def test_empty_app_shows_zero_days_and_calendar_works(app):
    app.open(); app.onboard(); app.tab("list")
    assert sums(app) == [0] * 7
    open_cal(app)
    assert total(app) == 0 and "לא הוצאת כלום" in app.p.inner_text("#caltot")


def test_opening_card_charge_from_onboarding_is_not_a_day_of_spending(app):
    app.open(); app.onboard(card_due="800")  # creates an 'opening' charge dated the 1st of the month
    assert app.p.evaluate("Object.values(__kis.M).flat().some(t=>t.src==='opening')")
    app.tab("list")
    open_cal(app, "2026-11-26")
    app.p.click('[data-cd="2026-11-01"]')
    assert total(app) == 0 and app.p.locator("#calday [data-tx]").count() == 0
    assert app.p.inner_text('[data-cd="2026-11-01"] span').strip() == ""
