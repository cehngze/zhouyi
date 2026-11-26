// 本机三进程 + 真浏览器验收。仅在临时 SQLite 上建立一次性账号，保留测试摘要。
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import fs from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve(import.meta.dirname, '../..');
const run = fs.mkdtempSync(path.join(process.env.ZIWEI_TEST_OUTPUT || os.tmpdir(), 'ziwei-reading-'));
// No model transport is used in this test.
const processes = [];
const steps = [];
let browser;
let outcome = 'FAIL';

function check(label) { steps.push(label); console.log(label); }

async function port() {
  const server = net.createServer();
  await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
  const value = server.address().port;
  await new Promise(resolve => server.close(resolve));
  return value;
}

function start(name, command, args, cwd, env) {
  const fd = fs.openSync(path.join(run, name + '.log'), 'w');
  const child = spawn(command, args, { cwd, env, stdio: ['ignore', fd, fd], windowsHide: true });
  fs.closeSync(fd);
  child.on('error', e => console.error(name, e.code));
  processes.push(child);
  return child;
}

async function ready(url, proc, headers = {}) {
  for (let i = 0; i < 120; i++) {
    if (proc.exitCode !== null)
      throw Error('Service exited before readiness: ' + url);
    try {
      if ((await fetch(url, { headers, signal: AbortSignal.timeout(1000) })).ok)
        return;
    }
    catch { }
    await new Promise(resolve => setTimeout(resolve, 250));
  }
  throw Error('Service readiness timeout: ' + url);
}
try {
  const nodePort = await port(), apiPort = await port(), webPort = await port();
  const target = 'http://127.0.0.1:' + apiPort, web = 'http://127.0.0.1:' + webPort;
  const token = randomBytes(32).toString('hex');
  const inherited = Object.fromEntries(Object.keys(process.env).filter(k=>!/(?:API_KEY|API_TOKEN|SECRET|DEEPSEEK_)/i.test(k)).map(k=>[k,process.env[k]]));
  const env = { ...inherited, ZIWEI_PORT: String(nodePort), ZIWEI_INTERNAL_TOKEN: token };
  const privateEnv = {
    ...env, DATABASE_URL: 'sqlite:///' + path.join(run, 'test.db').replaceAll('\\', '/'), DB_BACKEND: 'sqlite',
    JWT_SECRET_KEY: randomBytes(40).toString('hex'), PYTHONDONTWRITEBYTECODE: '1', DEBUG: 'false'
  };

  privateEnv.ZIWEI_NETWORK_ATTEMPTS = path.join(run, 'external-attempts.txt');
  privateEnv.ZIWEI_TEST_FIXTURE_DIR = path.join(run,'dataset');
  privateEnv.ZIWEI_KNOWLEDGE_DB = path.join(run,'knowledge.sqlite');
  const node = start('native', process.execPath, ['--import', 'tsx', 'server.ts'], path.join(root, 'services/ziwei'), env);
  const inject = 'import runpy;runpy.run_path(' + JSON.stringify(path.join(import.meta.dirname, 'ziwei_non_ai_fixture.py')) + ');';
  const code = 'import runpy;runpy.run_path(' + JSON.stringify(path.join(import.meta.dirname, 'ziwei_local_network_guard.py')) + ');' + inject + 'from pathlib import Path;from zhouyi import config;config.UPLOAD_DIR=Path(' + JSON.stringify(run) + ')/"uploads";from zhouyi.app import create_app;import uvicorn;uvicorn.run(create_app(),host="127.0.0.1",port=' + apiPort + ',log_level="warning")';
  const api = start('backend', process.env.PYTHON_EXE || 'python', ['-B', '-c', code], path.join(root, 'backend'), privateEnv);
  const vite = start('vite', process.execPath, ['node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--strictPort', '--port', String(webPort)], path.join(root, 'frontend'), { ...env, API_TARGET: target });
  await Promise.all([ready(web, vite), ready(target + '/health', api), ready('http://127.0.0.1:' + nodePort + '/health', node, { Authorization: 'Bearer ' + token })]);
  browser = await chromium.launch({ executablePath: process.env.BROWSER_EXECUTABLE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1080 } });
  page.setDefaultTimeout(120000);
  const pageErrors = [];
  const forbidden=[];
  page.on('request',r=>{if(r.url().includes('api.deepseek.com') || /\/messages$/.test(r.url()))forbidden.push(r.url());});
  page.on('pageerror', e => pageErrors.push(e.message));
  const password = randomBytes(18).toString('hex'), username = 'reading_' + Date.now();
  const registration = await page.request.post(target + '/api/v1/auth/register', { data: { username, password } });
  assert.equal(registration.ok(), true);
  await page.goto(web);
  await page.getByText(/^(点击进入|进入平台)$/).first().click({force:true});
  await page.getByRole('button', { name: '登录', exact: true }).click();
  await page.getByPlaceholder('用户名', { exact: true }).fill(username);
  await page.getByPlaceholder('密码（至少 6 位）').fill(password);
  const login = page.waitForResponse(r => r.url().endsWith('/auth/login'));
  await page.getByPlaceholder('密码（至少 6 位）').press('Enter');
  assert.equal((await login).status(), 200);
  check('浏览器登录');
  await page.getByText('术数', { exact: true }).first().click();
  await page.getByText('紫微斗数', { exact: true }).first().click();
  const workspace = page.locator('.ziwei-source').first();
  for (const [placeholder, value] of [['年份', '1990'], ['月份', '5'], ['日期', '15']]) {
    await workspace.locator('form select').filter({ has: page.locator('option', { hasText: placeholder }) }).first().selectOption(value);
  }
  await workspace.getByRole('button', { name: '♂ 男', exact: true }).click();
  const cast = page.waitForResponse(r => r.url().includes('/engines/ziwei/cast'));
  await workspace.locator('form button[type=submit]').click();
  assert.equal((await (await cast).json()).result.source_chart.palaces.length, 12);
  check('真实1990年命盘含十二宫');
  const dimensionsRequest = page.waitForResponse(r => r.url().endsWith('/dimensions'));
  await workspace.getByRole('button', { name: '保存排盘记录', exact: true }).click();
  const dimensionResponse = await dimensionsRequest;
  const dims = await dimensionResponse.json();
  assert.equal(Object.keys(dims.dimensions).length, 13);
  assert.match(dims.chart_key, /^1990-05-15-/);
  const workbench = workspace.getByRole('region', { name: '智能解读工作台' });
  await workbench.getByRole('button', { name: '事业职业', exact: true }).click();
  assert.ok(dims.dimensions.career.paragraphs.length);
  await workbench.getByText(dims.dimensions.career.paragraphs[0].text, { exact: true }).first().waitFor();
  for(const value of Object.values(dims.dimensions)){
    assert.equal(value.total_paragraphs,6);
    assert.equal(value.paragraphs.length,1);
    assert.equal(value.paragraphs[0].internal_preview_eligible,true);
    assert.equal(value.paragraphs[0].commercial_approved,false);
    for(const reason of ['brightness_A','brightness_B','brightness_C','copyright_course_quarantine','locator_mismatch'])
      assert.equal(value.withheld[reason],1);
  }
  check('真实业务接口：D+candidate+版权无信号仅内部预览；A/B/C、课程和错哈希隔离');
  const registry=path.join(run,'dataset','registry.json'), unavailable=registry+'.temporarily-unavailable';
  fs.renameSync(registry,unavailable);
  try{
    const denied=await page.request.get(dimensionResponse.url(),{headers:dimensionResponse.request().headers()});
    assert.equal(denied.status(),200);
    const held=await denied.json();
    assert.equal(held.brightness_status,'year_unassessed');
    assert.ok(Object.values(held.dimensions).every(d=>d.paragraphs.length===0));
  }finally{fs.renameSync(unavailable,registry);}
  check('真实业务接口：审核清单缺失时全部正文隔离');
  await workbench.getByText('本内容仅供内部功能验证，尚未完成商业授权审核，不得作为商业发布内容。',{exact:true}).first().waitFor();
  check('真实出生键与13维UI；使用明确标记的合成审核夹具，不触碰年度缓存');
  const rulesRequest = page.waitForResponse(r => r.url().endsWith('/rules'));
  await workbench.getByRole('button', { name: '规则分析', exact: true }).click();
  const rules = await (await rulesRequest).json();
  assert.ok(Array.isArray(rules.rules));
  if (rules.rules.length) {
    await workbench.locator('summary').first().click();
    await workbench.getByText('命盘依据与四化', { exact: true }).first().waitFor();
  }
  else
    await workbench.getByText('本盘未检出成立的格局。').waitFor();
  check('展示真实规则分析');
  await workbench.getByRole('button', { name: '古籍知识', exact: true }).click();
  await workbench.getByRole('button', { name: /查看上下文/ }).first().click();
  await workbench.getByRole('button', { name: '返回检索结果' }).waitFor();
  await workbench.locator('article .reading-excerpt').first().waitFor();
  check('检索官禄宫并读取古籍原文上下文');
  for (const palace of rules.palace_analysis) {
    await workspace.getByRole('button', {name:'选择宫位 '+palace.name,exact:true}).click();
    const panel=workbench.getByRole('article',{name:'本地宫位分析'});
    await panel.getByRole('heading',{name:palace.name+' · '+palace.stem_name+palace.branch_name,exact:true}).waitFor();
    await panel.getByRole('heading',{name:'本宫星曜与四化',exact:true}).waitFor();
    await panel.getByRole('heading',{name:'三方四正',exact:true}).waitFor();
    assert.equal(await panel.locator('li').count(),palace.stars.length);
  }
  check('十二宫逐宫点击，核对星曜、四化、三方四正和格局');
  const panel=workbench.getByRole('article',{name:'本地宫位分析'});
  await panel.getByRole('button',{name:'检索本宫古籍'}).click();
  await panel.getByRole('region',{name:'本宫知识关联'}).getByRole('heading',{name:'星曜、宫位、四化与格局的古籍关联'}).waitFor();
  await panel.getByRole('region',{name:'本宫知识关联'}).locator('a').first().waitFor();
  await panel.getByRole('button',{name:/查看上下文/}).first().waitFor();
  await panel.getByRole('button',{name:'返回命盘',exact:true}).click();
  await workbench.getByRole('button',{name:'AI 助手',exact:true}).click();
  await workbench.getByText('DeepSeek 尚未配置，AI 深度解读暂不可用。当前可正常使用排盘、基础解读、规则分析、古籍检索及报告功能。',{exact:true}).waitFor();
  assert.equal(await workbench.getByRole('button',{name:'发送提问',exact:true}).isDisabled(),true);
  check('AI 状态明确且提问禁用，未发送模型请求');
  await workbench.getByRole('button',{name:'报告',exact:true}).click();
  const reported=page.waitForResponse(r=>r.url().endsWith('/reports') && r.request().method()==='POST');
  await workbench.getByRole('button',{name:'生成并保存报告',exact:true}).click();
  const report=await (await reported).json();
  assert.ok(report.id);
  for(const text of ['十二宫结构','生年四化','十三维基础解读','古籍检索来源','生成时间','已隔离段数'])
    assert.ok(report.markdown.includes(text),text);
  assert.ok(report.markdown.includes('本报告没有已完成的 AI 回答。'));
  assert.ok(report.markdown.includes('本内容仅供内部功能验证，尚未完成商业授权审核，不得作为商业发布内容。'));
  const download=page.waitForEvent('download');
  await workbench.getByRole('button',{name:'导出 Markdown',exact:true}).click();
  const downloaded=await download;
  await downloaded.saveAs(path.join(run,'report.md'));
  assert.equal(fs.readFileSync(path.join(run,'report.md'),'utf8'),report.markdown);
  check('无 AI 报告内容齐全，实际下载内容与保存内容相同');
  await workspace.getByRole('button',{name:'查看紫微历史记录',exact:true}).click();
  await workspace.getByRole('button',{name:/^查看记录 #/}).first().click();
  const historical=workspace.getByRole('region',{name:'智能解读工作台'}).first();
  await historical.getByRole('button',{name:'报告',exact:true}).click();
  await historical.getByRole('button',{name:new RegExp('^报告 #'+report.id+' ·')}).click();
  await historical.getByRole('heading',{name:'解读报告 #'+report.id,exact:true}).waitFor();
  await historical.getByRole('button',{name:'13维解读',exact:true}).click();
  await historical.getByText(dims.chart_key,{exact:true}).first().waitFor();
  check('重开历史命盘，恢复基础解读及保存报告');
  await page.screenshot({path:path.join(run,'nonai-workbench.png'),fullPage:true});
  assert.deepEqual(forbidden,[]);
  assert.equal(fs.existsSync(path.join(run,'external-attempts.txt')),false);
  assert.deepEqual(pageErrors,[]);
  outcome='LOCAL PASS';
}
catch(e) { console.error(e.message); process.exitCode=1; }
finally {
  if(browser)await browser.close();
  for(const child of processes.reverse())child.kill();
  fs.writeFileSync(path.join(run,'result.json'),JSON.stringify({outcome,steps,browser:'real_edge',business_api:'real_local',data_kind:'synthetic_audit_fixture',model_requests:0,annual_cache_used:false},null,2));
  console.log(JSON.stringify({outcome,steps,evidence:run}));
}
