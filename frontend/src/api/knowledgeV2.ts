import api from './client';
const base='/ziwei/knowledge-v2';
const get=async<T>(url:string,signal?:AbortSignal)=>(await api.get<T>(base+url,{signal,timeout:60000})).data;
export interface Entity {entity_id:string;entity_type:string;canonical_name:string;aliases:string[];description:string|null;verification_status:string}
export interface Passage {book_title:string;passage_id:string;chapter_id:string;chapter_title:string;edition_id:string;edition:string;volume:number;volume_id:string;paragraph_order:number;original_text:string;display_text:string;original_sha256:string;block_type:string;source:string;license:string;license_url:string;entities:Entity[];legacy_paragraph_ids:string[];verification_status:string;hit_reasons?:string[]}
export interface Catalogue {books:{book_id:string;title:string;author:string|null;attributed_author:string|null;source_status:string;introduction:string}[];editions:{edition_id:string;book_id:string;edition_title:string;source_url:string;verification_status:string;license:string;image_reuse_status:string;volume_count:number|null;publication_info:string|null}[];volumes:{volume_id:string;edition_id:string;volume_title:string}[];chapters:{chapter_id:string;volume_id:string;chapter_title:string;parent_chapter_id:string|null;depth:number}[];stats:{passage:number;legacy_passage:number;entity:number;relation:number;relation_statuses:Record<string,number>}}
export interface Context {selected_passage_id:string;chapter_title:string;paragraphs:Passage[];previous_passage_id:string|null;next_passage_id:string|null}
export interface Relation {relation_id:string;subject_entity_id:string;object_entity_id:string;relation_type:string;source_passage_id:string;evidence_text:string;extraction_method:string;verification_status:string}
export interface Claim {claim_id:string;claim_text:string;source_passage_id:string;edition_id:string;school:string;verification_status:string;book_title:string;volume:number;chapter_title:string}
export interface EntityDetails {entity:Entity;related_entities:Entity[];relations:Relation[];claims:Claim[];passages:Passage[];note:string}
export const catalogue=(_:string,signal?:AbortSignal)=>get<Catalogue>('/catalogue',signal);
export const search=(params:string,signal?:AbortSignal)=>get<{items:Passage[];total:number;status:string}>('/search?'+params,signal);
export const context=(id:string,signal?:AbortSignal)=>id?get<Context>('/context/'+encodeURIComponent(id),signal):Promise.resolve(null);
export const entity=(id:string,signal?:AbortSignal)=>id?get<EntityDetails>('/entities/'+encodeURIComponent(id),signal):Promise.resolve(null);
export const compare=(ids:string,signal?:AbortSignal)=>ids?get<{left:Passage;right:Passage;same_edition:boolean;note:string}>('/compare?'+ids,signal):Promise.resolve(null);
export const palace=(key:string,signal?:AbortSignal)=>{const [id,branch]=key.split(':');return get<{note:string;fact_origin:string;historical_sources:{query:string;items:Passage[]}[];rule_evidence:{rule_id:string;links:{verification_status:string}[]}[]}>('/records/'+id+'/palaces/'+branch,signal);};
