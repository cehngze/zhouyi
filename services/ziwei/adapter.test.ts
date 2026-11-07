import assert from 'node:assert/strict';
import {calculate} from './server';
const base={year:2000,month:2,day:29,hour:23,minute:30,gender:'male'};
assert.equal(calculate(base).birthInfo.day,1);
assert.equal(calculate(base).birthInfo.month,3);
assert.equal(calculate({...base,school_config:{lateZishi:'current-day'}}).birthInfo.day,29);
assert.equal(calculate({...base,school_config:{lateZishi:'day-cur-time-next'}}).birthInfo.day,29);
for(const bad of [{...base,month:2,day:30},{...base,calendar_type:'unknown'},{...base,school_config:{unknown:1}}, {source_birth:{year:2000,month:2,day:30,hour:0,gender:'male'}},{source_birth:{year:2000,month:2,day:29,hour:12,gender:'male'}},{...base,longitude:181},{...base,clock_adjust_minutes:60},{...base,school_config:{tianmaSchool:'month-branch'}},null,[]])assert.throws(()=>calculate(bad));
const lunar=calculate({year:2023,month:2,day:1,hour:12,gender:'female',calendar_type:'lunar',is_leap_month:true});
for(const bad of [{...base,hour:false},{...base,minute:null},{...base,is_leap_month:'false'},{...base,longitude:true}])assert.throws(()=>calculate(bad));
assert.equal(lunar.birthInfo.month,3);assert.equal(lunar.birthInfo.day,22);
assert.equal(calculate({...base,hour:9,clock_adjust_minutes:-60}).birthInfo.hour,4);
assert.equal(calculate({...base,hour:9}).birthInfo.hour,5);
for(const school of ['default','QS','XD1','ZZ','XD2']){const a=calculate({...base,school_config:{brightnessSchool:school}});calculate({...base,school_config:{brightnessSchool:'XD2'}});assert.deepEqual(calculate({...base,school_config:{brightnessSchool:school}}),a);}
console.log('PASS: 27 adapter assertions (leap date, midnight/month boundary, school reset, invalid native inputs, strict boolean/null handling, explicit clock adjustment)');
