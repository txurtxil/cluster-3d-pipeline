from playwright.sync_api import sync_playwright
import json, time
OUT='/mnt/agents/output/modelo/informes'
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=['--no-sandbox','--disable-gpu-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
    console=[]; errors=[]; failed=[]
    page.on('console',lambda m: console.append({'type':m.type,'text':m.text}))
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('requestfailed',lambda r: failed.append({'url':r.url,'failure':r.failure}))
    start=time.time()
    page.goto('http://127.0.0.1:4174/?capture',wait_until='networkidle',timeout=120000)
    page.wait_for_function('window.__SCENE_READY__ === true || window.__SCENE_ERROR__',timeout=120000)
    state=page.evaluate('({ready:window.__SCENE_READY__,error:window.__SCENE_ERROR__,stats:window.__MODEL_STATS__,state:window.__galeon?.getState()})')
    page.locator('.viewer-section').screenshot(path=OUT+'/visor_01_estribor.png')
    # Real controls: stern, top, exploded, guided stage, search/focus and assembled.
    page.click('[data-view="stern"]'); page.wait_for_timeout(500)
    page.locator('#viewport').screenshot(path=OUT+'/visor_02_popa.png')
    page.click('[data-view="top"]'); page.wait_for_timeout(500)
    page.locator('#viewport').screenshot(path=OUT+'/visor_03_cubierta.png')
    page.click('#exploded'); page.wait_for_timeout(500)
    exploded=page.evaluate('window.__galeon.getState()')
    page.locator('.viewer-section').screenshot(path=OUT+'/visor_04_despiece.png')
    page.locator('.step-button').nth(7).click(); page.wait_for_timeout(500)
    stage=page.evaluate('window.__galeon.getState()')
    page.fill('#part-search','Palo mayor'); page.wait_for_timeout(200)
    options=page.locator('#part-results option').all_text_contents()
    if options:
        page.locator('#part-results option').first.click()
        page.wait_for_timeout(300)
    selected=page.evaluate('window.__galeon.getState()')
    page.click('#assembled'); page.wait_for_timeout(300)
    final=page.evaluate('window.__galeon.getState()')
    # Check downloads and page overflow.
    links=page.eval_on_selector_all('.download-list a','els=>els.map(e=>({href:e.href,text:e.innerText}))')
    downloads=[]
    for link in links:
        response=page.request.head(link['href'])
        downloads.append({'url':link['href'],'status':response.status,'bytes':response.headers.get('content-length')})
    gallery=[]
    images=page.locator('.render-grid img')
    for i in range(images.count()):
        image=images.nth(i); image.scroll_into_view_if_needed()
        page.wait_for_function('(img)=>img.complete && img.naturalWidth>0',arg=image.element_handle(),timeout=30000)
        gallery.append(image.evaluate('img=>({src:img.getAttribute("src"),width:img.naturalWidth,height:img.naturalHeight})'))
    responsive=[]
    for width in (375,768,1024,1440):
        page.set_viewport_size({'width':width,'height':1000}); page.wait_for_timeout(150)
        responsive.append(page.evaluate('''() => ({width:innerWidth,documentWidth:document.documentElement.scrollWidth,smallControls:[...document.querySelectorAll('button,input,select')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&(r.height<44||r.width<44)}).length})'''))
    page.set_viewport_size({'width':1440,'height':1000})
    metrics=page.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,resources:performance.getEntriesByType("resource").length,transfer:performance.getEntriesByType("resource").reduce((a,r)=>a+(r.transferSize||0),0)})')
    metrics['loadSeconds']=round(time.time()-start,2)
    report={'state':state,'exploded':exploded,'stage':stage,'selected':selected,'final':final,'searchOptions':options,'downloads':downloads,'gallery':gallery,'responsive':responsive,'metrics':metrics,'console':console,'pageErrors':errors,'requestFailed':failed}
    open(OUT+'/validacion_visor.json','w').write(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    browser.close()
