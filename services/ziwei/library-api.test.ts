import assert from 'node:assert/strict';
import {generateChart} from './lib/ziwei/algorithm';
import {getDaXianSiHua,getLiuNianSiHua,getLiuYueSiHua,getLiuRiSiHua,getLiuShiSiHua} from './lib/ziwei/sihua';
import {getDaXianIndexForAge,getDaXianIndexForYear,getDaXianYears} from './lib/ziwei/yunxian-context';
import {jiangQianShenByBranch,suiQianShenByBranch,boshiShenByStem} from './lib/ziwei/shier-shen';
let checks=0;
function check(value:boolean){assert.ok(value);checks++;}
const chart=generateChart({year:1990,month:5,day:15,hour:5,gender:'male'});
for(let stem=0;stem<10;stem++)for(const gender of ['male','female'] as const){const values=boshiShenByStem(stem,gender);check(values.length===12);check(new Set(values).size===12);}
for(let branch=0;branch<12;branch++)for(const values of [jiangQianShenByBranch(branch),suiQianShenByBranch(branch)]){check(values.length===12);check(new Set(values).size===12);}
for(let i=0;i<chart.daXians.length;i++){const dx=chart.daXians[i];check(getDaXianIndexForAge(chart,dx.startAge)===i);check(getDaXianIndexForAge(chart,dx.endAge)===i);const years=getDaXianYears(chart,i);check(years.length===10);check(getDaXianIndexForYear(chart,years[0])===i);check(Object.keys(getDaXianSiHua(chart,i)!.transforms).length===4);}
for(const result of [getLiuNianSiHua(2026),getLiuYueSiHua(2,3),getLiuRiSiHua(2023,2,1,true),getLiuShiSiHua(0,11)]){check(result!==null);check(Object.keys(result!.transforms).length===4);check(result!.stemIndex>=0&&result!.stemIndex<10);}
console.log(`PASS: ${checks} real library API assertions (advanced sihua, yunxian boundaries, three twelve-shen arrays)`);
