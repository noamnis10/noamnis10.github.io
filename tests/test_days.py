"""Spending by day: the swipeable day strip on the transactions tab and the calendar with a day picker.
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

STRIP = "#dstrip"


def seeded(app):
    app.open(); app.onboard()
    app.p.evaluate(SEED)
    app.tab("home")
    app.p.wait_for_selector("#daysc")


def pill(day):
    return f'{STRIP} [data-day="{day}"]'


def pressed(app, day):
    return app.p.get_attribute(pill(day), "aria-pressed") == "true"


def panel_total(app):
    return float(app.p.get_attribute("#dvtot", "data-total"))


def open_cal(app):
    app.p.click('[data-a="cal"]')
    app.p.wait_for_selector("#sheet .calg")


def total(app):
    return float(app.p.get_attribute("#caltot", "data-total"))


def strip_box(app):
    return app.p.evaluate("""()=>{const r=e=>{const b=e.getBoundingClientRect();return {l:b.left,r:b.right,w:b.width,h:b.height}};
      const s=document.querySelector('#dstrip');return {strip:r(s),sel:r(s.querySelector('.dp.sel')),sl:s.scrollLeft,sw:s.scrollWidth,cw:s.clientWidth}}""")


# ---------- the day strip ----------

def test_strip_shows_weekday_number_and_a_dot_for_days_with_spending(app):
    seeded(app)
    assert pressed(app, "2026-11-26")  # today is selected
    assert app.p.inner_text(f'{pill("2026-11-25")} .wd') == "ד׳" and app.p.inner_text(f'{pill("2026-11-25")} .dn') == "25"  # Wednesday
    assert app.p.inner_text(f'{pill("2026-11-26")} .wd') == "ה׳"
    cls = lambda d: app.p.get_attribute(pill(d), "class")
    for d in ("2026-11-26", "2026-11-25", "2026-11-23", "2026-11-22", "2026-11-01", "2026-10-31"):
        assert "has" in cls(d).split(), d
    for d in ("2026-11-24", "2026-11-21", "2026-11-20"):
        assert "has" not in cls(d).split(), d  # no spending (the income on the 25th never marks a day)
    assert app.p.inner_text(f'{pill("2026-11-01")} .mo').strip() and app.p.inner_text(f'{pill("2026-11-02")} .mo').strip() == ""  # month label on the 1st


def test_future_days_are_dimmed_and_disabled(app):
    seeded(app)
    pills = app.p.locator(f"{STRIP} .dp")
    last = pills.nth(pills.count() - 1).get_attribute("data-day")
    assert last == "2026-12-03"  # a week ahead
    for d in ("2026-11-27", "2026-12-03"):
        assert app.p.is_disabled(pill(d))
    assert not app.p.is_disabled(pill("2026-11-26"))


def test_today_is_centered_on_open_and_older_days_are_reachable_by_swiping(app):
    seeded(app)
    b = strip_box(app)
    assert b["sw"] > b["cw"] + 100  # a horizontal scroller, with more days than fit
    assert abs((b["sel"]["l"] + b["sel"]["r"]) / 2 - (b["strip"]["l"] + b["strip"]["r"]) / 2) < b["sel"]["w"]
    first = app.p.locator(f"{STRIP} .dp").first.get_attribute("data-day")
    assert first == "2026-10-28"  # at least 30 days back
    visible = lambda d: app.p.evaluate("d=>{const s=document.querySelector('#dstrip').getBoundingClientRect(),e=document.querySelector(`#dstrip [data-day=\"${d}\"]`).getBoundingClientRect();return e.left>=s.left-1&&e.right<=s.right+1}", d)
    assert not visible(first)
    top = app.p.evaluate("document.querySelector('#dstrip').getBoundingClientRect().top")
    app.p.mouse.move(b["strip"]["l"] + b["strip"]["w"] / 2, top + b["strip"]["h"] / 2)
    before = strip_box(app)["sl"]
    app.p.mouse.wheel(400, 0)
    app.p.wait_for_timeout(300)
    after = strip_box(app)["sl"]
    assert after != before  # swiping scrolls the strip
    app.p.evaluate("document.querySelector('#dstrip').scrollLeft=0")  # far end of the strip: the oldest day (right edge in RTL)
    assert visible(first)


def test_strip_reaches_back_to_the_oldest_recorded_day(app):
    seeded(app)
    app.p.evaluate("()=>{(__kis.M['2026-08']=__kis.M['2026-08']||[]).push({id:'old',d:'2026-08-01',amt:9,t:'exp',m:'now',cat:'food',note:'',n:1,c:1,src:''})}")
    app.tab("home"); app.p.wait_for_selector("#daysc")
    assert app.p.locator(f"{STRIP} .dp").first.get_attribute("data-day") == "2026-08-01"
    app.p.click(pill("2026-08-01"))  # scroll it into view first, like a user would
    assert panel_total(app) == 9


def test_tapping_a_day_shows_how_much_was_spent_that_day(app):
    seeded(app)
    assert panel_total(app) == 50 and app.p.locator("#dvday [data-tx]").count() == 2
    before = strip_box(app)["sl"]
    app.p.click(pill("2026-11-25"))
    assert pressed(app, "2026-11-25") and not pressed(app, "2026-11-26")
    assert panel_total(app) == 45.5 and "הכנסות" in app.p.inner_text("#dvday")
    assert app.p.locator("#dvday [data-tx]").count() == 2  # the expense and the income are both listed
    assert strip_box(app)["sl"] == before  # picking a day does not move the strip
    assert "אתמול" in app.p.inner_text("#dvhead")
    app.p.click(pill("2026-11-24"))
    assert panel_total(app) == 0 and "לא הוצאת כלום" in app.p.inner_text("#dvtot")
    app.p.click(pill("2026-11-23"))
    assert panel_total(app) == 100 and "לפני 3 ימים" in app.p.inner_text("#dvhead")
    app.p.click(pill("2026-11-01"))
    assert panel_total(app) == 1800  # fixed bills count


def test_selection_survives_leaving_and_returning_to_the_tab(app):
    seeded(app)
    app.p.click(pill("2026-11-23"))
    app.tab("home")
    assert pressed(app, "2026-11-23") and panel_total(app) == 100


def test_adding_an_expense_for_yesterday_updates_yesterday(app):
    app.open(); app.onboard()
    app.p.click("#fab"); app.p.wait_for_selector("#save")
    for ch in "45":
        app.p.click(f'.pad [data-k="{ch}"]')
    app.p.click('[data-d="2026-11-25"]'); app.p.click("#save"); app.p.wait_for_selector("#sheet", state="hidden")
    app.tab("home")
    assert "has" in app.p.get_attribute(pill("2026-11-25"), "class").split()
    app.p.click(pill("2026-11-25"))
    assert panel_total(app) == 45


def test_installment_purchase_counts_in_full_on_the_day_it_was_made(app):
    app.open(); app.onboard()
    app.add("1200", "shop", installments=6)
    app.tab("home")
    assert panel_total(app) == 1200


def test_transactions_tab_is_just_the_list_and_search(app):
    seeded(app)
    app.tab("list")
    assert app.p.locator("#daysc").count() == 0 and app.p.locator("#dstrip").count() == 0
    app.p.fill("#q", "45")
    assert app.p.locator("#lres [data-tx]").count() >= 1


def test_empty_app_selects_today_with_no_spending(app):
    app.open(); app.onboard(); app.tab("home")
    assert pressed(app, "2026-11-26") and panel_total(app) == 0 and "הוצאת היום" in app.p.inner_text("#dvtot")
    assert app.p.locator(f"{STRIP} .dp.has").count() == 0
    open_cal(app)
    assert total(app) == 0 and "לא הוצאת כלום" in app.p.inner_text("#caltot")


def test_opening_card_charge_from_onboarding_is_not_a_day_of_spending(app):
    app.open(); app.onboard(card_due="800")  # creates an 'opening' charge dated the 1st of the month
    assert app.p.evaluate("Object.values(__kis.M).flat().some(t=>t.src==='opening')")
    app.tab("home")
    assert "has" not in app.p.get_attribute(pill("2026-11-01"), "class").split()
    app.p.click(pill("2026-11-01"))
    assert panel_total(app) == 0 and app.p.locator("#dvday [data-tx]").count() == 0
    open_cal(app)
    app.p.click('[data-cd="2026-11-01"]')
    assert total(app) == 0 and app.p.locator("#calday [data-tx]").count() == 0
    assert app.p.inner_text('[data-cd="2026-11-01"] span').strip() == ""


def test_editing_an_expense_from_the_strip_panel(app):
    seeded(app)
    app.p.click(pill("2026-11-23"))
    app.p.click("#dvday [data-tx]"); app.p.wait_for_selector("#del")
    app.p.click("#del"); app.p.wait_for_selector("#sheet", state="hidden")
    assert panel_total(app) == 0 and "has" not in app.p.get_attribute(pill("2026-11-23"), "class").split()


# ---------- calendar ----------

def test_calendar_shows_month_grid_with_daily_amounts(app):
    seeded(app)
    open_cal(app)
    assert "נובמבר 2026" in app.p.inner_text(".calh")
    assert app.p.locator("[data-cd]").count() == 30
    assert app.p.locator(".calg i").count() == 0  # 1 Nov 2026 is a Sunday: no leading blanks
    assert app.p.get_attribute('[data-cd="2026-11-26"]', "aria-pressed") == "true"  # starts on the day picked in the strip
    amount = lambda d: app.p.inner_text(f'[data-cd="{d}"] span').strip()
    assert amount("2026-11-26") == "50" and amount("2026-11-22") == "20" and amount("2026-11-24") == ""
    assert amount("2026-11-01") == "1.8K"
    assert all(app.p.is_disabled(f'[data-cd="2026-11-{d}"]') for d in (27, 28, 29, 30))  # future days
    assert "סה\"כ בחודש" in app.p.inner_text("#calsum")


def test_picking_a_day_in_the_calendar_shows_that_day(app):
    seeded(app)
    open_cal(app)
    assert total(app) == 50 and app.p.locator("#calday [data-tx]").count() == 2
    app.p.click('[data-cd="2026-11-25"]')
    assert total(app) == 45.5 and "הכנסות" in app.p.inner_text("#calday")
    app.p.click('[data-cd="2026-11-24"]')
    assert total(app) == 0 and "לא הוצאת כלום" in app.p.inner_text("#caltot")
    assert app.p.locator("#calday [data-tx]").count() == 0
    app.p.click('[data-cd="2026-11-01"]')
    assert total(app) == 1800


def test_calendar_opens_on_the_picked_day_and_keeps_the_strip_in_sync(app):
    seeded(app)
    app.p.click(pill("2026-11-23"))
    open_cal(app)
    assert app.p.get_attribute('[data-cd="2026-11-23"]', "aria-pressed") == "true" and total(app) == 100
    app.p.click('[data-cd="2026-11-22"]')
    app.p.click("#sheet [data-close]"); app.p.wait_for_selector("#sheet", state="hidden")
    assert pressed(app, "2026-11-22") and not pressed(app, "2026-11-23") and panel_total(app) == 20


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


def test_browsing_never_changes_the_data(app):
    seeded(app)
    before = app.state()
    for d in ("2026-11-25", "2026-11-24", "2026-11-01"):
        app.p.click(pill(d))
    app.p.evaluate("document.querySelector('#dstrip').scrollLeft=0")
    open_cal(app)
    app.p.click('[data-cd="2026-11-23"]'); app.p.click('[data-cn="-1"]'); app.p.click('[data-cn="1"]')
    app.p.click("#sheet [data-close]"); app.p.wait_for_selector("#sheet", state="hidden")
    assert app.state() == before


def test_day_views_are_at_least_44px_tall(app):
    seeded(app)
    h = lambda sel: app.p.evaluate("s=>[...document.querySelectorAll(s)].map(e=>e.getBoundingClientRect().height)", sel)
    assert min(h('[data-a="cal"]')) >= 44
    assert min(h("#dstrip .dp:not(:disabled)")) >= 44
    open_cal(app)
    assert min(h("#sheet [data-cd], #sheet [data-cn], #sheet .x")) >= 44


# ---------- today leads with "allowed today" ----------

def test_today_shows_how_much_is_allowed_like_the_home_hero(app):
    app.open(); app.onboard(); app.tab("home")
    box = "#dvallow"
    assert app.p.is_visible(box) and "מותר לך להוציא היום" in app.p.inner_text(box)
    c = app.calc()
    assert float(app.p.get_attribute(box, "data-safe")) == c["safe"] == 45
    assert "₪45" in app.p.inner_text(f"{box} .tc-num") and "תקציב יומי" in app.p.inner_text(f"{box} .tc-stats")
    assert app.p.get_attribute(box, "data-st") == c["st"] == "ok"
    assert "הוצאת היום" in app.p.inner_text("#dvtot") and "₪0" in app.p.inner_text("#dvtot")  # spent so far, in the key figures


def test_allowed_amount_matches_home_and_follows_spending(app):
    app.open(); app.onboard()
    app.add("30", "food")
    app.tab("home")
    assert float(app.p.get_attribute("#dvallow", "data-safe")) == app.calc()["safe"] == 15
    assert "₪15" in app.p.inner_text("#dvallow .tc-num")
    assert "הוצאת" in app.p.inner_text("#dvtot") and panel_total(app) == 30


def test_allowed_block_takes_the_status_colour(app):
    app.open(); app.onboard()
    app.add("1200", "shop")  # more than is free
    app.tab("home")
    assert app.p.get_attribute("#dvallow", "data-st") == "bad"
    assert "bad" in app.p.get_attribute("#dvallow", "class").split()
    assert "₪0" in app.p.inner_text("#dvallow .tc-num")


def test_other_days_and_the_calendar_show_what_was_spent_instead(app):
    seeded(app)
    assert app.p.locator("#dvallow").count() == 1
    app.p.click(pill("2026-11-25"))
    assert app.p.locator("#dvallow").count() == 0 and "הוצאת" in app.p.inner_text("#dvtot")
    app.p.click(pill("2026-11-26"))
    assert app.p.locator("#dvallow").count() == 1  # back on today
    open_cal(app)
    assert app.p.locator("#calallow").count() == 0 and "הוצאת" in app.p.inner_text("#caltot")


# ---------- the card: ring, delta vs yesterday, plain sentence ----------

def ring(app):
    return app.p.evaluate("""()=>{const r=document.querySelector('#dvallow .tc-ring'),a=r.querySelector('.arc');
      return {pct:r.querySelector('.rc b').textContent,label:r.getAttribute('aria-label'),
        arc:a?{off:parseFloat(a.style.strokeDashoffset),c:parseFloat(a.style.strokeDasharray)}:null}}""")


def test_ring_shows_how_much_of_todays_budget_is_used(app):
    app.open(); app.onboard(); app.tab("home")
    r = ring(app)
    assert r["pct"] == "0%" and r["arc"] is None and "0 אחוז" in r["label"]  # nothing used: no arc, not even a dot
    app.add("30", "food"); app.tab("home")
    r = ring(app)
    assert r["pct"] == "67%" and "67 אחוז" in r["label"]  # 30 of 45
    assert abs(r["arc"]["off"] - r["arc"]["c"] * (1 - 30 / 45)) < 0.5
    app.add("100", "shop"); app.tab("home")
    r = ring(app)
    assert r["pct"] == "100%" and abs(r["arc"]["off"]) < 0.01  # over budget: full ring, never more


def test_message_follows_the_status(app):
    app.open(); app.onboard(); app.tab("home")
    msg = lambda: app.p.inner_text("#dvallow .tc-msg")
    assert "עוד לא הוצאת היום" in msg()
    app.add("30", "food"); app.tab("home")
    assert "בתוך התקציב" in msg()
    app.add("1200", "shop"); app.tab("home")
    assert "אין כרגע כסף פנוי" in msg()
    assert not any(ch in app.p.inner_text("#dvallow") for ch in "—–")  # no em or en dashes in the copy


def test_delta_compares_with_the_day_before(app):
    seeded(app)
    today = app.p.inner_text("#dvallow .tc-delta")
    assert "עד עכשיו" in today and "₪4.50" in today and "יותר מאתמול" in today  # 50 vs 45.5
    assert "more" in app.p.get_attribute("#dvallow .tc-delta", "class").split()
    app.p.click(pill("2026-11-23"))   # 100 vs 20 the day before
    assert "₪80 יותר מהיום שלפני" in app.p.inner_text("#dvday .tc-delta")
    app.p.click(pill("2026-11-24"))   # nothing vs 100
    delta = app.p.inner_text("#dvday .tc-delta")
    assert "₪100 פחות מהיום שלפני" in delta and "good" in app.p.get_attribute("#dvday .tc-delta", "class").split()
    app.p.click(pill("2026-11-20"))   # nothing on both days: no line
    assert app.p.locator("#dvday .tc-delta").count() == 0


def test_past_days_use_the_same_card_without_the_ring(app):
    seeded(app)
    app.p.click(pill("2026-11-25"))
    assert app.p.locator("#dvday .tc.past").count() == 1 and app.p.locator("#dvday .tc-ring").count() == 0
    assert "₪45.50" in app.p.inner_text("#dvday .tc-num") and "הוצאת ביום" in app.p.inner_text("#dvtot")
    app.p.click(pill("2026-11-26"))
    assert app.p.locator("#dvday .tc-ring").count() == 1 and app.p.locator("#dvday .tc.past").count() == 0


def test_card_text_never_overflows_on_a_small_phone(app):
    app.p.set_viewport_size({"width": 320, "height": 640})
    seeded(app)
    app.p.evaluate("()=>{(__kis.M['2026-11']).push({id:'big',d:'2026-11-26',amt:123456,t:'exp',m:'now',cat:'shop',note:'',n:1,c:1,src:''})}")
    app.tab("home")
    over = app.p.evaluate("""()=>[...document.querySelectorAll('#dvallow *')].filter(e=>{const r=e.getBoundingClientRect(),p=document.querySelector('#dvallow').getBoundingClientRect();
      return r.width>0&&(r.left<p.left-1||r.right>p.right+1)}).map(e=>e.className||e.tagName)""")
    assert over == []
    assert app.p.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
