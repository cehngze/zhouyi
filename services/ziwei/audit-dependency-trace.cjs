/* 原有 --all-main-stars 单年度性能验收专用，只记录模块解析，不改变返回值。 */
const fs = require('node:fs');
const path = require('node:path');
const Module = require('node:module');
const originalLoad = Module._load;
const resolved = new Map();
const names = new Set(['iztro', 'lunar-javascript', 'lunar-typescript', 'lunar-lite']);
Module._load = function(request, parent, isMain) {
  const result = originalLoad.apply(this, arguments);
  if (names.has(request)) {
    const file = Module._resolveFilename(request, parent);
    let dir = path.dirname(file);
    while (dir !== path.dirname(dir)) {
      const pkg = path.join(dir, 'package.json');
      if (fs.existsSync(pkg)) {
        const info = JSON.parse(fs.readFileSync(pkg, 'utf8'));
        if (info.name === request) {
          resolved.set(file, {name: request, version: info.version, file});
          break;
        }
      }
      dir = path.dirname(dir);
    }
  }
  return result;
};
process.on('exit', code => {
  const cpu = process.cpuUsage();
  const data = {
    exit_code: code, packages: [...resolved.values()],
    node_cpu_seconds: (cpu.user + cpu.system) / 1e6,
    node_peak_rss_bytes: process.resourceUsage().maxRSS * 1024,
  };
  fs.writeFileSync(process.env.ZIWEI_AUDIT_TRACE_FILE, JSON.stringify(data, null, 2));
});
