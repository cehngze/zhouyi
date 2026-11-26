/* 公开历史锁定环境与当前环境的进程隔离审计。所有年度结果写入独立的外部目录。 */
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const crypto = require('node:crypto');
const {fork, execFileSync} = require('node:child_process');
const zlib = require('node:zlib');
const {isDeepStrictEqual} = require('node:util');

const COMMIT = '0e39b5c9a17e707291f20ef3cc125b3e885351d4';
const BASELINE = '370a931df4b01df27bc739561a87acce0a0bc2ad';
const service = __dirname;
const repo = path.resolve(service, '../..');
const workerFile = path.join(service, 'audit-locked-worker.cjs');
function option(name, fallback) {
  const index = process.argv.indexOf('--' + name);
  return index < 0 ? fallback : process.argv[index + 1];
}
const runtime = path.resolve(option('runtime', 'E:/project/zhouyi/reference/ziwei-v4-audit-runtime'));
const data = path.resolve(option('data', 'E:/project/zhouyi/reference/ziwei-interp-v4/annual-audit'));
const output = path.resolve(option('output', path.join(runtime, 'results-p005')));
const benchmarkYear = option('benchmark-year', null);
const jobs = Number(option('jobs', '3'));
if (!Number.isInteger(jobs) || jobs < 1 || jobs > 4) throw Error('jobs must be 1–4');
if (output.startsWith(repo + path.sep)) throw Error('Audit artifacts must remain outside the repository');
if (benchmarkYear && (!/^\d{4}$/.test(benchmarkYear) || Number(benchmarkYear) < 1950 || Number(benchmarkYear) > 2026)) {
  throw Error('Invalid single benchmark year');
}
const all = Boolean(benchmarkYear);
const knownStars = new Set(['天刑','天姚','天喜','解神','大耗','月德','旬空','副截','截空']);
const sha = value => crypto.createHash('sha256').update(value).digest('hex');
const read = file => JSON.parse(fs.readFileSync(file, 'utf8'));
function atomic(file, value) {
  fs.writeFileSync(file + '.pending', JSON.stringify(value, null, 2));
  fs.renameSync(file + '.pending', file);
}
function fileHash(file) { return sha(fs.readFileSync(file)); }
function lockCheck(root) {
  const lock = read(path.join(root, 'package-lock.json'));
  const installed = {}, optionalMissing = [];
  for (const [relative, entry] of Object.entries(lock.packages)) {
    if (!relative.startsWith('node_modules/') || entry.link) continue;
    const pkg = path.join(root, relative, 'package.json');
    if (!fs.existsSync(pkg)) {
      if (!entry.optional) throw Error('Required locked package missing: ' + relative);
      optionalMissing.push(relative);
      continue;
    }
    const actual = read(pkg);
    if (actual.version !== entry.version) throw Error('Installed version differs from lock: ' + relative);
    installed[relative] = actual.version;
  }
  return {lock_sha256: fileHash(path.join(root, 'package-lock.json')), installed, optionalMissing};
}
function diff(a, b, field = '', rows = []) {
  if (isDeepStrictEqual(a, b)) return rows;
  if (a && b && typeof a === 'object' && typeof b === 'object') {
    for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) {
      diff(a[key], b[key], field ? field + '.' + key : key, rows);
    }
  } else rows.push({field, historical: a ?? null, current: b ?? null});
  return rows;
}
function classify(field) {
  if (/brightness/.test(field)) return 'B';
  if (/sihua/i.test(field)) return 'C';
  if (/mingGong|shenGong|isMingGong|isShenGong/.test(field)) return 'D';
  if (/palaces\.\d+\.(branch|stars)/.test(field)) return 'A';
  return 'E';
}
function worker(mode, rows) {
  const historical = mode === 'historical';
  const dependencyRoot = historical ? runtime : service;
  const algorithmEntry = mode === 'current' ? path.join(service, 'server.ts') :
    path.join(historical ? runtime : data + '/public-source/ziwei-doushu-' + COMMIT, 'lib/ziwei/algorithm.ts');
  return new Promise((resolve, reject) => {
    // worker 历史入口只能解析本次独立 node_modules；生产和1.8.7复核各自另起进程。
    const child = fork(workerFile, [], {
      cwd: dependencyRoot, env: {...process.env, NODE_PATH: path.join(dependencyRoot, 'node_modules')},
      execArgv: [], serialization: 'advanced', windowsHide: true, stdio: ['ignore', 'ignore', 'pipe', 'ipc'],
    });
    let message, stderr = '';
    child.stderr.on('data', chunk => { stderr = (stderr + chunk).slice(-4000); });
    child.on('message', value => { message = value; });
    child.on('error', reject);
    child.on('exit', code => {
      if (code !== 0 || !message?.ok) reject(Error(message?.error || stderr || 'worker failed ' + code));
      else resolve(message.result);
    });
    child.send({mode, dependencyRoot, algorithmEntry, rows});
  });
}
function group() { return {count: 0, historical_ms_mismatch: 0, current_ms_mismatch: 0}; }
function metrics(rows, history, current) {
  const genders = {male: group(), female: group()};
  const hours = Array.from({length: 12}, group);
  const mainMismatches = [];
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i], h = history.mainStars[i], c = current.mainStars[i];
    if (h.k !== row.k || c.k !== row.k) throw Error('Worker key ordering mismatch');
    const hbad = h.ms !== (row.ms || ''), cbad = c.ms !== (row.ms || '');
    for (const bucket of [genders[row.gender], hours[row.hour]]) {
      bucket.count++;
      bucket.historical_ms_mismatch += Number(hbad);
      bucket.current_ms_mismatch += Number(cbad);
    }
    if (hbad || cbad) mainMismatches.push({k: row.k, dataset: row.ms, historical: h.ms, current: c.ms});
  }
  return {genders, hours, mainMismatches};
}

