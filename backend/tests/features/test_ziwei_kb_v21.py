"""Fixed-source golden retrieval cases and automatic/computed boundary checks."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zhouyi.features.ziwei_kb_v2 import service as base,store as bs,ontology
from zhouyi.features.ziwei_kb_v21 import engine,native,service
from zhouyi.features.ziwei_knowledge import KnowledgeUnavailable

ROOT=Path(__file__).resolve().parents[3]

class KnowledgeV21Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.env=patch.dict(os.environ,{'ZIWEI_KB_V2_DB':str(Path(cls.tmp.name)/'base.sqlite'),'ZIWEI_KB_V21_DB':str(Path(cls.tmp.name)/'auto.sqlite')})
        cls.env.start();cls.catalog=service.catalogue()

    @classmethod
    def tearDownClass(cls):cls.env.stop();cls.tmp.cleanup()

    def test_109_golden_fixed_source_search_cases(self):
        cases=json.loads((ROOT/'backend/tests/fixtures/ziwei-kb-v21-search.json').read_text(encoding='utf8'))['cases']
        self.assertGreaterEqual(len(cases),80)
        for case in cases:
            with self.subTest(case=case['case_id']):
                args={k:v for k,v in case.items() if not k.startswith('expected_') and k!='case_id'}
                result=service.search(limit=3,**args)
                self.assertEqual(result['total'],case['expected_total'])
                self.assertEqual([p['passage_id'] for p in result['items']],case['expected_ids'])
                self.assertEqual([p['original_sha256'] for p in result['items']],case['expected_sha256'])
                for p in result['items']:
                    self.assertEqual(p['original_sha256'],hashlib.sha256(p['original_text'].encode()).hexdigest())
                    self.assertEqual(base.passage(p['passage_id'])['original_text'],p['original_text'])
                    self.assertEqual((p['extraction_status'],p['human_verification']),('candidate','unverified'))

    def test_all_fourteen_stars_twelve_palaces_four_sihua_and_44_patterns(self):
        self.assertEqual(self.catalog['stats']['profiles'],dict(star=14,palace=12,sihua=4,pattern=44))
        for row in self.catalog['profiles']:
            p=service.profile(row['entity_id'])
            self.assertEqual(p['entity']['canonical_name'],row['canonical_name'])
            self.assertEqual((p['extraction_status'],p['human_verification']),('candidate','unverified'))
            self.assertIsNone(p['basic_terms']['definition'])
            for ref in p['references']:service.checked_reference(ref)
        self.assertEqual(service.profile('天機星')['entity']['canonical_name'],'天机')
        self.assertIsNone(service.profile('虚构星曜'))

    def test_elements_systems_are_literal_sourced_candidates_and_unknown_stays_null(self):
        for name in native.snapshot()['major_stars']:
            p=service.profile(name)
            for f in p['fields'].values():
                values={r['value'] for r in f['candidates']}
                self.assertEqual(f['value'],next(iter(values)) if len(values)==1 else None)
                for r in f['candidates']:
                    witness=service.checked_reference(r)
                    self.assertIn(r['value'],ontology.normalize(r['evidence_text']))
                    self.assertIn(r['evidence_text'],witness['original_text'])
            self.assertIn(name,p['placement_system']['stars'])
        self.assertEqual(service.profile('紫微')['fields']['elements']['value'],'土')
        seven=service.profile('七杀')['fields']['elements']['candidates']
        self.assertTrue(any(r['value']=='火金' for r in seven))
        self.assertTrue(any(e['entity_type']=='palace' for e in service.profile('天机')['related_entities']))

    def test_existing_2249_relations_preserved_without_promoting_auto_verified(self):
        with bs.index() as db:old={json.loads(r[0])['relation_id']:json.loads(r[0]) for r in db.execute('SELECT payload FROM relation')}
        with engine.index() as db:
            rows=[json.loads(r[0]) for r in db.execute('SELECT payload FROM knowledge_relation')]
        projected=[r for r in rows if r.get('legacy_relation_id')]
        self.assertEqual({r['legacy_relation_id'] for r in projected},set(old))
        for r in projected:
            self.assertEqual(r['legacy_verification_status'],old[r['legacy_relation_id']]['verification_status'])
            self.assertEqual((r['status'],r['human_verification']),('candidate','unverified'))
        self.assertEqual(sum(r['verification_status']=='verified' for r in old.values()),2)
        self.assertEqual(self.catalog['stats']['human_verified_relations'],0)

    def test_native_tables_and_templates_are_reused_not_fulfilled_rules(self):
        source=native.snapshot();self.assertEqual(len(source['transformations']),40)
        for name in ['化禄','化权','化科','化忌']:
            p=service.profile(name);self.assertEqual(len(p['native_mappings']),10)
            self.assertTrue(all(m['transformation']==name for m in p['native_mappings']))
        for row in self.catalog['profiles']:
            if row['entity_type']=='pattern':
                p=service.profile(row['entity_id']);self.assertIsNotNone(p['native_rule'])
                self.assertEqual(p['native_rule']['condition_authority'],'existing_native_runtime_only')
                self.assertNotIn('fulfilled',p)

    def test_multistar_filter_before_pagination_and_unknowns(self):
        args=dict(stars='紫微星,天府星')
        allhits=service.search(limit=50,**args)
        a=service.search(limit=2,**args);b=service.search(limit=2,offset=2,**args)
        self.assertEqual([p['passage_id'] for p in a['items']+b['items']],[p['passage_id'] for p in allhits['items'][:4]])
        for p in allhits['items']:self.assertTrue({'紫微','天府'}.issubset({e['canonical_name'] for e in p['entities']}))
        self.assertEqual(service.search(stars='紫微,虚构星曜')['items'],[])
        self.assertEqual(service.search('量子隧穿')['items'],[])

    def test_bad_source_hash_edition_and_literal_evidence_rejected(self):
        ref=service.profile('紫微')['references'][0]
        for key,value in [('original_sha256','0'*64),('source_edition_id','invented'),('evidence_text','人工编造文本')]:
            bad=dict(ref,**{key:value})
            with self.assertRaises(KnowledgeUnavailable):service.checked_reference(bad)

    def test_native_chart_projection_is_private_and_does_not_mutate_rules(self):
        code="import {calculate} from './server.ts';console.log(JSON.stringify(calculate({year:1990,month:5,day:15,hour:10,gender:'male'})));"
        safe={k:os.environ[k] for k in os.environ if not any(t in k.upper() for t in ('API_KEY','API_TOKEN','SECRET','DEEPSEEK_'))}
        chart=json.loads(subprocess.check_output(['node','--import','tsx','--input-type=module','-e',code],cwd=ROOT/'services/ziwei',env=safe,encoding='utf8'))
        before=deepcopy(chart);branch=chart['mingGongBranch']
        result=service.palace(chart,branch,101,7001)
        self.assertEqual(chart,before)
        self.assertEqual(result['computed_facts']['stars'],next(p for p in chart['palaces'] if p['branch']==branch)['stars'])
        with engine.index() as db:
            rows=[json.loads(r[0]) for r in db.execute('SELECT payload FROM chart_relation WHERE owner_id=101 AND record_id=7001')]
            self.assertTrue(rows);self.assertTrue(all(r['status']=='computed' for r in rows))
            self.assertEqual(db.execute('SELECT count(*) FROM chart_relation WHERE owner_id=102 AND record_id=7001').fetchone()[0],0)
            self.assertEqual(db.execute("SELECT count(*) FROM knowledge_relation WHERE relation_type IN ('chart_fact','rule_result')").fetchone()[0],0)
        self.assertEqual(service.relations(kind='chart_fact')['items'],[])
        self.assertEqual(service.relations(kind='rule_result')['items'],[])
        again=service.palace(chart,branch,101,7001)
        self.assertEqual(again['snapshot_sha256'],result['snapshot_sha256'])

    def test_read_queries_leave_base_and_sidecar_bytes_unchanged(self):
        paths=[Path(os.environ[k]) for k in ('ZIWEI_KB_V2_DB','ZIWEI_KB_V21_DB')]
        before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        service.catalogue();service.profile('天府');service.search(stars='天机,太阴');service.relations('紫微',limit=50)
        self.assertEqual(before,[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths])

    def test_foreign_and_stale_databases_rejected(self):
        for name,token in [('foreign.sqlite',None),('stale.sqlite','old-version')]:
            file=Path(self.tmp.name)/name
            with sqlite3.connect(file) as db:
                if token:
                    db.execute(f'PRAGMA application_id={engine.APP_ID}');db.execute('CREATE TABLE meta(key,value)');db.execute('INSERT INTO meta VALUES(?,?)',('signature',token))
                else:db.execute('CREATE TABLE business_private(value)')
            with patch.dict(os.environ,{'ZIWEI_KB_V21_DB':str(file)}):
                with self.assertRaises(KnowledgeUnavailable):service.catalogue()

    def test_snapshot_wrong_checksum_refused(self):
        with patch.object(native,'SNAPSHOT_SHA256','0'*64):
            with self.assertRaises(KnowledgeUnavailable):native.snapshot()

if __name__=='__main__':unittest.main()
