"""Motion and polish: press feedback, sheet timing and drag-to-dismiss, day swap, first-open intro, reduced motion."""

SEED = """()=>{const m=__kis.M['2026-11']=__kis.M['2026-11']||[];
  for(const [d,a] of [['2026-11-25',45.5],['2026-11-23',100],['2026-11-22',20]])m.push({id:'m'+d,d,amt:a,t:'exp',m:'now',cat:'food',note:'',n:1,c:Date.now(),src:''})}"""


def seeded(app):
    app.open(); app.onboard(); app.p.evaluate(SEED); app.tab("home")


def scale_of(app, sel):
    return app.p.evaluate("""s=>{const t=getComputedStyle(document.querySelector(s)).transform;
      if(t==='none')return 1;return parseFloat(t.slice(7))}""", sel)


def press(app, sel, hold=260):
    box = app.p.locator(sel).bounding_box()
    app.p.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    app.p.mouse.down(); app.p.wait_for_timeout(hold)
    pressed = scale_of(app, sel)
    app.p.mouse.move(box["x"] + box["width"] / 2, 4)  # release away from the element: no click, no side effects
    app.p.mouse.up(); app.p.wait_for_timeout(hold)
    return pressed, scale_of(app, sel)


# ---------- tokens and transitions ----------

def test_easing_tokens_are_defined(app):
    app.open()
    tokens = app.p.evaluate("[getComputedStyle(document.documentElement).getPropertyValue('--ease-out').trim(),getComputedStyle(document.documentElement).getPropertyValue('--ease-drawer').trim()]")
    assert tokens == ["cubic-bezier(.23,1,.32,1)", "cubic-bezier(.32,.72,0,1)"]


def test_nothing_animates_all_properties(app):
    seeded(app)
    app.p.click("#fab"); app.p.wait_for_selector("#save")
    bad = app.p.evaluate("""()=>[...document.querySelectorAll('*')].filter(e=>{const c=getComputedStyle(e);
      return c.transitionProperty.split(',').map(x=>x.trim()).includes('all')&&c.transitionDuration.split(',').some(d=>parseFloat(d)>0)}).map(e=>e.id||e.className||e.tagName)""")
    assert bad == []  # every real transition names its properties (the toast was the last 'all')


# ---------- press feedback ----------

def test_pressable_elements_shrink_slightly_while_pressed_and_spring_back(app):
    seeded(app)
    for sel, lo, hi in [("#fab", .92, .96), ('[data-a="cal"]', .95, .99), ('#dstrip [data-day="2026-11-25"]', .95, .99),
                        ('nav [data-v="more"]', .90, .94)]:
        down, up = press(app, sel)
        assert lo <= down <= hi, (sel, down)
        assert up == 1, (sel, up)


def test_future_days_do_not_react_to_presses(app):
    seeded(app)
    box = app.p.locator('#dstrip [data-day="2026-11-27"]').bounding_box()
    app.p.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2); app.p.mouse.down(); app.p.wait_for_timeout(260)
    assert scale_of(app, '#dstrip [data-day="2026-11-27"]') == 1
    app.p.mouse.up()


def test_selecting_a_day_fades_the_pill_border_instead_of_snapping(app):
    seeded(app)
    d = app.p.evaluate("(()=>{const c=getComputedStyle(document.querySelector('#dstrip .dp'));return [c.transitionProperty,c.transitionDuration]})()")
    assert "border-color" in d[0] and "0.16s" in d[1]


# ---------- bottom sheets ----------

def test_sheet_opens_slow_with_the_ios_curve_and_closes_faster(app):
    seeded(app)
    app.p.click("#fab"); app.p.wait_for_selector("#sheet.on")  # the open state is set on the next frame
    on = app.p.evaluate("(()=>{const c=getComputedStyle(document.querySelector('#sheet'));return [c.transitionDuration,c.transitionTimingFunction]})()")
    assert on[0] == "0.32s" and on[1] == "cubic-bezier(0.32, 0.72, 0, 1)"
    app.p.click("#sheet [data-close]")
    off = app.p.evaluate("(()=>{const c=getComputedStyle(document.querySelector('#sheet'));return [c.transitionDuration,c.transitionTimingFunction]})()")
    assert off[0] == "0.2s" and off[1] == "cubic-bezier(0.23, 1, 0.32, 1)"  # the exit is faster than the entrance
    app.p.wait_for_selector("#sheet", state="hidden")


