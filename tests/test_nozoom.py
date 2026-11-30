"""Zooming is switched off: no pinch, no double-tap zoom, and no zoom-on-focus in form fields."""


def test_viewport_forbids_scaling(app):
    app.open()
    content = app.p.get_attribute('meta[name="viewport"]', "content")
    assert "user-scalable=no" in content and "maximum-scale=1" in content and "initial-scale=1" in content
    assert "viewport-fit=cover" in content  # the safe-area setup is kept


def test_touch_action_allows_only_panning(app):
    app.open(); app.onboard(); app.tab("list")
    ta = app.p.evaluate("[getComputedStyle(document.documentElement).touchAction,getComputedStyle(document.body).touchAction]")
    assert ta == ["pan-x pan-y", "pan-x pan-y"]  # pinch-zoom and double-tap zoom are not in the list


def test_safari_pinch_gesture_events_are_cancelled(app):
    app.open()
    res = app.p.evaluate("""()=>['gesturestart','gesturechange','gestureend'].map(t=>{
      const e=new Event(t,{cancelable:true,bubbles:true});document.body.dispatchEvent(e);return e.defaultPrevented})""")
    assert res == [True, True, True]


def test_scrolling_and_the_day_strip_still_work(app):
    app.open(); app.onboard(); app.tab("home")
    assert app.p.evaluate("document.querySelector('#dstrip').scrollWidth > document.querySelector('#dstrip').clientWidth")
    app.p.evaluate("document.querySelector('#dstrip').scrollLeft=0")  # horizontal panning is unaffected
    app.p.evaluate("window.scrollTo(0,200)")
    assert app.p.evaluate("window.scrollY") > 0 or app.p.evaluate("document.documentElement.scrollHeight <= window.innerHeight")


def test_form_fields_are_16px_so_ios_does_not_zoom_on_focus(app):
    app.open(); app.onboard()
    sizes = lambda: app.p.evaluate("[...document.querySelectorAll('input:not([type=checkbox]):not([type=file]):not(.hide),textarea,select')].filter(e=>e.offsetParent!==null||e.closest('#sheet')).map(e=>[e.tagName+'#'+e.id,parseFloat(getComputedStyle(e).fontSize)])")
    seen = []
    app.tab("list"); seen += sizes()                                   # search
    app.p.click("#fab"); app.p.wait_for_selector("#save"); seen += sizes()  # note field
    app.p.click("#sheet [data-close]"); app.p.wait_for_selector("#sheet", state="hidden")
    app.tab("plan"); app.p.click('[data-a="add-bill"]'); app.p.wait_for_selector("#fsave"); seen += sizes()  # forms
    app.p.click("#sheet [data-close]"); app.p.wait_for_selector("#sheet", state="hidden")
    app.tab("more"); app.p.click('[data-a="bk"]'); app.p.wait_for_selector("#bt"); seen += sizes()  # backup textarea
    app.p.click("#sheet [data-close]"); app.p.wait_for_selector("#sheet", state="hidden")
    app.p.click('[data-a="rs"]'); app.p.wait_for_selector("#rt"); seen += sizes()  # restore textarea
    assert len(seen) >= 6 and all(px >= 16 for _, px in seen), [x for x in seen if x[1] < 16]
