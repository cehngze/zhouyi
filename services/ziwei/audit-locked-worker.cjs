/* 审计专用子进程，每次只加载一套算法与依赖，避免 require 缓存和全局配置交叉污染。 */
const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');
const started = performance.now();
const cpuStarted = process.cpuUsage();

process.once('message', job => {
  try {
    const entryRequire = createRequire(path.join(job.dependencyRoot, 'package.json'));
    entryRequire('tsx/cjs');
    const algorithm = require(job.algorithmEntry);
    const dependencies = {};
    const loadedFiles = Object.keys(require.cache).filter(file => file.includes(path.sep + 'node_modules' + path.sep));
    for (const file of loadedFiles) {
      if (job.mode === 'historical' && !file.startsWith(job.dependencyRoot + path.sep + 'node_modules' + path.sep)) {
        throw Error('Historical dependency escaped independent runtime: ' + file);
      }
      let dir = path.dirname(file);
      while (dir !== path.dirname(dir)) {
        const pkg = path.join(dir, 'package.json');
        if (fs.existsSync(pkg)) {
          const info = JSON.parse(fs.readFileSync(pkg, 'utf8'));
          if (info.name && info.version) {
            dependencies[info.name] = info.version;
            break;
          }
        }
        dir = path.dirname(dir);
      }
    }
    const charts = [];
    const mainStars = [];
    for (const row of job.rows) {
      const birth = {year: row.year, month: row.month, day: row.day, hour: row.hour, gender: row.gender};
      let chart;
      if (job.mode === 'current') {
        const {detectedPatterns, ...core} = algorithm.calculate({
          source_birth: birth, school_config: {brightnessSchool: 'XD2', leapMonth: 'split'},
        });
        chart = core;
      } else {
        algorithm.setBrightnessSchool('XD2');
        chart = algorithm.generateChart(birth, {leapMonth: 'split'});
      }
      const palace = chart.palaces.find(p => p.branch === chart.mingGongBranch);
      const first = palace.stars.find(s => s.type === 'major')?.name || '';
      mainStars.push({k: row.k, ms: first});
      if (row.fullSample) charts.push({k: row.k, chart});
    }
    const cpu = process.cpuUsage(cpuStarted);
    const result = {
      charts, mainStars, dependencies,
      resources: {
        wall_seconds: (performance.now() - started) / 1000,
        cpu_seconds: (cpu.user + cpu.system) / 1e6,
        peak_rss_bytes: process.resourceUsage().maxRSS * 1024,
      },
    };
    process.send({ok: true, result}, () => process.exit(0));
  } catch (error) {
    process.send({ok: false, error: error.stack}, () => process.exit(1));
  }
});