def drag(app, dy, steps, pause):
    g = app.p.locator("#sheet .grab").bounding_box()
    x, y = g["x"] + g["width"] / 2, g["y"] + g["height"] / 2
    app.p.mouse.move(x, y); app.p.mouse.down()
    for i in range(1, steps + 1):
        app.p.mouse.move(x, y + dy * i / steps)
        if pause:
            app.p.wait_for_timeout(pause)


def sheet_y(app):
    return app.p.evaluate("(()=>{const t=document.querySelector('#sheet').style.transform;return t?parseFloat(t.slice(11)):0})()")


def test_dragging_the_handle_down_closes_the_sheet(app):
    seeded(app)
    app.p.click("#fab"); app.p.wait_for_selector("#save"); app.p.wait_for_timeout(450)
    drag(app, 400, 8, 0)            # a fast flick
    app.p.mouse.up()
    app.p.wait_for_selector("#sheet", state="hidden", timeout=3000)
    assert app.p.evaluate("document.querySelector('#sheet').style.transform") == ""  # no inline leftovers for the next open
    app.p.click("#fab"); app.p.wait_for_selector("#save"); app.p.wait_for_timeout(450)
    assert app.p.is_visible("#save")  # and it opens normally again


def test_sheet_follows_the_finger_and_springs_back_on_a_short_slow_pull(app):
    seeded(app)
    app.p.click("#fab"); app.p.wait_for_selector("#save"); app.p.wait_for_timeout(450)
    drag(app, 60, 6, 70)            # slow and short: ~60px over ~400ms
    assert 40 <= sheet_y(app) <= 62  # follows the pointer while held
    app.p.mouse.up(); app.p.wait_for_timeout(500)
    assert app.p.is_visible("#save") and sheet_y(app) == 0  # springs back, stays open


def test_dragging_up_meets_friction(app):
    seeded(app)
    app.p.click("#fab"); app.p.wait_for_selector("#save"); app.p.wait_for_timeout(450)
    drag(app, -100, 5, 20)
    y = sheet_y(app)
    assert -100 < y < -5 and abs(y) < 40  # moves, but far less than the finger
    app.p.mouse.up(); app.p.wait_for_timeout(500)
    assert sheet_y(app) == 0 and app.p.is_visible("#save")


def test_the_drag_handle_zone_is_a_generous_target(app):
    seeded(app)
    app.p.click("#fab"); app.p.wait_for_selector("#save")
    g = app.p.locator("#sheet .grab").bounding_box()
    assert g["height"] >= 28 and g["width"] >= 300


# ---------- switching days ----------

def test_switching_days_swaps_the_card_in_and_rolls_the_number(app):
    seeded(app)
    app.p.click('#dstrip [data-day="2026-11-23"]'); app.p.wait_for_timeout(500)   # a past day: 100
    assert app.p.evaluate("document.querySelector('#dvday').classList.contains('swapin')")
    values = app.p.evaluate("""()=>new Promise(res=>{const out=[],t0=performance.now();
      document.querySelector('#dstrip [data-day="2026-11-22"]').click();           // 100 -> 20
      const tick=()=>{out.push(document.querySelector('#dvbox .tc-num').textContent);
        if(performance.now()-t0<500)requestAnimationFrame(tick);else res(out)};requestAnimationFrame(tick)})""")
    nums = [float(v.replace("₪", "").replace(",", "").replace("−", "-")) for v in values]
    assert len(set(nums)) >= 3 and max(nums) <= 100 and min(nums) >= 20  # intermediate values between old and new
    assert values[-1] == "₪20"  # settles on the exact figure


