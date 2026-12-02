from playwright.sync_api import sync_playwright
import json,time
OUT='/mnt/agents/output/modelo/informes'
report={}
with sync_playwright() as p:
    args=['--no-sandbox','--disable-gpu-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']
    browser=p.chromium.launch(headless=True,args=args)
    page=browser.new_page(viewport={'width':1440,'height':1000})
    console=[]; errors=[]; failed=[]
    page.on('console',lambda m: console.append({'type':m.type,'text':m.text}))
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('requestfailed',lambda r: failed.append(r.url))
    start=time.time()
    page.goto('http://127.0.0.1:4174/',wait_until='networkidle',timeout=120000)
    page.wait_for_function('window.__SCENE_READY__ === true',timeout=120000)
    initial=page.evaluate('window.__galeon.getState()')
    stages=[]
    for i in range(14):
        page.evaluate('(i)=>window.__galeon.selectStep(i)',i)
        page.click('#play-step')
        page.wait_for_timeout(120)
        during=page.evaluate('window.__galeon.getState()')
        page.wait_for_function('window.__galeon.getState().animating === false',timeout=10000)
        after=page.evaluate('window.__galeon.getState()')
        stages.append({'index':i,'during':during['animating'],'after':after['animating'],'step':after['currentStep']})
    page.click('#previous'); prev=page.evaluate('window.__galeon.getState().currentStep')
    page.wait_for_timeout(1600)
    page.click('#next'); nxt=page.evaluate('window.__galeon.getState().currentStep')
    page.wait_for_timeout(1600)
    page.click('#assembled')
    page.click('[data-view="stern"]'); page.wait_for_timeout(300)
    page.locator('#viewport').screenshot(path=OUT+'/visor_02_popa.png')
    perf=page.evaluate('''async () => {
      const samples=[]; let last=performance.now();
      for(let i=0;i<45;i++) await new Promise(resolve=>requestAnimationFrame(t=>{samples.push(t-last);last=t;resolve();}));
      samples.shift(); samples.sort((a,b)=>a-b);
      return {medianFrameMs:samples[Math.floor(samples.length/2)],approxFps:1000/(samples.reduce((a,b)=>a+b,0)/samples.length)};
    }''')
    report['interactive']={'initial':initial,'stages':stages,'previous':prev,'next':nxt,'performanceSwiftshader':perf,'loadSeconds':round(time.time()-start,2),'console':console,'pageErrors':errors,'requestFailed':failed}
    mobile=browser.new_page(viewport={'width':375,'height':812},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile_errors=[]
    mobile.on('pageerror',lambda e: mobile_errors.append(str(e)))
    mobile.goto('http://127.0.0.1:4174/?capture',wait_until='networkidle',timeout=120000)
    mobile.wait_for_function('window.__SCENE_READY__ === true',timeout=120000)
    mobile_metrics=mobile.evaluate('({viewport:innerWidth,documentWidth:document.documentElement.scrollWidth,bodyWidth:document.body.scrollWidth,ready:window.__SCENE_READY__,parts:window.__galeon.getState().parts})')
    mobile.screenshot(path=OUT+'/visor_movil_inicio.png',full_page=False)
    mobile.locator('#visor').scroll_into_view_if_needed(); mobile.wait_for_timeout(300)
    mobile.screenshot(path=OUT+'/visor_movil_modelo.png',full_page=False)
    report['mobile']={'metrics':mobile_metrics,'errors':mobile_errors}
    open(OUT+'/validacion_interaccion_visor.json','w').write(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    browser.close()
