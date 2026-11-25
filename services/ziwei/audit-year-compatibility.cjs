/* 在固定历史源码上逐年恢复对照。部署依赖版本单独记录，生产引擎 c25dd495 未执行。 */
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
require('tsx/cjs');
const base = process.argv[2];
const source = process.argv[3];
const all = process.argv.includes('--all-main-stars');
if (!base || !source) throw Error('Usage: node audit-year-compatibility.cjs <annual-audit> <historical-root> [--all-main-stars]');
const tree = JSON.parse(fs.readFileSync(path.join(base,'public-tree.json'),'utf8'));
if (tree.sha !== '0e39b5c9a17e707291f20ef3cc125b3e885351d4') throw Error('Historical commit mismatch');
for (const entry of tree.tree.filter(x=>x.type==='blob' && x.path.startsWith('lib/ziwei/'))) {
  const file = fs.readFileSync(path.join(source,entry.path));
  const hash = crypto.createHash('sha1').update(Buffer.from('blob '+file.length+'\0')).update(file).digest('hex');
  if(hash !== entry.sha)throw Error('Historical Git blob mismatch '+entry.path);
}
const historical = require(path.join(source,'lib/ziwei/algorithm.ts'));
const current = require('./server.ts');
function installedVersion(name) {
  let dir=path.dirname(require.resolve(name));
  while(dir!==path.dirname(dir)){
    const file=path.join(dir,'package.json');
    if(fs.existsSync(file)){
      const info=JSON.parse(fs.readFileSync(file,'utf8'));
      if(info.name===name)return info.version;
    }
    dir=path.dirname(dir);
  }
  throw Error('Dependency metadata missing '+name);
}
const dependencies=Object.fromEntries(['iztro','lunar-javascript','lunar-typescript'].map(n=>[n,installedVersion(n)]));
const version = crypto.createHash('sha256').update(fs.readFileSync(__filename)).digest('hex');
const stars = new Set(['天刑','天姚','天喜','解神','大耗','月德','旬空','副截','截空']);
function diffs(a,b,p='',out=[]) {
  if(JSON.stringify(a)===JSON.stringify(b))return out;
  if(a && b && typeof a==='object' && typeof b==='object'){
    for(const key of new Set([...Object.keys(a),...Object.keys(b)]))diffs(a[key],b[key],p+'.'+key,out);
  } else out.push({field:p, historical:a??null, current:b??null});
  return out;
}
function first(chart) {
  return chart.palaces.find(p=>p.branch===chart.mingGongBranch).stars.find(s=>s.type==='major')?.name || '';
}
function category(diff) {
  if(/brightness/.test(diff.field))return 'B';
  if(/siHua/.test(diff.field))return 'C';
  if(/mingGong|shenGong|isMingGong|isShenGong/.test(diff.field))return 'D';
  if(/\.stars/.test(diff.field))return 'A';
  return 'E';
}
for(let year=1950;year<=2026;year++){
  const infile=path.join(base,'keys-'+year+'.json');
  if(!fs.existsSync(infile))continue;
  const dest=path.join(base,'compatibility-'+year+(all?'-all':'-sample')+'.json');
  const input=fs.readFileSync(infile);
  const hash=crypto.createHash('sha256').update(input).digest('hex');
  if(fs.existsSync(dest)){const prior=JSON.parse(fs.readFileSync(dest));if(prior.version===version&&prior.input_sha256===hash){console.log(year,'resume');continue;}}
  const rows=JSON.parse(input);
  // 每年25个均匀日期，每日12时辰和两性，共600个样本。
  const days=[...new Set(rows.map(r=>r.month+'-'+r.day))];
  const sampled=new Set(Array.from({length:25},(_,i)=>days[Math.floor(i*(days.length-1)/24)]));
  const group={male:{count:0,historical_ms_mismatch:0,current_ms_mismatch:0},female:{count:0,historical_ms_mismatch:0,current_ms_mismatch:0}};
  const hours=Array.from({length:12},()=>({count:0,historical_ms_mismatch:0,current_ms_mismatch:0}));
  const categories={A:0,B:0,C:0,D:0,E:0},examples=[];
  let full=0, equal=0, count=0, hm=0,cm=0, unexpectedBrightness=0;
  const started=Date.now();
  for(const row of rows){
    const sample=sampled.has(row.month+'-'+row.day);
    if(!all&&!sample)continue;
    const birth={year:row.year,month:row.month,day:row.day,hour:row.hour,gender:row.gender};
    historical.setBrightnessSchool('XD2');
    const h=historical.generateChart(birth,{leapMonth:'split'});
    const {detectedPatterns,...c}=current.calculate({source_birth:birth,school_config:{brightnessSchool:'XD2',leapMonth:'split'}});
    count++;
    const hbad=first(h)!==(row.ms||''),cbad=first(c)!==(row.ms||'');
    hm+=Number(hbad);cm+=Number(cbad);
    for(const bucket of [group[row.gender],hours[row.hour]]){
      bucket.count++;bucket.historical_ms_mismatch+=Number(hbad);bucket.current_ms_mismatch+=Number(cbad);
    }
    if(sample){
      full++;
      const delta=diffs(h,c);
      equal+=Number(delta.length===0);
      for(const d of delta){
        const cat=category(d);categories[cat]++;
        if(cat==='B'){
          const match=/palaces\.(\d+)\.stars\.(\d+)\./.exec(d.field);
          if(!match||!stars.has(c.palaces[+match[1]].stars[+match[2]].name))unexpectedBrightness++;
        }
        if(examples.filter(e=>e.category===cat).length<5)examples.push({k:row.k,category:cat,...d});
      }
    }
    if((hbad||cbad)&&examples.filter(e=>e.category==='MS').length<10)
      examples.push({k:row.k,category:'MS',ms:row.ms,historical:first(h),current:first(c)});
  }
  if(full!==600)throw Error('Sample coverage failed '+year);
  const result={version,input_sha256:hash,year,source_engine:'c25dd495 (not executed)',public_commit:tree.sha,dependencies,
    dependency_note:'Existing deployed lunar-typescript is used; public historical lock specifies 1.8.6. Runtime equivalence to that lock is unverified.',
    mode:all?'all-main-stars':'600-main-stars-only',main_stars_checked:count,historical_ms_mismatch:hm,current_ms_mismatch:cm,
    genders:group,hours,full_samples:full,full_equal:equal,categories,unexpectedBrightness,examples,seconds:(Date.now()-started)/1000};
  fs.writeFileSync(dest+'.pending',JSON.stringify(result,null,2));fs.renameSync(dest+'.pending',dest);
  console.log(year,count,full,hm,cm,Math.round(result.seconds)+'s');
}
