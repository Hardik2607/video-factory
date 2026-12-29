// Run only after closing the dedicated browser. No credentials or page contents logged.
const fs = require('node:fs');
const profile = process.env.HOME+'/.local/share/ai-ledger-studio';
const id = require('../brand/channels.json').channels['ai-ledger'].youtube.channel_id;
if(id!=='UCXj6ZVuyYg51wUhfamQ4IJQ') throw Error('Unexpected channel configuration');
const {chromium}=require(fs.globSync(process.env.HOME+'/.npm/_npx/*/node_modules/playwright').sort().at(-1)||'playwright');
(async()=>{
 const ctx=await chromium.launchPersistentContext(profile,{executablePath:'/usr/lib/brave-browser/brave',headless:false,chromiumSandbox:true,acceptDownloads:false});
 try {
  const page=ctx.pages()[0]||await ctx.newPage();
  const url='https://studio.youtube.com/channel/'+id;
  await page.goto(url,{waitUntil:'domcontentloaded',timeout:30000});
  await page.locator('ytcp-dashboard, ytcp-navigation-drawer').first().waitFor({timeout:12000}).catch(()=>{});
  const u=new URL(page.url());
  if(u.origin==='https://accounts.google.com') console.log('Sign-in required');
  else if(u.origin==='https://studio.youtube.com' && u.pathname.split('/')[2]===id && await page.locator('ytcp-dashboard').first().isVisible()) console.log('AI Ledger dashboard verified');
  else console.log('Channel access unverified. No action taken.');
 } finally { await ctx.close(); }
})().catch(e=>{console.error(e.message.split('\n')[0].split('https:')[0]);process.exitCode=1});