// 源码、lock 和实际依赖核验先于任何计算。
const tree = read(path.join(data, 'public-tree.json'));
if (tree.sha !== COMMIT) throw Error('Historical tree commit mismatch');
let verifiedBlobs = 0;
for (const entry of tree.tree.filter(e => e.type === 'blob')) {
  const buf = fs.readFileSync(path.join(runtime, entry.path));
  const gitHash = crypto.createHash('sha1').update(Buffer.from('blob ' + buf.length + '\0')).update(buf).digest('hex');
  if (gitHash !== entry.sha) throw Error('Historical Git blob changed: ' + entry.path);
  verifiedBlobs++;
}
const historicalLock = lockCheck(runtime);
const currentLock = lockCheck(service);
if (historicalLock.installed['node_modules/lunar-typescript'] !== '1.8.6') throw Error('Historical lunar must be 1.8.6');
const coreFiles = [path.join(service, 'server.ts'), ...fs.readdirSync(path.join(service, 'lib/ziwei')).filter(x => x.endsWith('.ts')).map(x => path.join(service, 'lib/ziwei', x))];
const coreHashes = Object.fromEntries(coreFiles.map(file => [path.relative(service, file), fileHash(file)]));
for (const file of coreFiles) {
  const relative = path.relative(repo, file).split(path.sep).join('/');
  const expected = execFileSync('git', ['show', BASELINE + ':' + relative], {cwd: repo, encoding: 'utf8'});
  if (expected.replace(/\r\n/g, '\n') !== fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n')) {
    throw Error('Current engine differs from requested baseline: ' + relative);
  }
}
for (const entry of tree.tree.filter(e => e.type === 'blob' && e.path.startsWith('lib/ziwei/'))) {
  const file = fs.readFileSync(path.join(data, 'public-source/ziwei-doushu-' + COMMIT, entry.path));
  const hash = crypto.createHash('sha1').update(Buffer.from('blob ' + file.length + '\0')).update(file).digest('hex');
  if (hash !== entry.sha) throw Error('1.8.7 comparison source mismatch: ' + entry.path);
}
const keyHashes = Object.fromEntries(Array.from({length: 77}, (_, i) => {
  const year = 1950 + i;
  return [year, fileHash(path.join(data, 'keys-' + year + '.json'))];
}));
const signature = sha(JSON.stringify({
  historicalLock, currentLock, coreHashes, keyHashes,
  orchestrator: fileHash(__filename), worker: fileHash(workerFile),
}));
fs.mkdirSync(output, {recursive: true});
const manifestPath = path.join(output, 'manifest.json');
if (fs.existsSync(manifestPath) && read(manifestPath).signature !== signature) {
  throw Error('Audit inputs changed; use a new output directory, preserve prior results');
}
if (!fs.existsSync(manifestPath)) atomic(manifestPath, {
  signature, public_commit: COMMIT, site_engine: 'c25dd495 (not executed)', current_baseline: BASELINE,
  node: process.version, platform: process.platform, arch: process.arch, cpus: os.availableParallelism(),
  historicalLock, currentLock, coreHashes, keyHashes, verifiedBlobs,
});
async function audit(year) {
  const filename = path.join(output, (all ? 'benchmark-' : 'sample-') + year + '.json');
  if (fs.existsSync(filename)) {
    const prior = read(filename);
    if (prior.signature !== signature) throw Error('Year signature mismatch ' + year);
    if (!all && !fs.existsSync(path.join(output, 'differences-' + year + '.json.gz'))) throw Error('Difference artifact missing');
    console.log(JSON.stringify({year, resumed: true, mode: all ? 'benchmark' : 'sample'}));
    return prior;
  }
  const inputRows = read(path.join(data, 'keys-' + year + '.json'));
  const days = [...new Set(inputRows.map(r => r.month + '-' + r.day))];
  const selectedDays = new Set(Array.from({length: 25}, (_, i) => days[Math.floor(i * (days.length - 1) / 24)]));
  const selected = inputRows.map(r => ({...r, fullSample: selectedDays.has(r.month + '-' + r.day)}));
  const rows = all ? selected : selected.filter(r => r.fullSample);
  const months = [...new Set(rows.filter(r => r.fullSample).map(r => r.month))].sort((a,b) => a-b);
  if (rows.filter(r => r.fullSample).length !== 600 || months.length !== 12) throw Error('Sample month coverage failure');
  const started = performance.now();
  const modes = year <= 1961 && !all ? ['historical', 'current', 'baseline187'] : ['historical', 'current'];
  const results = await Promise.all(modes.map(mode => worker(mode, rows)));
  const [history, current, baseline] = results;
  const groups = metrics(rows, history, current);
  if (Object.values(groups.genders).some(g => g.count !== rows.length / 2) ||
      groups.hours.some(h => h.count !== rows.length / 12)) throw Error('Sample gender/hour coverage failure');
  if (history.charts.length !== 600 || current.charts.length !== 600) throw Error('Full chart count failure');
  const categories = {A:0, B:0, C:0, D:0, E:0};
  const starStats = Object.fromEntries([...knownStars].map(name => [name, {occurrences: 0, historical_occurrences: 0, different_charts: 0, fields: 0, transitions: {}}]));
  const differences = [], dependencyChanges = [], chartDigests = [];
  let fullEqual = 0, unexpectedBrightness = 0;
  for (let i = 0; i < 600; i++) {
    const h = history.charts[i], c = current.charts[i];
    if (h.k !== c.k) throw Error('Full chart key mismatch');
    const changes = diff(h.chart, c.chart);
    if (!changes.length) fullEqual++;
    const changedStars = new Set();
    for (const p of c.chart.palaces) {
      for (const s of p.stars) if (knownStars.has(s.name)) starStats[s.name].occurrences++;
    }
    for (const p of h.chart.palaces) {
      for (const s of p.stars) if (knownStars.has(s.name)) starStats[s.name].historical_occurrences++;
    }
    for (const change of changes) {
      change.category = classify(change.field);
      categories[change.category]++;
      if (change.category === 'B') {
        const match = /^palaces\.(\d+)\.stars\.(\d+)\./.exec(change.field);
        const hs = match && h.chart.palaces[+match[1]]?.stars[+match[2]];
        const cs = match && c.chart.palaces[+match[1]]?.stars[+match[2]];
        if (!hs || !cs || hs.name !== cs.name || !knownStars.has(cs.name)) {
          unexpectedBrightness++;
        } else {
          change.star = cs.name;
          change.palace = c.chart.palaces[+match[1]].name;
          const stat = starStats[cs.name];
          stat.fields++;
          changedStars.add(cs.name);
          if (change.field.endsWith('brightnessRaw')) {
            const transition = String(change.historical) + ' → ' + String(change.current);
            stat.transitions[transition] = (stat.transitions[transition] || 0) + 1;
          }
        }
      }
    }
    for (const name of changedStars) starStats[name].different_charts++;
    differences.push({k: h.k, fields: changes});
    chartDigests.push({k: h.k, historical: sha(JSON.stringify(h.chart)), current: sha(JSON.stringify(c.chart))});
    if (baseline) {
      if (baseline.charts[i].k !== h.k) throw Error('Dependency baseline key mismatch');
      const delta = diff(h.chart, baseline.charts[i].chart);
      if (delta.length) dependencyChanges.push({k: h.k, fields: delta, historical186: h.chart, baseline187: baseline.charts[i].chart});
    }
  }
  const oldResult = year <= 1961 && !all ? read(path.join(data, 'compatibility-' + year + '-sample.json')) : null;
  const baselineCategories = {A:0,B:0,C:0,D:0,E:0};
  if (baseline) {
    for (let i = 0; i < 600; i++) {
      for (const change of diff(baseline.charts[i].chart, current.charts[i].chart)) baselineCategories[classify(change.field)]++;
    }
  }
  const oldCategoriesMatch = oldResult ? isDeepStrictEqual(oldResult.categories, baselineCategories) : null;
  const anomalies = groups.mainMismatches.length + categories.A + categories.C + categories.D + categories.E + unexpectedBrightness;
  const resources = Object.fromEntries(modes.map((mode, index) => [mode, results[index].resources]));
  const result = {
    signature, year, mode: all ? 'all-main-stars-one-year-benchmark' : '600-sample',
    sample_count: 600, sample_months: months, selected_dates: [...selectedDays],
    main_stars_checked: rows.length, ...groups, full_equal: fullEqual, categories, starStats,
    unexpectedBrightness, dependency_changed_charts: baseline ? dependencyChanges.length : null,
    prior_187_category_match: oldCategoriesMatch, baseline187_categories: baseline ? baselineCategories : null,
    status: anomalies ? 'PARTIAL PASS' : 'PASS',
    compatibility: anomalies ? 'unexpected_differences_require_review' : 'only_known_auxiliary_brightness_differences',
    dependencies: Object.fromEntries(modes.map((mode, index) => [mode, results[index].dependencies])),
    resources, wall_seconds: (performance.now() - started) / 1000,
    examples: Object.fromEntries(Object.keys(categories).map(category => [
      category, differences.flatMap(d => d.fields.filter(f => f.category === category).map(f => ({k:d.k, ...f}))).slice(0, 5),
    ])),
  };
  const detailName = (all ? 'benchmark-differences-' : 'differences-') + year + '.json.gz';
  fs.writeFileSync(path.join(output, detailName + '.pending'), zlib.gzipSync(JSON.stringify({differences, dependencyChanges, chartDigests}), {level: 6}));
  fs.renameSync(path.join(output, detailName + '.pending'), path.join(output, detailName));
  atomic(filename, result);
  console.log(JSON.stringify({year, mode: result.mode, count: rows.length, anomalies, dependency_changed_charts: result.dependency_changed_charts, seconds: Math.round(result.wall_seconds)}));
  return result;
}
async function main() {
  const years = benchmarkYear ? [Number(benchmarkYear)] : Array.from({length:77}, (_,i) => 1950+i);
  let cursor = 0;
  // 有界年度并发，各算法在独立子进程中运行；单年性能测试强制只跑该年。
  await Promise.all(Array.from({length: all ? 1 : jobs}, async () => {
    while (cursor < years.length) {
      const year = years[cursor++];
      await audit(year);
    }
  }));
  console.log(JSON.stringify({complete: true, mode: all ? 'single-year-benchmark' : '77-year-samples', years: years.length, signature}));
}
main().catch(error => { console.error(error.stack); process.exitCode = 1; });
