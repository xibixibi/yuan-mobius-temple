const {chromium}=require("playwright"),fs=require('node:fs'),path=require("node:path"),{pathToFileURL}=require("node:url");
const {strict:assert}=require('assert');
const root=process.env.SHOWROOM;
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.QA_EDGE,headless:true,args:['--disable-gpu','--no-first-run','--disable-extensions','--disable-background-networking']});
 try{
 const tab=await browser.newPage({viewport:{width:1600,height:1000},deviceScaleFactor:1}),errors=[];
 tab.setDefaultTimeout(7500);
 tab.on('pageerror',e=>errors.push(String(e)));tab.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,150))});
 const ready=()=>tab.waitForFunction(()=>document.querySelector('#stage').getAttribute('aria-busy')==='false' && document.querySelector('#leftImg').complete);
 const shot=name=>tab.screenshot({path:'album-'+name+'.jpg',type:'jpeg',quality:89,fullPage:true});
 await tab.goto(pathToFileURL(path.join(root,'灯光图鉴.html')).href);
 await ready();await tab.evaluate(()=>document.fonts.ready);
 await tab.evaluate(async()=>await Promise.all([...document.querySelectorAll('#strip img')].map(i=>i.decode())));await shot('start');
 assert.equal(await tab.locator('#strip button').count(),15);
 if(await tab.locator('#perfInspect').isVisible()){
  await tab.locator('#perfInspect').click();await shot('metrics');
  assert.equal(await tab.locator('#perfBody tbody tr').count(),5);
  assert.equal(await tab.locator('#perfBody .choice td').nth(1).textContent(),JSON.parse(await tab.locator('#perfData').textContent()).data[100][3][0].toFixed(1));
  await tab.keyboard.press('Escape');assert(!(await tab.locator('#perfModal').isVisible()));
 }
 await tab.locator('#mode [data-value=time]').click();await ready();await tab.locator('#split').focus();await tab.keyboard.press("ArrowRight");
 assert.equal(await tab.locator('#split').inputValue(),"51");
 await tab.locator('#time [data-value="1"]').click();await ready();
 await tab.setViewportSize({width:1366,height:768});await shot('split');
 if(await tab.locator('#perfInspect').isVisible()){
  await tab.locator('#perfInspect').click();
  assert.equal(await tab.locator('#perfBody table').count(),2);
  await tab.locator('#perfClose').click();
 }
 await tab.locator('#after').click();await tab.keyboard.press('ArrowLeft');await ready();
 await tab.keyboard.press('t');await tab.keyboard.press(']');await ready();
 assert(decodeURI(await tab.locator('#leftImg').getAttribute('src')).endsWith('R06_Night_B_D1_Q3.jpg'));
 await tab.locator('#mode [data-value=age]').click();await tab.locator('#age [data-value="3"]').click();await ready();
 assert(decodeURI(await tab.locator('#rightImg').getAttribute("src")).endsWith('R06_Night_B_D3_Q3.jpg'));
 await tab.locator('#mode [data-value=face]').click();await ready();
 assert(decodeURI(await tab.locator('#rightImg').getAttribute("src")).endsWith('R06_Night_A_D3_Q3.jpg'));
 await tab.locator('#mode [data-value=upscale]').click();await ready();
 assert(decodeURI(await tab.locator('#rightImg').getAttribute("src")).endsWith('R06_Night_A_D2_Q3_FSR.jpg'));
 assert((await tab.locator('#explain').textContent()).includes('FSR'));
 await tab.locator('#mode [data-value=tier]').click();await ready();await shot('tiers');
 if(await tab.locator('#perfInspect').isVisible()){
  await tab.locator('#perfInspect').click();assert.equal(await tab.locator('#perfBody .choice2').count(),1);
  await tab.locator('#perfClose').click();
 }
 assert(decodeURI(await tab.locator('#leftImg').getAttribute("src")).endsWith('四档/R06_Dawn_A_D2_Q0.jpg'));
 await tab.locator('#qRight [data-value="0"]').click();await ready();
 assert(decodeURI(await tab.locator('#leftImg').getAttribute("src")).endsWith('四档/R06_Dawn_A_D2_Q3.jpg'));
 for(const [sid,label]of [[1,'R01_Night_A'],[6,'R06_Dawn_A'],[15,'R15_Night_B']]){
  await tab.locator('#sample [data-value="'+sid+'"]').click();await ready();
  for(const q of [0,1,2,3]){
    await tab.locator('#qLeft [data-value="'+q+'"]').click();await ready();
    assert(decodeURI(await tab.locator('#leftImg').getAttribute("src")).endsWith('四档/'+label+'_D2_Q'+q+'.jpg'));
    assert.notEqual(await tab.locator('#leftImg').getAttribute("src"),await tab.locator('#rightImg').getAttribute("src"))
  }
 }
 await tab.keyboard.press("ArrowRight");await ready();assert.equal(await tab.locator('#num').textContent(),'R01');
 await tab.locator('#strip button').nth(7).click();await ready();assert.equal(await tab.locator('#num').textContent(),'R08');
 assert.equal(await tab.locator('#mode [data-value=one]').getAttribute('aria-pressed'),'true');
 await tab.locator('#mode [data-value=one]').click();await ready();
 for(const [w,h]of [[1920,1080],[1280,720],[1024,768],[960,640],[768,1024],[390,844],[320,730]]){
  await tab.setViewportSize({width:w,height:h});await tab.waitForFunction(()=>{const a=document.querySelector('#stage'),b=document.querySelector('#frame');return Math.abs(b.clientWidth-Math.min(a.clientWidth,1.6*a.clientHeight))<2.1});
  const stats=await tab.evaluate(()=>{const s=document.querySelector('.side');return [document.documentElement.scrollWidth,s.scrollHeight-s.clientHeight,document.querySelector('#frame').clientHeight,document.querySelector('#frame').clientWidth]});
  console.log(w,stats.join(' / '));assert(stats[0]<=w+1);
  if(w===390||w===1280||w===1024)await shot(String(w));
 }
 await tab.locator('#strip button').last().click();await ready();assert.equal(await tab.locator('#num').textContent(),"R15");
 await tab.locator('#after').click();await ready();assert.equal(await tab.locator('#num').textContent(),"R01");
 if(fs.existsSync(path.join(root,"原版对照"))){
  await tab.setViewportSize({width:1360,height:850});
  await tab.locator('#strip button').nth(5).click();await ready();
  await tab.locator('#mode [data-value=baseline]').click();await ready();
  await tab.locator('#time [data-value="0"]').click();await ready();await tab.locator('#face [data-value="0"]').click();await ready();
  await shot('before');
  assert(decodeURI(await tab.locator('#leftImg').getAttribute('src')).endsWith("原版/05.png"));
  assert(decodeURI(await tab.locator('#rightImg').getAttribute('src')).endsWith("清晨/05.png"));
  assert.equal(await tab.locator('#age button:disabled').count(),5);
  const ratio=await tab.locator('#frame').evaluate(a=>a.clientWidth/a.clientHeight);assert(Math.abs(ratio-16/9)<.01);
  await tab.keyboard.press('d');await tab.keyboard.press('t');await ready();
  assert(decodeURI(await tab.locator('#rightImg').getAttribute('src')).endsWith("深夜/20.png"));
  await tab.locator('#mode [data-value=one]').click();await ready();
 }
 if(process.argv.includes('full')){
  for(const b of await tab.locator('[data-movie]').all()){
   await b.click();await tab.waitForFunction(()=>document.querySelector('#clip').readyState>=2);
   console.log('Video',await tab.locator('video').evaluate(v=>[v.duration,v.videoWidth,v.videoHeight]));
   if(await b.getAttribute('data-movie')==='灯光巡礼'){
    assert.equal(await tab.locator('#cueSelect option').count(),21);
    await tab.locator('video').evaluate(v=>v.pause());
    await tab.selectOption('#cueSelect','17');
    await tab.waitForFunction(()=>Math.abs(document.querySelector('#clip').currentTime-59.5)<.03);
    await tab.locator('#cuePrev').click();await tab.locator('#cueNext').click();
    await tab.waitForFunction(()=>document.querySelector('#clip').readyState>=2);
    await shot('tour');
    await tab.locator('#goStill').click();await ready();
    assert(decodeURI(await tab.locator('#leftImg').getAttribute('src')).endsWith('R14_Night_B_D3_Q3.jpg'))
   }else{
    assert.equal(await tab.locator('#cueSelect option').count(),10);
    assert(!(await tab.locator('#goStill').isVisible()));
    await tab.keyboard.press("Escape");
   }
  }
  for(const a of await tab.locator('a[href]').all()){
    let href=await a.getAttribute('href');if(!href.startsWith('#'))assert(fs.existsSync(path.join(root,decodeURIComponent(href.replace(/^.*\/灯光图鉴.html/,"")))),href);
  }
 }
 console.log('Errors',errors.slice(0,4));
 assert.equal(errors.length,0);console.log("GALLERY PASS")
 }finally{await browser.close()}
})().catch(e=>{console.log(e);process.exitCode=1})