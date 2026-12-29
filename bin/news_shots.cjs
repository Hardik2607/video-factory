const fs=require('node:fs'),path=require('node:path');
const home=process.env.HOME, dir=process.argv[2];
const pw=fs.globSync(home+'/.npm/_npx/*/node_modules/playwright').sort().at(-1);
const {chromium}=require(pw||'playwright');
const exe=fs.globSync(home+'/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell').sort().at(-1);
(async()=>{
 const browser=await chromium.launch({executablePath:exe,chromiumSandbox:true});
 const stories=JSON.parse(fs.readFileSync(path.join(dir,'edition.json'))).stories;
 const shots=[];
 for(const [i,s] of stories.entries()){
  const page=await browser.newPage({viewport:{width:1440,height:900},acceptDownloads:false,serviceWorkers:'block'});
  try {
   const r=await page.goto(s.url,{waitUntil:'domcontentloaded',timeout:22000});
   if(!r.ok()||/just a moment|access denied|captcha/i.test(await page.title()))throw Error('Blocked or HTTP '+r.status());
   await page.waitForTimeout(1300);
   const files=[];
   for(const name of ['opening','detail']){
    if(name==='detail'){
     const moved=await page.evaluate(()=>{window.scrollBy(0,690);return document.documentElement.scrollHeight>innerHeight+100});
     if(!moved)break;
     await page.waitForTimeout(650);
    }
    const file=String(i+1).padStart(2,'0')+'-'+name+'.png';
    await page.screenshot({path:path.join(dir,file),animations:'disabled',timeout:12000});
    files.push(file);
   }
   shots.push({files,url:page.url(),time:new Date().toISOString(),title:await page.title()});
  }catch(e){shots.push({error:e.message.slice(0,240)})}
  finally{await page.close()}
 }
 fs.writeFileSync(path.join(dir,'shots.json'),JSON.stringify(shots,null,2));
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
