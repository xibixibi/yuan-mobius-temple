const {chromium}=require("playwright"),fs=require('node:fs'),path=require("node:path"),{pathToFileURL}=require("node:url");
const {strict:assert}=require('assert');
const root=process.env.SHOWROOM;
const sample=process.argv.includes('--sample');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.QA_EDGE,headless:true,args:['--disable-gpu','--no-first-run','--disable-extensions','--disable-background-networking']});
 try{
 const page=await browser.newPage({viewport:{width:1600,height:1000},deviceScaleFactor:1}),errors=[];
 page.setDefaultTimeout(12000);
 page.on('pageerror',e=>errors.push(String(e))); page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,180))});
 const ready=async()=>{
   await page.waitForFunction(()=>document.querySelector('#stage').getAttribute('aria-busy')==='false');
   assert.equal(await page.locator('#error').isVisible(),false);
   assert.ok(await page.locator('#after').evaluate(i=>i.complete && i.naturalWidth>0));
 };
 const shot=name=>page.screenshot({path:'environment-'+name+'.jpg',type:'jpeg',quality:94,fullPage:true});
 await page.goto(pathToFileURL(path.join(root,'环境图录.html')).href);
 await ready();await page.evaluate(()=>document.fonts.ready);await shot('start');
 assert.equal(await page.locator('#rooms button').count(),15);
 if(!sample) await page.locator('nav a').evaluateAll(items=>items.map(a=>a.getAttribute('href'))).then(links=>{
   for(const u of links)assert.ok(fs.existsSync(path.join(root,u)),u);
 });
 const split=page.locator('#slider');
 const box=await split.boundingBox();
 await page.mouse.move(box.x+box.width*.41,box.y+box.height*.5);
 await page.mouse.down();await page.mouse.move(box.x+box.width*.74,box.y+box.height*.5,{steps:12});await page.mouse.up();
 assert.ok(Math.abs(Number(await split.inputValue())-74)<2);
 const click=async(q)=>{await page.locator(q).click();await ready()};
 await click('#hour [value=Night]');await click('#face [value=B]');await click('#level [value="4"]');
 for(let i=0;i<15;i++){
   await page.locator('#rooms button').nth(i).click();await ready();
   let fn='R'+String(i+1).padStart(2,'0')+'_Night_B_D4_Q3.jpg';
   for(let [id,f] of [['after','高清实机'],['previous','重制前']]){
    assert.equal(await page.locator('#'+id).getAttribute('src'),f+'/'+fn);
    assert.equal(await page.locator('#'+id).evaluate(e=>e.naturalWidth),2560);
   }
 }
 await page.keyboard.press('ArrowRight');await ready();assert.ok((await page.locator('h1').textContent()).includes('寝殿'));
 await click('#views [value=close]');await page.selectOption('#close','Dome');await ready();
 await click('#views [value=clay]');assert.ok((await page.locator('#after').getAttribute('src')).includes('Dome_'));
 await click('#views [value=detail]');await page.selectOption('#close','EastLancet');await ready();
 assert.equal(await page.locator('#preset option').count(),20);
 await page.selectOption('#preset','Night-B-4-5.5');await ready();await shot('detail');
 await page.reload();await ready();assert.ok((await page.locator('#after').getAttribute('src')).includes('_T5p5'));
 await page.locator('#rooms button').nth(5).click();await ready();await click('#views [value=split]');
 await click('#hour [value=Dawn]');await click('#face [value=A]');await click('#level [value="0"]');await shot('chapel');
 await click('#expand');await page.waitForFunction(()=>!!document.fullscreenElement);await page.keyboard.press('f');await page.waitForFunction(()=>!document.fullscreenElement);
 for(const [width,height] of [[1280,720],[390,844],[1920,1080]]){
  await page.setViewportSize({width,height});await page.locator('#rooms button').nth(3).click();await ready();
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),width+' overflow');await shot(width);
 }
 assert.deepEqual(errors,[]);
 console.log('PASS 15 pairs, state switches, draggable seam, detail/clay, time, hash reload, fullscreen and 3 responsive widths');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