def test_number_does_not_roll_between_different_kinds_of_cards(app):
    seeded(app)  # today shows "left to spend", a past day shows "spent": different meaning, so just the swap
    values = app.p.evaluate("""()=>new Promise(res=>{const out=[],t0=performance.now();
      document.querySelector('#dstrip [data-day="2026-11-25"]').click();
      const tick=()=>{out.push(document.querySelector('#dvbox .tc-num').textContent);
        if(performance.now()-t0<400)requestAnimationFrame(tick);else res(out)};requestAnimationFrame(tick)})""")
    assert set(values) == {"₪45.50"}


def test_quick_taps_across_days_never_leave_a_half_rolled_number(app):
    seeded(app)
    app.p.evaluate("""()=>{for(const d of ['2026-11-23','2026-11-22','2026-11-25','2026-11-23'])document.querySelector(`#dstrip [data-day="${d}"]`).click()}""")
    app.p.wait_for_timeout(600)
    assert app.p.inner_text("#dvbox .tc-num") == "₪100" and float(app.p.get_attribute("#dvtot", "data-total")) == 100


# ---------- first open ----------

def test_home_cards_rise_in_only_on_the_first_open(app):
    app.open(); app.onboard()
    names = app.p.evaluate("[...document.querySelectorAll('#app>*')].map(e=>getComputedStyle(e).animationName)")
    assert app.p.evaluate("document.querySelector('#app').classList.contains('intro')") and set(names) == {"rise"}
    delays = app.p.evaluate("[...document.querySelectorAll('#app>*')].slice(0,5).map(e=>parseFloat(getComputedStyle(e).animationDelay))")
    assert delays == sorted(delays) and delays[0] == 0 and 0 < delays[1] <= 0.08 and delays[-1] <= 0.25  # a short stagger
    app.p.wait_for_timeout(1300)
    assert not app.p.evaluate("document.querySelector('#app').classList.contains('intro')")
    assert app.p.evaluate("getComputedStyle(document.querySelector('#daysc')).opacity") == "1"
    app.tab("more"); app.tab("home")  # switching tabs is frequent: no animation
    assert not app.p.evaluate("document.querySelector('#app').classList.contains('intro')")
    assert set(app.p.evaluate("[...document.querySelectorAll('#app>*')].map(e=>getComputedStyle(e).animationName)")) == {"none"}


def test_content_stays_clickable_during_the_intro(app):
    app.open(); app.onboard()
    app.p.click('#dstrip [data-day="2026-11-25"]', timeout=3000)  # no waiting for the animation to end
    assert app.p.get_attribute('#dstrip [data-day="2026-11-25"]', "aria-pressed") == "true"


# ---------- reduced motion ----------

def test_reduced_motion_turns_off_the_intro_swap_roll_and_ring(app):
    app.p.emulate_media(reduced_motion="reduce")
    seeded(app)
    names = app.p.evaluate("[...document.querySelectorAll('#app>*')].map(e=>getComputedStyle(e).animationName)")
    assert set(names) == {"none"}
    assert app.p.evaluate("getComputedStyle(document.querySelector('#dvallow .arc')||document.body).animationName") == "none"
    app.p.click('#dstrip [data-day="2026-11-23"]')
    values = app.p.evaluate("""()=>new Promise(res=>{const out=[],t0=performance.now();
      document.querySelector('#dstrip [data-day="2026-11-22"]').click();
      const tick=()=>{out.push(document.querySelector('#dvbox .tc-num').textContent);
        if(performance.now()-t0<400)requestAnimationFrame(tick);else res(out)};requestAnimationFrame(tick)})""")
    assert set(values) == {"₪20"}  # straight to the new number
    assert app.p.evaluate("getComputedStyle(document.querySelector('#dvday')).animationName") == "none"


def test_reopening_right_after_a_drag_dismiss_is_not_delayed(app):
    seeded(app)
    app.p.click("#fab"); app.p.wait_for_selector("#save"); app.p.wait_for_timeout(450)
    drag(app, 400, 8, 0); app.p.mouse.up()
    app.p.wait_for_selector("#sheet", state="hidden", timeout=3000)
    app.p.click("#fab"); app.p.wait_for_selector("#save")
    app.p.wait_for_timeout(400)
    assert app.p.evaluate("getComputedStyle(document.querySelector('#sheet')).transform") in ("none", "matrix(1, 0, 0, 1, 0, 0)")
