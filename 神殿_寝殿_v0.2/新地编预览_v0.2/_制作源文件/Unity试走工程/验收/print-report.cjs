// Usage: node print-report.cjs <release-folder> [path-to-msedge-or-chrome]
const {chromium}=require("playwright");
const fs=require("node:fs"),path=require("node:path"),{pathToFileURL}=require("node:url");
const root=path.resolve(process.argv[2]||process.env.SHOWROOM||".");
const src=path.join(root,"验收","灯光验收报告.html");
const target=src.replace(/\.html$/i,".pdf");
const engine=process.argv[3]||process.env.QA_EDGE;
(async()=>{
 const browser=await chromium.launch({executablePath:engine||undefined,headless:true,
  args:["--disable-gpu","--no-first-run","--disable-extensions","--disable-background-networking"]});
 try {
  const tab=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
  const errors=[];
  tab.on("pageerror",e=>errors.push(e.message));
  tab.on("requestfailed",e=>errors.push(e.url()));
  await tab.emulateMedia({media:"print"});
  await tab.goto(pathToFileURL(src).href,{waitUntil:"load",timeout:60000});
  const stats=await tab.evaluate(async()=>{
   await document.fonts.ready;
   await Promise.all([...document.images].map(img=>img.decode()));
   return [...document.querySelectorAll(".page")].map(p=>{
    const block=p.querySelector("article"),foot=p.querySelector("footer");
    const overflow=[...block.querySelectorAll("table,div,figure,h2,p")].filter(n=>n.clientWidth>0&&n.scrollWidth>n.clientWidth+2);
    return {page:p.dataset.p,space:Math.round(foot.getBoundingClientRect().top-block.getBoundingClientRect().bottom),
            spill:overflow.map(e=>[e.className,e.scrollWidth-e.clientWidth,e.textContent.slice(0,16)])};
   })
  });
  console.log("bottom margin",stats.map(x=>x.space).join(" / "));
  if(errors.length)throw new Error(JSON.stringify(errors));
  const problem=stats.filter(x=>x.space<6||x.spill.length);
  if(problem.length)throw new Error("layout: "+JSON.stringify(problem));
  await tab.pdf({path:target,printBackground:true,preferCSSPageSize:true,tagged:true,outline:true,timeout:100000});
  console.log(stats.length,"pages,",fs.statSync(target).size,"bytes");
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
