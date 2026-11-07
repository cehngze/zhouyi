import {readdirSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
for(const f of readdirSync('scripts/regression').filter(f=>f.endsWith('.test.ts'))){const r=spawnSync(process.execPath,['--import','tsx','scripts/regression/'+f],{stdio:'inherit'});if(r.status!==0)process.exit(r.status??1);}
