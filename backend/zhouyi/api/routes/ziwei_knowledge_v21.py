"""Authenticated automatic knowledge; no annual data or external model access."""
from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy.orm import Session
from zhouyi.auth.authentication import get_current_user
from zhouyi.auth.models import User
from zhouyi.foundation.database import get_db
from zhouyi.features.ziwei_ai.readings import own_record,verified_chart
from zhouyi.features.ziwei_kb_v21 import service

router=APIRouter(prefix='/ziwei/knowledge-v21',tags=['ziwei-knowledge-v21'])

@router.get('/catalogue')
def catalogue(user:User=Depends(get_current_user)):
    return service.catalogue()

@router.get('/profiles/{name}')
def profile(name:str,user:User=Depends(get_current_user)):
    result=service.profile(name)
    if result is None:raise HTTPException(404,'未检索到对应依据')
    return result

@router.get('/relations')
def relations(entity:str|None=None,kind:str|None=None,limit:int=Query(30,ge=1,le=100),offset:int=Query(0,ge=0),user:User=Depends(get_current_user)):
    return service.relations(entity,kind,limit,offset)

@router.get('/search')
def search(q:str=Query('',max_length=200),stars:str=Query('',max_length=200),limit:int=Query(12,ge=1,le=50),offset:int=Query(0,ge=0),
    phrase:bool=False,include_structural:bool=False,star:str|None=None,palace:str|None=None,sihua:str|None=None,pattern:str|None=None,
    book:str|None=None,edition:str|None=None,volume:str|None=None,chapter:str|None=None,user:User=Depends(get_current_user)):
    return service.search(q,limit,stars=stars,offset=offset,phrase=phrase,include_structural=include_structural,
        star=star,palace=palace,sihua=sihua,pattern=pattern,book=book,edition=edition,volume=volume,chapter=chapter)

@router.get('/records/{record_id}/palaces/{branch}')
def palace(record_id:int,branch:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    if not 0<=branch<=11:raise HTTPException(422,'宫位地支序号须为0至11')
    chart,_=verified_chart(own_record(db,record_id,user))
    result=service.palace(chart,branch,user.id,record_id)
    if result is None:raise HTTPException(404,'未检索到对应依据')
    return result
