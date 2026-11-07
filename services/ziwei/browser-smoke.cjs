const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve(__dirname, '../..'),audit=process.env.ZIWEI_TEST_OUTPUT || require('node:os').tmpdir();
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const run=path.join(audit,'ziwei-browser-'+Date.now());fs.mkdirSync(run);
const token=crypto.randomBytes(32).toString('hex');
const env={...process.env,ZIWEI_INTERNAL_TOKEN:token,ZIWEI_PORT:'18766',DB_BACKEND:'sqlite',DATABASE_URL:'sqlite:///'+path.join(run,'test.db').replaceAll('\\','/'),JWT_SECRET_KEY:crypto.randomBytes(48).toString('hex'),DOCS_ENABLED:'true',DEBUG:'false',API_TARGET:'http://127.0.0.1:18000',PYTHONDONTWRITEBYTECODE:'1'};
const children=[];let browser;
function spawn(exe,args,cwd,name){const log=fs.openSync(path.join(run,name+'.log'),'w');const p=cp.spawn(exe,args,{cwd,env,stdio:['ignore',log,log],windowsHide:true});children.push(p);return p;}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function ready(url){for(let i=0;i<100;i++){try{const r=await fetch(url,{signal:AbortSignal.timeout(1000),headers:url.includes(':18766/')?{Authorization:'Bearer '+token}:{}});if(r.ok)return;}catch{}await sleep(200);}throw Error('Service not ready: '+url);}
async function requireFree(port){await new Promise((resolve,reject)=>{const server=require('node:net').createServer();server.once('error',()=>reject(new Error('Test port already occupied; existing service untouched: '+port)));server.listen({host:'127.0.0.1',port,exclusive:true},()=>server.close(resolve));});}
(async()=>{try{
 await Promise.all([18766,18000,15173].map(requireFree));
spawn(process.execPath,['--import','tsx','server.ts'],path.join(root,'services/ziwei'),'node');
const py=`import sys;from pathlib import Path;sys.path.insert(0,${JSON.stringify(root+'/backend')});from zhouyi import config;config.UPLOAD_DIR=Path(${JSON.stringify(run+'/uploads')});config.FRONTEND_DIST_DIR=Path(${JSON.stringify(run+'/missing-dist')});from zhouyi.app import create_app;import uvicorn;uvicorn.run(create_app(),host='127.0.0.1',port=18000,log_level='warning')`;
spawn(process.env.PYTHON_EXE || 'python',['-B','-c',py],root,'api');
spawn(process.execPath,['node_modules/vite/bin/vite.js','--host','127.0.0.1','--port','15173','--strictPort'],path.join(root,'frontend'),'vite');
await Promise.all([ready('http://127.0.0.1:18766/health'),ready('http://127.0.0.1:18000/health'),ready('http://127.0.0.1:15173')]);
browser=await chromium.launch({executablePath:process.env.BROWSER_EXECUTABLE,headless:true});
const page=await browser.newPage({viewport:{width:1440,height:1080}});page.setDefaultTimeout(20000);
const errors=[],unavailableAiRequests=[];page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(r.url().includes('/api/interpret'))unavailableAiRequests.push(r.url());});
await page.goto('http://127.0.0.1:15173');await page.getByText('点击进入',{exact:true}).click({force:true});await page.getByText('术数',{exact:true}).first().click();await page.getByText('紫微斗数',{exact:true}).first().click();
const panel=page.locator('.ziwei-source');await panel.waitFor();
async function choose(optionText,value){await panel.locator('select').filter({has:page.locator('option',{hasText:optionText})}).first().selectOption(value);}
await panel.getByPlaceholder('请输入姓名').fill('迁移验收样例');
await choose('年份','1990');await choose('月份','5');await choose('日期','15');
const responseWait=page.waitForResponse(r=>r.url().includes('/engines/ziwei/cast')&&r.request().method()==='POST');
if(await panel.locator('[aria-pressed=true]').count()===0)await panel.getByRole('button',{name:'♂ 男',exact:true}).click();await panel.locator('button[type=submit]').click();const response=await responseWait;assert.equal(response.status(),200);const data=await response.json();assert.equal(data.result.source_chart.palaces.length,12);assert.match(data.result.algorithm_source,/ff9a147/);await panel.getByText('重新排盘',{exact:true}).waitFor();
// 来源命盘逐宫入场动画结束后再做宫位交互与截图，避免把中间帧作为视觉证据。
await page.waitForTimeout(1200);
assert.equal(await panel.locator('.absolute').first().evaluate(e=>getComputedStyle(e).position),'absolute');
assert.equal(await panel.locator('.flex').first().evaluate(e=>getComputedStyle(e).display),'flex');
await panel.getByText('夫妻',{exact:true}).first().click();
assert.match(await panel.locator('section h3').textContent(),/夫妻/);
await page.screenshot({path:path.join(run,'solar-chart.png'),fullPage:true});
await panel.getByText('重新排盘',{exact:true}).click();await panel.locator('select').first().selectOption('lunar');await choose('年份','2024');await choose('月份','2');await choose('日期','30');
const lunarWait=page.waitForResponse(r=>r.url().includes('/engines/ziwei/cast')&&r.request().method()==='POST');if(await panel.locator('[aria-pressed=true]').count()===0)await panel.getByRole('button',{name:'♂ 男',exact:true}).click();await panel.locator('button[type=submit]').click();const lunarResponse=await lunarWait;assert.equal(lunarResponse.status(),200);const lunar=await lunarResponse.json();assert.equal(lunar.result.source_chart.palaces.length,12);await panel.getByText('重新排盘',{exact:true}).waitFor();assert.deepEqual(errors,[]);await page.waitForTimeout(1200);await page.screenshot({path:path.join(run,'lunar-chart.png'),fullPage:true});
assert.deepEqual(unavailableAiRequests,[]);
const result={status:'PASS',cases:2,assertions:10,browser:'headless Microsoft Edge',flow:'Actual landing/navigation/forms → Vite proxy → FastAPI → authenticated Node service → native chart; palace interaction, scoped styles, no unavailable AI calls',evidence:run};fs.writeFileSync(path.join(run,'result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}catch(e){console.error(e.stack);console.error('EVIDENCE '+run);process.exitCode=1;}finally{if(browser)await browser.close();for(const p of children)p.kill();}})();
