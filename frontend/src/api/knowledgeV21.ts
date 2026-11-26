import api from './client';
import type {Entity,Passage} from './knowledgeV2';
const get=async<T>(url:string,signal?:AbortSignal)=>(await api.get<T>('/ziwei/knowledge-v21'+url,{signal,timeout:60000})).data;
export interface Reference {source_passage_id:string;original_sha256:string;book_title:string;edition:string;volume:number;chapter_title:string;source:string;license:string;evidence_text?:string|null;value?:string}
export interface Condition {text:string;dynamic_template:boolean;source_code:{path:string;line:number;normalized_lf_sha256:string}}
export interface Mapping {stem:string;transformation:string;star:string}
export interface Profile {entity:Entity;profile_kind:string;notice:string;extraction_status:string;human_verification:string;references:Reference[];related_entities:Entity[];basic_terms:{definition:string|null;group_labels:string[]};fields?:Record<string,{value:string|null;candidates:Reference[]}>;placement_system?:{name:string;source_code:{path:string;line:number;normalized_lf_sha256:string}};transformations?:Mapping[];native_mappings?:Mapping[];native_rule?:{function_name:string;condition_templates:Record<string,Condition[]>;source_code:{path:string;line:number;normalized_lf_sha256:string}}|null}
export const catalogue=(_:string,signal?:AbortSignal)=>get<{profiles:{entity_id:string;entity_type:string;canonical_name:string}[];stats:{entities:number;automatic_relations:number;relation_statuses:Record<string,number>};notice:string}>('/catalogue',signal);
export const profile=(id:string,signal?:AbortSignal)=>id?get<Profile>('/profiles/'+encodeURIComponent(id),signal):Promise.resolve(null);
export const search=(params:string,signal?:AbortSignal)=>get<{items:Passage[];total:number;notice:string}>('/search?'+params,signal);
export const palace=(key:string,signal?:AbortSignal)=>{const [id,branch]=key.split(':');return get<{note:string;fact_origin:string;historical_sources:{query:string;items:Passage[]}[];knowledge_relations:{relation_type:string;status:string;subject?:string;predicate?:string;object?:string;rule?:{rule_name:string}}[]}>('/records/'+id+'/palaces/'+branch,signal);};
