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
const synthetic = process.argv.includes('--synthetic');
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
  const env = { ...process.env, ZIWEI_PORT: String(nodePort), ZIWEI_INTERNAL_TOKEN: token };
  const privateEnv = {
    ...env, DATABASE_URL: 'sqlite:///' + path.join(run, 'test.db').replaceAll('\\', '/'), DB_BACKEND: 'sqlite',
    JWT_SECRET_KEY: randomBytes(40).toString('hex'), PYTHONDONTWRITEBYTECODE: '1', DEBUG: 'false'
  };
  if (synthetic) {
    privateEnv.DEEPSEEK_API_KEY = 'synthetic-browser-fixture';
    privateEnv.DEEPSEEK_BASE_URL = 'https://api.deepseek.com';
    privateEnv.DEEPSEEK_MODEL = 'e2e-synthetic';
  }
  delete env.DEEPSEEK_API_KEY;
  const node = start('native', process.execPath, ['--import', 'tsx', 'server.ts'], path.join(root, 'services/ziwei'), env);
  const inject = synthetic ? 'import runpy;runpy.run_path(' + JSON.stringify(path.join(import.meta.dirname, 'ziwei_e2e_transport.py')) + ');' : '';
  const code = inject + 'from pathlib import Path;from zhouyi import config;config.UPLOAD_DIR=Path(' + JSON.stringify(run) + ')/"uploads";from zhouyi.app import create_app;import uvicorn;uvicorn.run(create_app(),host="127.0.0.1",port=' + apiPort + ',log_level="warning")';
  const api = start('backend', process.env.PYTHON_EXE || 'python', ['-B', '-c', code], path.join(root, 'backend'), privateEnv);
  const vite = start('vite', process.execPath, ['node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--strictPort', '--port', String(webPort)], path.join(root, 'frontend'), { ...env, API_TARGET: target });
  await Promise.all([ready(web, vite), ready(target + '/health', api), ready('http://127.0.0.1:' + nodePort + '/health', node, { Authorization: 'Bearer ' + token })]);
  browser = await chromium.launch({ executablePath: process.env.BROWSER_EXECUTABLE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1080 } });
  page.setDefaultTimeout(120000);
  // Edge 调试协议有时无法回读已关闭的事件流。在测试页面复制响应，
  // 既能核验真实 SSE 帧，也能让工作台照常消费原始流。
  await page.addInitScript(() => {
    const fetchFromNetwork = window.fetch.bind(window);
    window.testReadingFrames = [];
    window.fetch = async (...args) => {
      const result = await fetchFromNetwork(...args);
      if (result.url.endsWith('/messages') && result.headers.get('Content-Type')?.includes('text/event-stream')) {
        window.testReadingFrames.push(result.clone().text());
      }
      return result;
    };
  });
  const pageErrors = [];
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
  const dims = await (await dimensionsRequest).json();
  assert.equal(Object.keys(dims.dimensions).length, 13);
  assert.match(dims.chart_key, /^1990-05-15-/);
  const workbench = workspace.getByRole('region', { name: '智能解读工作台' });
  await workbench.getByRole('button', { name: '事业职业', exact: true }).click();
  assert.ok(dims.dimensions.career.paragraphs.length);
  await workbench.getByText(dims.dimensions.career.paragraphs[0].text, { exact: true }).first().waitFor();
  check('按真实出生键取得13维；显示事业维度和来源');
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
  await workbench.getByRole('button', { name: 'AI 助手', exact: true }).click();
  let successfulTurns = 0, missingKey = false;
  let sessionId;
  for (const q of ['请用两句话解读本盘事业。', '上一答的依据是哪个宫位？', '该宫与财帛宫如何关联？']) {
    await workbench.getByLabel('向 DeepSeek 提问').fill(q);
    const response = page.waitForResponse(r => r.url().endsWith('/messages') && r.request().method() === 'POST');
    await workbench.getByRole('button', { name: '发送提问' }).click();
    const r = await response;
    sessionId = Number(r.url().match(/sessions\/(\d+)\/messages/)[1]);
    if (r.status() === 503 && (await r.json()).detail?.includes('尚未配置 DEEPSEEK_API_KEY')) {
      await workbench.getByRole('alert').filter({ hasText: '尚未配置' }).waitFor();
      missingKey = true;
      check('实测未配置密钥时界面显示后端503');
      break;
    }
    assert.equal(r.status(), 200);
    await page.waitForFunction(i => window.testReadingFrames.length > i, successfulTurns);
    const body = await page.evaluate(i => window.testReadingFrames[i], successfulTurns);
    assert.match(body, /event: delta/);
    assert.match(body, /event: done/);
    assert.doesNotMatch(body, /event: error/);
    await workbench.getByText('DeepSeek · complete', { exact: true }).nth(successfulTurns).waitFor();
    if (synthetic) {
      assert.ok(body.includes('历史回答 ' + successfulTurns + ' 条'));
      assert.match(body, /"total_tokens":\s*33/);
    }
    successfulTurns++;
  }
  if (successfulTurns === 3)
    check(synthetic ? '合成传输：三轮 SSE、历史长度及 token 验证完成' : 'DeepSeek 真实 SSE 首问和两轮追问完成');
  await workbench.getByRole('button', { name: '新会话', exact: true }).click();
  await workbench.getByLabel('历史会话').selectOption(String(sessionId));
  await workbench.getByRole('heading', { name: '解读会话 #' + sessionId }).waitFor();
  if (successfulTurns === 3)
    assert.equal(await workbench.getByText('DeepSeek · complete', { exact: true }).count(), 3);
  check('重新打开已保存的会话');
  await workbench.getByRole('button', { name: '报告', exact: true }).click();
  const reportRequest = page.waitForResponse(r => r.url().endsWith('/reports') && r.request().method() === 'POST');
  await workbench.getByRole('button', { name: '生成并保存报告' }).click();
  const report = await (await reportRequest).json();
  assert.ok(report.id);
  assert.match(report.markdown, /十三维基础解读/);
  assert.match(report.markdown, /古籍检索来源/);
  const downloadEvent = page.waitForEvent('download');
  await workbench.getByRole('button', { name: '导出 Markdown' }).click();
  assert.match((await downloadEvent).suggestedFilename(), /\.md$/);
  check('生成报告并导出 Markdown');
  assert.deepEqual(pageErrors, []);
  outcome = successfulTurns === 3 ? (synthetic ? 'TRANSPORT PASS' : 'PASS') : missingKey ? 'PARTIAL PASS' : 'FAIL';
}
catch (e) {
  console.error(e.message);
  process.exitCode = 1;
}
finally {
  if (browser)
    await browser.close();
  for (const child of processes.reverse())
    child.kill();
  fs.writeFileSync(path.join(run, 'result.json'), JSON.stringify({ outcome, synthetic, steps }, null, 2));
  console.log(JSON.stringify({ outcome, synthetic, steps, evidence: run }));
  if (outcome === 'PARTIAL PASS')
    process.exitCode = 2;
}
