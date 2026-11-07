import http from 'node:http';
import {timingSafeEqual} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {shiftClock} from './lib/ziwei/clock-adjust';
import {generateChart,setBrightnessSchool} from './lib/ziwei/algorithm';
import {calculateTrueSolarTime,resolveZiweiDayOffset,shiftGregorianDate,isValidGregorianDate} from './lib/ziwei/true-solar-time';
import {lunarToSolar} from './lib/ziwei/lunar-solar';
import {SCHOOL_DEFAULT_CONFIG} from './lib/ziwei/school-config';
import type {BirthInfo} from './lib/ziwei/types';
import {detectPatterns} from './lib/ziwei/patterns';

// 计算过程保持同步，不在全局流派设置与排盘之间 await，避免请求互相污染。
export function calculate(data:any){
 if(!data||typeof data!=='object'||Array.isArray(data))throw Error('invalid request object');
 // 数字字符串兼容现有表单；布尔/null不能强制变成0，避免悄悄排成午夜或错误闰月。
 for(const key of ['year','month','day','hour','minute','clockHour','clockMinute','longitude','utc_offset_minutes','clock_adjust_minutes']){const value=data[key];if(value===null||typeof value==='boolean'||(value!==undefined&&typeof value!=='number'&&typeof value!=='string'))throw Error('invalid numeric input');if(typeof value==='string'&&value.trim()===''&&key!=='longitude')throw Error('empty numeric input');}
 if(data.unknown_time!==undefined&&typeof data.unknown_time!=='boolean')throw Error('unknown_time must be boolean');
 if(data.unknown_time===true){
  if(data.time_assumption!=='zi-hour')throw Error('unknown time requires zi-hour assumption');
  if(data.source_birth!==undefined)throw Error('unknown time cannot use source_birth');
  for(const key of ['hour','minute','clockHour','clockMinute','clock_adjust_minutes','utc_offset_minutes'])if(data[key]!==undefined)throw Error('unknown time cannot include clock or correction fields');
 }else if(data.time_assumption!==undefined)throw Error('time assumption requires unknown_time=true');
 if(data.is_leap_month!==undefined&&typeof data.is_leap_month!=='boolean')throw Error('invalid leap-month flag');
 if(data.calendar_type!==undefined&&!['solar','lunar'].includes(data.calendar_type))throw Error('invalid calendar type');
 if(data.school_config!==undefined){if(!data.school_config||typeof data.school_config!=='object'||Array.isArray(data.school_config))throw Error('invalid school config');for(const key of Object.keys(data.school_config))if(!Object.hasOwn(SCHOOL_DEFAULT_CONFIG,key))throw Error('unknown school configuration');}
 const cfg={...SCHOOL_DEFAULT_CONFIG,...data.school_config};
 // 原仓库只有配置类型而未公开相应patch实现；非默认选择明确拒绝，不假装支持。
 for(const key of ['gengYearSihua','tianmaSchool','tiankongSchool','jiekongSchool','kuiyueSchool','tianshiTianshang','changshengSchool'] as const){if(cfg[key]!==SCHOOL_DEFAULT_CONFIG[key])throw Error('configuration not implemented in source snapshot');}
 if(!['default','QS','XD1','ZZ','XD2'].includes(cfg.brightnessSchool))throw Error('invalid brightnessSchool');
 if(!['split','prev-month','origin-month','next-month'].includes(cfg.leapMonth))throw Error('invalid leapMonth');
 if(!['next-day','current-day','all-current','day-cur-time-next'].includes(cfg.lateZishi))throw Error('invalid lateZishi');
 let birth:BirthInfo;
 // 原生BirthInfo.hour是子起0的地支索引；公共表单的hour是0–23钟表时，两个入口不可混用。
 if(data.unknown_time===true){
  const year=Number(data.year),month=Number(data.month),day=Number(data.day);
  if(![year,month,day].every(Number.isInteger)||year<1900||year>2100)throw Error('invalid unknown-time date');
  const date=data.calendar_type==='lunar'?lunarToSolar(year,month,day,Boolean(data.is_leap_month)):{year,month,day};
  if(!date||!isValidGregorianDate(date.year,date.month,date.day))throw Error('invalid calendar date');
  if(data.longitude!==undefined&&data.longitude!==''&&(!Number.isFinite(Number(data.longitude))||Math.abs(Number(data.longitude))>180))throw Error('invalid longitude');
  // 无真实钟表时间：保持输入日（农历仅历法换算），直接使用来源子时索引0。
  // 不调用真太阳时、shiftClock、lateZishi日偏移，不伪造origInput。
  birth={...date,hour:0,gender:data.gender,name:String(data.name??'').slice(0,80)};
 }
 else if(data.source_birth){const b=data.source_birth;if(typeof b!=='object'||Array.isArray(b))throw Error('invalid native birth');birth={year:b.year,month:b.month,day:b.day,hour:b.hour,gender:b.gender,...(typeof b.name==='string'?{name:b.name.slice(0,80)}:{})};}
 else{
  const year=Number(data.year),month=Number(data.month),day=Number(data.day);let clockHour=Number(data.clockHour??data.hour),clockMinute=Number(data.clockMinute??data.minute??0);
  if(![year,month,day,clockHour,clockMinute].every(Number.isInteger)||year<1900||year>2100||clockHour<0||clockHour>23||clockMinute<0||clockMinute>59)throw Error('invalid date or clock');
  const date=data.calendar_type==='lunar'?lunarToSolar(year,month,day,Boolean(data.is_leap_month)):{year,month,day};
  if(!date||!isValidGregorianDate(date.year,date.month,date.day))throw Error('invalid calendar date');
  const longitude=data.longitude===undefined||data.longitude===''?undefined:Number(data.longitude);
  if(longitude!==undefined&&(!Number.isFinite(longitude)||Math.abs(longitude)>180))throw Error('invalid longitude');
  if(data.clock_adjust_minutes!==undefined&&data.clock_adjust_minutes!==0){const delta=Number(data.clock_adjust_minutes);if(!Number.isInteger(delta)||Math.abs(delta)>180)throw Error('invalid clock adjustment');const adjusted=shiftClock({clockHour:String(clockHour),clockMinute:String(clockMinute)},delta);if(!adjusted)throw Error('clock adjustment crosses date; explicit input required');clockHour=Number(adjusted.clockHour);clockMinute=Number(adjusted.clockMinute);}
  const utcOffsetMinutes=data.utc_offset_minutes===undefined?undefined:Number(data.utc_offset_minutes);if(utcOffsetMinutes!==undefined&&(!Number.isInteger(utcOffsetMinutes)||Math.abs(utcOffsetMinutes)>840))throw Error('invalid standard time zone');
  // 复用来源均时差与跨日规则，先确定真太阳时日偏移，再生成最终公历日和地支索引。
  const solar=calculateTrueSolarTime({...date,clockHour,clockMinute,longitude,utcOffsetMinutes});
  const shifted=shiftGregorianDate(date,resolveZiweiDayOffset(solar,cfg.lateZishi));
  birth={...shifted,hour:solar.branch,gender:data.gender,name:String(data.name??'').slice(0,80),longitude,origInput:{...date,clockHour,clockMinute}};
 }
 if(!['male','female'].includes(birth.gender)||!Number.isInteger(birth.year)||birth.year<1900||birth.year>2100)throw Error('invalid birth information');
 if(![birth.month,birth.day,birth.hour].every(Number.isInteger)||birth.hour<0||birth.hour>11||!isValidGregorianDate(birth.year,birth.month,birth.day))throw Error('invalid native date or branch');
 try{setBrightnessSchool(cfg.brightnessSchool);const chart=generateChart(birth,{leapMonth:cfg.leapMonth});return {...chart,detectedPatterns:detectPatterns(chart),...(data.unknown_time===true?{unknown_time:true,time_assumption:'zi-hour'}:{})};}
 finally{setBrightnessSchool('default');}
}
const server=http.createServer(async(req,res)=>{
 res.setHeader('Content-Type','application/json; charset=utf-8');
 const expected=process.env.ZIWEI_INTERNAL_TOKEN??'';const supplied=req.headers.authorization??'';const allowed=Buffer.from('Bearer '+expected);const given=Buffer.from(supplied);if(!expected||allowed.length!==given.length||!timingSafeEqual(allowed,given)){res.writeHead(401);res.end('{}');return;}
 if(req.method==='GET'&&req.url==='/health'){res.end(JSON.stringify({status:'ok',source:'ff9a1470ebe652e57b9d690f5d01db9a04f47aae'}));return;}
 if(req.method!=='POST'||req.url!=='/chart'){res.writeHead(404);res.end('{}');return;}
 // 不返回CORS许可；仍必须验证内部凭据，因为跨源简单请求也可能到达环回服务。
 if(!req.headers['content-type']?.startsWith('application/json')){res.writeHead(415);res.end('{}');return;}
 try{let body='';for await(const chunk of req){body+=chunk;if(Buffer.byteLength(body)>16384)throw Error('request too large');}const chart=calculate(JSON.parse(body));res.end(JSON.stringify(chart));}
 catch(e){const message=e instanceof Error?e.message:'';const safe=['unknown_time must be boolean','unknown time requires zi-hour assumption','unknown time cannot use source_birth','unknown time cannot include clock or correction fields','time assumption requires unknown_time=true'];res.writeHead(422);res.end(JSON.stringify({error:'ZIWEI_INVALID_INPUT_OR_CALCULATION_FAILED',...(safe.includes(message)?{detail:message}:{})}));}
});
server.requestTimeout=10000;server.headersTimeout=10000;server.timeout=10000;
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){if(!process.env.ZIWEI_INTERNAL_TOKEN||process.env.ZIWEI_INTERNAL_TOKEN.length<32)throw Error('ZIWEI_INTERNAL_TOKEN must contain at least 32 characters');server.listen(Number(process.env.ZIWEI_PORT??8766),'127.0.0.1');}
