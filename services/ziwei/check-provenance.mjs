import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// 可选参数是下载的原始来源提交目录；不从开发机绝对路径或网络隐式获取源码。
const root = fileURLToPath(new URL('../../', import.meta.url));
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'docs/ziwei-source-manifest.json'), 'utf8'));
const hash = p => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
let checked = 0;
for (const entry of manifest.entries) {
  if (hash(path.join(root, entry.target)) !== entry.migratedSha256) throw new Error(`Migrated source changed: ${entry.target}`);
  if (process.argv[2] && hash(path.join(process.argv[2], entry.source)) !== entry.upstreamSha256) throw new Error(`Upstream source mismatch: ${entry.source}`);
  checked++;
}
console.log(`Provenance assertions passed: ${checked} migrated files; upstream ${manifest.commit}; original checkout compared: ${Boolean(process.argv[2])}`);
