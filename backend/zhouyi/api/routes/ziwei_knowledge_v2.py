"""Knowledge endpoints; no annual dataset/cache or model transport."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from zhouyi.auth.authentication import get_current_user
from zhouyi.auth.models import User
from zhouyi.foundation.database import get_db
from zhouyi.features.ziwei_kb_v2 import service
from zhouyi.features.ziwei_ai.readings import own_record, verified_chart

router=APIRouter(prefix='/ziwei/knowledge-v2',tags=['ziwei-knowledge-v2'])


def found(value):
    if value is None:raise HTTPException(404,'未检索到对应依据')
    return value


@router.get('/catalogue')
def catalogue(user:User=Depends(get_current_user)):
    return service.catalogue()


@router.get('/search')
def search(q:str=Query('',max_length=200),limit:int=Query(12,ge=1,le=50),offset:int=Query(0,ge=0,le=100000),phrase:bool=False,include_structural:bool=False,
           star:str|None=None,palace:str|None=None,sihua:str|None=None,pattern:str|None=None,
           book:str|None=None,edition:str|None=None,volume:str|None=None,chapter:str|None=None,
           user:User=Depends(get_current_user)):
    return service.search(q,limit,offset=offset,phrase=phrase,include_structural=include_structural,star=star,palace=palace,sihua=sihua,pattern=pattern,
                          book=book,edition=edition,volume=volume,chapter=chapter)


@router.get('/passages/{passage_id}')
def passage(passage_id:str,user:User=Depends(get_current_user)):
    return found(service.passage(passage_id))


@router.get('/context/{passage_id}')
def context(passage_id:str,user:User=Depends(get_current_user)):
    return found(service.context(passage_id))


@router.get('/entities/{entity_id}')
def entity(entity_id:str,user:User=Depends(get_current_user)):
    return found(service.entity(entity_id))


@router.get('/compare')
def compare(left:str,right:str,user:User=Depends(get_current_user)):
    return found(service.compare(left,right))


@router.get('/records/{record_id}/palaces/{branch}')
def palace(record_id:int,branch:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    if not 0<=branch<=11:raise HTTPException(422,'宫位地支序号须为0至11')
    chart,_=verified_chart(own_record(db,record_id,user))
    return found(service.palace(chart,branch))
