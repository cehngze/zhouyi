// Real browser + real local APIs and fixed classical sources. No annual cache.
import assert from 'node:assert/strict';
import {spawn,execFileSync} from 'node:child_process';
import {randomBytes} from 'node:crypto';
import fs from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const root=path.resolve(import.meta.dirname,'../..');
const output=process.env.ZIWEI_TEST_OUTPUT||os.tmpdir();
fs.mkdirSync(output,{recursive:true});
const run=fs.mkdtempSync(path.join(output,'ziwei-kb-v2-'));
const children=[],steps=[];
let browser,page,outcome='FAIL',catalogue;
const check=label=>{steps.push(label);console.log(label);};
const safeEnvironment=()=>Object.fromEntries(Object.keys(process.env).filter(k=>!/(?:API_KEY|API_TOKEN|SECRET|DEEPSEEK_)/i.test(k)).map(k=>[k,process.env[k]]));
const resourceSamples=[];
function headroom(stage,minimumGiB){
  const code="import ctypes,json;M=type('M',(ctypes.Structure,),{'_fields_':[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ('total_phys','avail_phys','total_commit','avail_commit','total_virtual','avail_virtual','extended')]});m=M();m.length=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));print(json.dumps({'available_commit':m.avail_commit,'available_physical':m.avail_phys}))";
  const memory=JSON.parse(execFileSync(process.env.PYTHON_EXE||'python',['-X','utf8','-B','-c',code],{encoding:'utf8',windowsHide:true,env:safeEnvironment()}));
  resourceSamples.push({stage,...memory,minimum_commit_gib:minimumGiB});
  if(memory.available_commit<minimumGiB*1024**3)throw Error('Resource headroom insufficient before '+stage+'; no acceptance assertions changed');
}
async function port(){const s=net.createServer();await new Promise((yes,no)=>s.once('error',no).listen(0,'127.0.0.1',yes));const p=s.address().port;await new Promise(yes=>s.close(yes));return p;}
function start(name,command,args,cwd,env){const fd=fs.openSync(path.join(run,name+'.log'),'w');const p=spawn(command,args,{cwd,env,stdio:['ignore',fd,fd],windowsHide:true});fs.closeSync(fd);p.on('error',e=>console.error(name,e.code));children.push(p);return p;}
async function ready(url,proc,headers={}){for(let i=0;i<120;i++){if(proc.exitCode!==null)throw Error('Service exited: '+url);try{if((await fetch(url,{headers,signal:AbortSignal.timeout(1000)})).ok)return;}catch{}await new Promise(r=>setTimeout(r,250));}throw Error('Readiness timeout: '+url);}
try{
  assert.ok(fs.existsSync(path.join(root,'frontend/dist/index.html')),'Build the real frontend first');
  headroom('backend_start',1.2);
  const nodePort=await port(),apiPort=await port();
  const target='http://127.0.0.1:'+apiPort,web=target;
  const inherited=safeEnvironment();
  const token=randomBytes(32).toString('hex');
  const env={...inherited,ZIWEI_PORT:String(nodePort),ZIWEI_INTERNAL_TOKEN:token};
  const backend={...env,DATABASE_URL:'sqlite:///'+path.join(run,'test.db').replaceAll('\\','/'),DB_BACKEND:'sqlite',
    JWT_SECRET_KEY:randomBytes(40).toString('hex'),PYTHONDONTWRITEBYTECODE:'1',DEBUG:'false',
    ZIWEI_KB_V2_DB:path.join(run,'knowledge-v2.sqlite'),ZIWEI_KNOWLEDGE_DB:path.join(run,'legacy-knowledge.sqlite'),
    ZIWEI_KB_TEST_RUN:run,ZIWEI_NETWORK_ATTEMPTS:path.join(run,'external-attempts.txt'),ZIWEI_KB_FORBIDDEN_ACCESS:path.join(run,'annual-access-attempts.txt')};
  const api=start('backend',process.env.PYTHON_EXE||'python',['-X','utf8','-B',path.join(import.meta.dirname,'ziwei_kb_v2_test_server.py'),'--port',String(apiPort)],path.join(root,'backend'),backend);
  // Serve the real production build from FastAPI: no additional Vite process.
  await ready(target+'/health',api);
  headroom('edge_start',1.0);
  browser=await chromium.launch({executablePath:process.env.BROWSER_EXECUTABLE,headless:true});
  page=await browser.newPage({viewport:{width:1440,height:1080}});page.setDefaultTimeout(45000);
  const pageErrors=[],forbidden=[];
  page.on('pageerror',e=>pageErrors.push(e.message));
  await page.route('**/*',route=>{const u=new URL(route.request().url());if(!['127.0.0.1','localhost'].includes(u.hostname)){forbidden.push(u.origin);return route.abort();}return route.continue();});
  page.on('request',r=>{if(/\/messages$/.test(r.url())||r.url().includes('api.deepseek.com'))forbidden.push(r.url());});
  const username='kbv2_'+Date.now(),password=randomBytes(18).toString('hex');
  assert.equal((await page.request.post(target+'/api/v1/auth/register',{data:{username,password}})).ok(),true);
  await page.goto(web);await page.getByText(/^(点击进入|进入平台)$/).first().click({force:true});
  await page.getByRole('button',{name:'登录',exact:true}).click();
  await page.getByPlaceholder('用户名',{exact:true}).fill(username);await page.getByPlaceholder('密码（至少 6 位）').fill(password);
  const logged=page.waitForResponse(r=>r.url().endsWith('/auth/login'));await page.getByPlaceholder('密码（至少 6 位）').press('Enter');assert.equal((await logged).status(),200);
  const bearer=await page.evaluate(()=>localStorage.getItem('zhouyi_token'));
  const headers={Authorization:'Bearer '+bearer};
  const request=async(url,params={})=>{const response=await page.request.get(target+'/api/v1/ziwei/knowledge-v2'+url,{headers,params});assert.equal(response.ok(),true);return response.json();};
  catalogue=await request('/catalogue');assert.equal(catalogue.stats.legacy_passage,2034);assert.equal(catalogue.stats.passage,712);
  check('真实登录与独立FTS5索引：2034旧ID、712结构块');
  await page.getByText('术数',{exact:true}).first().click();await page.getByText('紫微斗数',{exact:true}).first().click();
  const workspace=page.locator('.ziwei-source').first();
  await workspace.getByRole('button',{name:'打开紫微知识中心',exact:true}).click();
  const center=workspace.getByRole('region',{name:'紫微知识中心'}).first();
  await center.getByRole('button',{name:'书籍目录',exact:true}).click();
  await center.getByRole('heading',{name:'紫微斗数全书',exact:true}).waitFor();
  await center.getByText(/书目已核验，未导入正文/).waitFor();
  await center.getByText(/影像复用未知/).waitFor();
  await center.getByRole('heading',{name:'紫微斗数全集',exact:true}).waitFor();
  check('书籍、三卷与七卷独立版本、许可和全集待核状态');
  await center.locator('summary').filter({hasText:/^卷1$/}).click();
  const chapter=catalogue.chapters.find(c=>c.volume_id==='qs-vol1'&&c.chapter_title.includes('太微'));
  assert.ok(chapter);await center.getByRole('button',{name:chapter.chapter_title,exact:true}).click();
  await center.getByRole('button',{name:/^查看上下文/}).first().click();
  const reader=center.getByRole('article',{name:'古籍原文阅读'});
  await reader.getByRole('heading',{name:chapter.chapter_title,exact:true}).waitFor();
  let selected=await reader.getByLabel('段落跳转',{exact:true}).inputValue();
  const context=await request('/context/'+encodeURIComponent(selected));
  assert.equal(context.paragraphs[0].chapter_id,chapter.chapter_id);
  await reader.locator('.kb-selected summary').click();await reader.getByText(/SHA-256：/).first().waitFor();
  const originalSelected=selected;
  assert.ok(context.next_passage_id);
  const changed=page.waitForResponse(r=>r.url().includes('/knowledge-v2/context/'+context.next_passage_id));
  await reader.getByRole('button',{name:'下一段',exact:true}).click();await changed;
  await page.waitForFunction(id=>document.querySelector('[aria-label="段落跳转"]').value!==id,selected);
  assert.equal(await reader.getByLabel('段落跳转',{exact:true}).inputValue(),context.next_passage_id);
  await reader.getByLabel('段落跳转',{exact:true}).selectOption(originalSelected);
  check('章节树、原文定位、旧ID映射、同章上下文、下一段与段落跳转');
  const other=(await request('/search',{q:'天机',limit:1})).items[0];
  await reader.getByLabel('对照段落ID',{exact:true}).fill(other.passage_id);await reader.getByRole('button',{name:'对照原文',exact:true}).click();
  await reader.getByLabel('左文原文',{exact:true}).waitFor();await reader.getByLabel('右文原文',{exact:true}).waitFor();
  assert.equal(await reader.getByLabel('右文原文',{exact:true}).textContent(),other.original_text);
  check('真实原文对照；未伪造七卷本全文或跨版校勘结论');
  await reader.getByRole('button',{name:'返回检索结果',exact:true}).click();
  async function searchUI(q,star='',exact=false){
    await center.getByLabel('知识关键词',{exact:true}).fill(q);await center.getByLabel('知识星曜筛选',{exact:true}).fill(star);
    await center.getByLabel('知识章节筛选',{exact:true}).selectOption('');
    await center.getByLabel('知识版本筛选',{exact:true}).selectOption('ws-quanshu-fixed-three-volumes');
    const box=center.getByLabel('原文精确短语',{exact:true});if(exact)await box.check();else await box.uncheck();
    const done=page.waitForResponse(r=>r.url().includes('/knowledge-v2/search?')&&new URL(r.url()).searchParams.get('q')===q);
    await center.getByRole('button',{name:'检索知识',exact:true}).click();return (await done).json();
  }
  const found=await searchUI('紫微 天府','天府星');assert.ok(found.items.length);assert.ok(found.items.every(p=>p.entities.some(e=>e.canonical_name==='天府')));
  const precise=await searchUI('太陽會文昌於官祿','',true);assert.ok(precise.items.length);await center.getByText(/原文精确短语/).last().waitFor();
  check('原文关键词、多条件与星曜别名、版本过滤、精确短语优先');
  await center.getByRole('button',{name:'查看术语 太阳',exact:true}).first().click();
  await center.getByRole('heading',{name:'太阳',exact:true}).waitFor();
  await center.getByText(/别名：/).waitFor();await center.getByRole('heading',{name:/不同来源的历史观点/}).waitFor();
  await center.getByText(/人工核验关系数为0/).waitFor();
  await center.getByRole('heading',{name:'紫微知识中心',exact:true}).scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(run,'knowledge-center.png')});
  await center.locator('details').first().locator('summary').click();
  await center.getByRole('button',{name:'查看关系原文依据',exact:true}).first().click();
  await center.getByRole('article',{name:'古籍原文阅读'}).waitFor();
  check('星曜术语、别名、关系核验状态、并列历史观点与原文回溯');
  await center.getByRole('button',{name:'知识检索',exact:true}).click();
  const empty=await searchUI('量子隧穿');assert.equal(empty.items.length,0);await center.getByText('未检索到对应依据',{exact:true}).waitFor();
  check('无检索依据时明确为空，不编造来源');
  await workspace.getByRole('button',{name:'收起紫微知识中心',exact:true}).click();
  headroom('native_chart_phase',0.8);
  const native=start('native',process.execPath,['--import','tsx','server.ts'],path.join(root,'services/ziwei'),env);
  await ready('http://127.0.0.1:'+nodePort+'/health',native,{Authorization:'Bearer '+token});
  for(const [placeholder,value] of [['年份','1990'],['月份','5'],['日期','15']])await workspace.locator('form select').filter({has:page.locator('option',{hasText:placeholder})}).first().selectOption(value);
  await workspace.getByRole('button',{name:'♂ 男',exact:true}).click();
  const cast=page.waitForResponse(r=>r.url().includes('/engines/ziwei/cast'));await workspace.locator('form button[type=submit]').click();
  const chart=(await (await cast).json()).result.source_chart;assert.equal(chart.palaces.length,12);
  const saved=page.waitForResponse(r=>r.url().endsWith('/records')&&r.request().method()==='POST');
  await workspace.getByRole('button',{name:'保存排盘记录',exact:true}).click();assert.ok((await saved).ok());
  const chosen=chart.palaces.find(p=>p.stars.some(s=>s.type==='major'));
  await workspace.getByRole('button',{name:'选择宫位 '+chosen.name,exact:true}).click();
  const panel=workspace.getByRole('article',{name:'本地宫位分析'});
  await panel.getByRole('heading',{name:'本宫星曜与四化',exact:true}).waitFor();
  const linked=page.waitForResponse(r=>r.url().includes('/knowledge-v21/records/')&&r.url().includes('/palaces/'));
  await panel.getByRole('button',{name:'检索本宫古籍',exact:true}).click();const actual=await (await linked).json();
  assert.deepEqual(actual.computed_facts.stars,chosen.stars);assert.equal(actual.fact_origin,'native_engine_snapshot');
  await panel.getByText(/规则引擎结论：/).waitFor();await panel.getByRole('heading',{name:'原典历史论述与待核关联',exact:true}).waitFor();
  const star=chosen.stars.find(s=>s.type==='major').name;
  await panel.getByRole('button',{name:'在知识中心查看'+star,exact:true}).click();
  await panel.getByRole('region',{name:'紫微知识中心'}).getByRole('heading',{name:star,exact:true}).waitFor();
  const palaceTerm=chosen.name.endsWith('宫')?chosen.name:chosen.name+'宫';
  const palaceEntity=await request('/entities/'+encodeURIComponent(palaceTerm));
  await panel.getByRole('button',{name:'在知识中心查看'+chosen.name,exact:true}).click();
  await panel.getByRole('region',{name:'紫微知识中心'}).getByRole('heading',{name:palaceEntity.entity.canonical_name,exact:true}).waitFor();
  check('真实排盘保存及宫位点击：计算事实、规则结论、历史原文和候选关联分开');
  assert.deepEqual(pageErrors,[]);assert.deepEqual(forbidden,[]);
  assert.equal(fs.existsSync(path.join(run,'external-attempts.txt')),false);
  assert.equal(fs.existsSync(path.join(run,'annual-access-attempts.txt')),false);
  outcome='LOCAL PASS';
}catch(error){console.error(error.stack||error.message);if(page)await page.screenshot({path:path.join(run,'failure.png')}).catch(()=>{});process.exitCode=1;}
finally{
  if(browser)await browser.close();for(const child of children.reverse())child.kill();
  const result={outcome,steps,evidence:run,browser:'real_edge',business_api:'real_local',classical_sources:'real_fixed_revisions',stats:catalogue?.stats,
    annual_cache_accesses:0,annual_dimensions_route:'deliberately_disabled_in_test_app',model_requests:0,
    frontend_delivery:'production_dist_served_by_fastapi',native_service:'started_only_for_chart_phase',resource_samples:resourceSamples};
  fs.writeFileSync(path.join(run,'result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}
