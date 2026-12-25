"""Run with python tests/waitlist.py using Playwright and Chromium. All requests are mocked."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from shutil import which

HTML = Path(__file__).resolve().parents[1] / 'index.html'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=which('chromium'))
    p=b.new_page(viewport={'width':360,'height':740},reduced_motion='reduce')
    p.set_default_timeout(3500)
    errors = []
    p.on('pageerror', lambda error: errors.append(error))
    p.route('**/*',lambda r:r.fulfill(path=str(HTML)) if r.request.url=='http://localhost/' else r.abort())
    p.add_init_script("""window.Telegram={WebApp:{initData:'mock',ready(){},expand(){},onEvent(){}}};
    window.rows=[];window.fetch=async (_,opts)=>{
    let {op,payload}=JSON.parse(opts.body);
    if(op==='book'){rows=[occupied];return Response.json({error:'conflict'},{status:409})}
    if(op==='wait')rows.push({...payload,status:'waiting',userId:'tg-2',id:'2',position:1,end:payload.start+3600000});
    return Response.json({now:Date.parse('2027-01-01T05:00Z'),locale:'ru',userId:'tg-2',rows})};""")
    p.goto('http://localhost/')
    p.wait_for_function("connected && !transitioning")
    ev=p.evaluate
    ev("""async()=>{await start(0);await action('barber:alex');await action('date:2027-01-02');await action('nextdate');
    window.slot=at(draft.date,720);window.occupied={barberId:'alex',start:instant(slot),end:instant(slot)+3600000,status:'active'};rows=[occupied];await tick()}""")
    button=p.locator('.slot button:first-child').filter(has_text='12:00')
    button.click()
    p.wait_for_selector('#wait-form')
    ev("rows=[];tick()")
    assert p.locator('#wait-form button').is_disabled()
    ev('closeSheet()')
    p.wait_for_timeout(300)
    button.click()
    p.locator('[data-action=nexttime]:enabled').click()
    p.fill('#client-name','Test')
    p.fill('#client-phone','+380000000000')
    ev("rows=[occupied];tick()")
    assert p.locator('[data-action^="waitbarber:"]').is_visible()
    ev("rows=[];tick()")
    p.click('button[form=booking-form]')
    p.wait_for_selector('#wait-form')
    assert p.input_value('#wait-client-name')=='Test'
    p.click('#wait-form button')
    p.wait_for_function("current.page==='mine' && state.waits.length===1")
    assert ev('state.waits[0].barberId') == 'alex'
    assert not errors, errors
    print('PASS')
    b.close()
