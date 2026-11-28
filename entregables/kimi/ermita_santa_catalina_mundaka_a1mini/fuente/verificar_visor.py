import json, time
from playwright.sync_api import sync_playwright
OUT='/mnt/agents/output/checks'
result={'console_errors':[],'http_errors':[],'views':{},'downloads':{},'performance':{}}
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--use-gl=angle','--use-angle=gl-egl','--enable-webgl','--ignore-gpu-blocklist'],env={'LIBGL_ALWAYS_SOFTWARE':'1','DISPLAY':':99'})
    page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
    page.on('console',lambda msg: result['console_errors'].append(msg.text) if msg.type=='error' else None)
    page.on('response',lambda res: result['http_errors'].append({'url':res.url,'status':res.status}) if res.status>=400 else None)
    page.goto('http://127.0.0.1:4173/',wait_until='networkidle',timeout=90000)
    page.wait_for_function('window.__SCENE_READY__ === true',timeout=90000)
    page.screenshot(path=OUT+'/visor_general.png',full_page=True)
    result['model']=page.evaluate('window.__MODEL_INFO__')
    result['performance']['resources']=page.evaluate("performance.getEntriesByType('resource').length")
    result['performance']['transfer_bytes']=page.evaluate("performance.getEntriesByType('resource').reduce((a,r)=>a+(r.transferSize||0),0)")
    result['performance']['fps_90_frames']=page.evaluate("""async()=>{const t=performance.now();for(let i=0;i<90;i++)await new Promise(requestAnimationFrame);return 90000/(performance.now()-t)}""")
    for name in ['front','rear','detail','general']:
        page.click('#'+name)
        page.wait_for_timeout(600)
        result['views'][name]=page.get_attribute('#'+name,'aria-pressed')
        if name in ('front','rear','detail'):
            page.screenshot(path=OUT+'/visor_ermita_'+name+'.png',full_page=True)
    page.click('#rotate'); result['rotate_on']=page.get_attribute('#rotate','aria-pressed')
    page.click('#rotate'); result['rotate_off']=page.get_attribute('#rotate','aria-pressed')
    href=page.get_attribute('a.download','href')
    response=page.context.request.get('http://127.0.0.1:4173/'+href)
    result['downloads']={'status':response.status,'bytes':len(response.body())}
    page.set_viewport_size({'width':390,'height':844})
    page.reload(wait_until='networkidle')
    page.wait_for_function('window.__SCENE_READY__ === true',timeout=90000)
    page.screenshot(path=OUT+'/visor_movil.png',full_page=True)
    result['mobile']={'scrollWidth':page.evaluate('document.documentElement.scrollWidth'),'innerWidth':page.evaluate('innerWidth'),'scrollHeight':page.evaluate('document.documentElement.scrollHeight'),'innerHeight':page.evaluate('innerHeight')}
    result['page_title']=page.title()
    browser.close()
with open(OUT+'/validacion_visor.json','w') as f: json.dump(result,f,indent=2,ensure_ascii=False)
print(json.dumps(result,indent=2,ensure_ascii=False))
assert not result['console_errors'] and not result['http_errors']
assert result['downloads']['status']==200
assert all(v=='true' for v in result['views'].values())
assert result['rotate_on']=='true' and result['rotate_off']=='false'
assert result['mobile']['scrollWidth']==result['mobile']['innerWidth']
