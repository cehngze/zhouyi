// Whitelisted code metadata only. Never exports STAR_DESCRIPTIONS or course prose.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import {getSiHuaByStem} from '../../services/ziwei/lib/ziwei/sihua.ts';
import {STEMS,SI_HUA_TABLE} from '../../services/ziwei/lib/ziwei/constants.ts';
const root=path.resolve(import.meta.dirname,'../..');
const require=createRequire(import.meta.url);
const ts=require(path.join(root,'frontend/node_modules/typescript'));
const sha=s=>createHash('sha256').update(s).digest('hex');
const files=['algorithm.ts','patterns.ts','sihua.ts','constants.ts','types.ts','yunxian-context.ts'];
const source_files=Object.fromEntries(files.map(name=>{const relative='services/ziwei/lib/ziwei/'+name;return [relative,sha(fs.readFileSync(path.join(root,relative),'utf8').replaceAll('\r\n','\n'))];}));
const text=fs.readFileSync(path.join(root,'services/ziwei/lib/ziwei/patterns.ts'),'utf8').replaceAll('\r\n','\n');
const file=ts.createSourceFile('patterns.ts',text,ts.ScriptTarget.Latest,true);
const literal=node=>ts.isStringLiteral(node)||ts.isNoSubstitutionTemplateLiteral(node)?node.text:ts.isTemplateExpression(node)?node.getText(file):null;
const variants=node=>ts.isConditionalExpression(node)?[...variants(node.whenTrue),...variants(node.whenFalse)]:literal(node)==null?[]:[literal(node)];
const patterns=[];
function location(node){return {path:'services/ziwei/lib/ziwei/patterns.ts',line:file.getLineAndCharacterOfPosition(node.getStart(file)).line+1,normalized_lf_sha256:source_files['services/ziwei/lib/ziwei/patterns.ts']};}
for(const fn of file.statements){
  if(!ts.isFunctionDeclaration(fn)||!fn.name?.text.startsWith('detect'))continue;
  const conditions={required:[],bonus:[],breaking:[]},names=[];
  function item(node,role){const value=literal(node);if(value!=null)conditions[role].push({text:value,dynamic_template:ts.isTemplateExpression(node),source_code:location(node),extraction_status:'candidate'});}
  function walk(node){
    if(ts.isVariableDeclaration(node)&&Object.hasOwn(conditions,node.name.getText(file))&&node.initializer&&ts.isArrayLiteralExpression(node.initializer))for(const e of node.initializer.elements)item(e,node.name.getText(file));
    if(ts.isCallExpression(node)&&ts.isPropertyAccessExpression(node.expression)&&node.expression.name.text==='push'){
      const receiver=node.expression.expression.getText(file);
      if(Object.hasOwn(conditions,receiver))for(const a of node.arguments)item(a,receiver);
      if(receiver==='patterns')for(const a of node.arguments)if(ts.isObjectLiteralExpression(a))for(const p of a.properties)if(ts.isPropertyAssignment(p)&&p.name.getText(file)==='name')names.push(...variants(p.initializer));
    }
    ts.forEachChild(node,walk);
  }
  walk(fn);
  for(const name of names)patterns.push({name,function_name:fn.name.text,source_code:location(fn),condition_templates:conditions,
    extraction_status:'candidate',condition_authority:'existing_native_runtime_only',dynamic_name_template:name.includes('${')});
}
const majors=['紫微','天机','太阳','武曲','天同','廉贞','天府','太阴','贪狼','巨门','天相','天梁','七杀','破军'];
const algorithm=fs.readFileSync(path.join(root,'services/ziwei/lib/ziwei/algorithm.ts'),'utf8').replaceAll('\r\n','\n');
const groups=[];
for(const [start,end,name] of [['紫微系六星','天府系八星','紫微系'],['天府系八星','辅星（六吉六煞）','天府系']]){
  const begin=algorithm.indexOf(start),finish=algorithm.indexOf(end,begin+start.length);
  if(begin<0||finish<0)throw Error('Native placement-group comment delimiters changed');
  const section=algorithm.slice(begin,finish);
  groups.push({name,stars:majors.filter(s=>new RegExp("(?:^\\s*'"+s+"'\\s*:|^\\s*//\\s*"+s+"[：:])",'m').test(section)),extraction_status:'candidate',
    source_code:{path:'services/ziwei/lib/ziwei/algorithm.ts',line:algorithm.slice(0,begin).split('\n').length,normalized_lf_sha256:source_files['services/ziwei/lib/ziwei/algorithm.ts']},
    note:'源码排布分组注释；与古籍北斗/南斗/中天口径分开，不作为原典定义'});
}
if(groups[0].stars.length!==6||groups[1].stars.length!==8||new Set(groups.flatMap(g=>g.stars)).size!==14)throw Error('Source placement groups are not an exact six/eight partition');
const transforms=[];
for(let i=0;i<10;i++){
 const computed=getSiHuaByStem(i);
 for(const [j,label] of ['禄','权','科','忌'].entries()){
  if(computed[label]!==SI_HUA_TABLE[i][j])throw Error('Native helper and native table disagree');
  transforms.push({stem:STEMS[i],stem_index:i,transformation:'化'+label,star:computed[label],status:'computed',
   relation_type:'source_reference',data_kind:'native_rule_mapping',extraction_status:'candidate',
   source_code:{path:'services/ziwei/lib/ziwei/sihua.ts',symbol:'getSiHuaByStem',normalized_lf_sha256:source_files['services/ziwei/lib/ziwei/sihua.ts']},license:'MIT code'});
 }
}
const result={version:'native-knowledge/1',upstream_commit:'ff9a1470ebe652e57b9d690f5d01db9a04f47aae',source_files,
 stems:STEMS,major_stars:majors,placement_groups:groups,transformations:transforms,patterns,
 excluded:['STAR_DESCRIPTIONS','STAR_DETAIL','STAR_DB','heming-knowledge prose','docs/tianji-ziwei','pattern.description'],
 note:'条件是AST提取的可能分支，不是已成立条件；命盘结果继续由原生引擎计算'};
const output=process.argv[2];if(!output)throw Error('Explicit output path required');
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({output,patterns:patterns.length,transforms:transforms.length,groups:groups.map(g=>({name:g.name,stars:g.stars}))}));
