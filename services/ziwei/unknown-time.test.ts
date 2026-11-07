import assert from 'node:assert/strict';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {calculate} from './server';

const root=process.argv[2];
if(!root)throw Error('Pass the exact independent source archive root');
async function original(file:string){const m=await import(pathToFileURL(path.join(root,'lib/ziwei',file+'.ts')).href);return m.default??m;}
const source=await original('algorithm'),lunar=await original('lunar-solar'),solar=await original('true-solar-time');
let comparisons=0,checks=0;
const dates=[{year:1990,month:5,day:15}, {year:2024,month:2,day:30,calendar_type:'lunar'},
 {year:2023,month:2,day:15,calendar_type:'lunar',is_leap_month:true},
 {year:2023,month:2,day:16,calendar_type:'lunar',is_leap_month:true}];
try{
 for(const date of dates)for(const gender of ['male','female'])for(const brightness of ['default','QS','XD1','ZZ','XD2'])for(const leap of ['split','prev-month','next-month','origin-month']){
  const input={...date,gender,unknown_time:true,time_assumption:'zi-hour',school_config:{brightnessSchool:brightness,leapMonth:leap}};
  const actual=calculate(input);
  const {unknown_time,time_assumption,detectedPatterns,...core}=actual;
  assert.equal(unknown_time,true);assert.equal(time_assumption,'zi-hour');
  const day=date.calendar_type==='lunar'?lunar.lunarToSolar(date.year,date.month,date.day,!!date.is_leap_month):{year:date.year,month:date.month,day:date.day};
  source.setBrightnessSchool(brightness);
  const expected=source.generateChart({...day,hour:0,gender,name:''},{leapMonth:leap});
  assert.deepEqual(core,expected);assert.equal(core.birthInfo.hour,0);assert.equal(core.birthInfo.origInput,undefined);
  comparisons++;
 }
 const base={year:1990,month:5,day:15,gender:'male',unknown_time:true,time_assumption:'zi-hour'};
 const expected=calculate(base);
 for(const longitude of [-180,-74,0,87.6,120,180])for(const lateZishi of ['next-day','current-day','all-current','day-cur-time-next']){
  assert.deepEqual(calculate({...base,longitude,school_config:{lateZishi}}),expected);checks++;
 }
 for(const bad of [{unknown_time:'true'},{unknown_time:1},{unknown_time:null},{time_assumption:undefined},{time_assumption:'midnight'},
  {hour:0},{hour:8,minute:0},{clockHour:23},{clock_adjust_minutes:60},{utc_offset_minutes:480},{source_birth:{year:1990,month:5,day:15,hour:0,gender:'male'}},
  {gender:''},{month:2,day:30},{calendar_type:'lunar',is_leap_month:true,year:2024,month:2}, {unknown_time:false},{unknown_time:undefined}]){
  assert.throws(()=>calculate({...base,...bad}));checks++;
 }
 // Known clock inputs still follow the exact independent source preprocessor.
 for(const hour of [0,8,23])for(const longitude of [-74,120])for(const lateZishi of ['next-day','current-day']){
  const date={year:1990,month:5,day:15};
  const time=solar.calculateTrueSolarTime({...date,clockHour:hour,clockMinute:30,longitude});
  const day=solar.shiftGregorianDate(date,solar.resolveZiweiDayOffset(time,lateZishi));
  source.setBrightnessSchool('default');
  const expected=source.generateChart({...day,hour:time.branch,gender:'female',name:'',longitude,origInput:{...date,clockHour:hour,clockMinute:30}},{leapMonth:'split'});
  const actual=calculate({...date,hour,minute:30,longitude,gender:'female',school_config:{lateZishi}});
  const {detectedPatterns,...core}=actual;assert.deepEqual(core,expected);checks++;
 }
 console.log(`PASS: ${comparisons} independent unknown-time full-chart comparisons; ${checks} longitude/date/validation/known-clock checks`);
}finally{source.setBrightnessSchool('default');}
