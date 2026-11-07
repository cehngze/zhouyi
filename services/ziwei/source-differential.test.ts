import assert from 'node:assert/strict';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {calculate} from './server';
const root=process.argv[2];
if(!root)throw Error('Usage: node --import tsx source-differential.test.ts <original source archive root>');
const imported=await import(pathToFileURL(path.join(root,'lib/ziwei/algorithm.ts')).href);
const upstream=imported.default??imported;
let checks=0;
for(const year of [1950,1988,1990,2000,2023])for(const hour of [0,5,11])for(const gender of ['male','female'] as const)for(const brightness of ['default','QS','XD1','ZZ','XD2'])for(const leap of ['split','prev-month','next-month','origin-month']){
 const birth={year,month:3,day:25,hour,gender};
 const actual=calculate({source_birth:birth,school_config:{brightnessSchool:brightness,leapMonth:leap}});
 const {detectedPatterns,...core}=actual;
 upstream.setBrightnessSchool(brightness);
 const expected=upstream.generateChart(birth,{leapMonth:leap});
 assert.deepEqual(core,expected);assert.ok(Array.isArray(detectedPatterns));checks++;
}
upstream.setBrightnessSchool('default');
console.log(`PASS: ${checks} independent source/adapter complete-chart comparisons (5 years, 3 hours, both genders, 5 schools, 4 leap policies)`);
