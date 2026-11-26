"""Reuse a deterministic export of existing TS helpers and compiler AST."""
import hashlib
import json
from pathlib import Path
from ..ziwei_kb_v2 import store as base_store
from ..ziwei_knowledge import KnowledgeUnavailable

ROOT=Path(__file__).resolve().parents[4]
SNAPSHOT=ROOT/'backend/data/ziwei/native-knowledge-ff9a1470.json'
SNAPSHOT_SHA256='a5db841b59b12e5b17e00bbfda975d977b2e81ef510e9ebad72a30c052efd2ee'
COMMIT='ff9a1470ebe652e57b9d690f5d01db9a04f47aae'


def snapshot():
    raw=SNAPSHOT.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SNAPSHOT_SHA256:raise KnowledgeUnavailable('Native knowledge export checksum mismatch')
    data=json.loads(raw)
    for name,wanted in data['source_files'].items():
        text=(ROOT/name).read_text(encoding='utf8').replace('\r\n','\n')
        if hashlib.sha256(text.encode()).hexdigest()!=wanted:raise KnowledgeUnavailable('Native code changed; regenerate metadata explicitly')
    assert data['upstream_commit']==COMMIT and len(data['transformations'])==40
    return data


def signature():
    files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')}
    return base_store.identity('kb-v21/1',base_store.signature(),SNAPSHOT_SHA256,files)
