"""Real fixed-source retrieval plus small parser/security-only fixtures."""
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

from zhouyi.features import ziwei_knowledge as legacy
from zhouyi.features.ziwei_kb_v2 import ontology,parser,service,sources,store

QUERIES=('紫微 天机 太阳 武曲 天同 廉贞 天府 太阴 贪狼 巨门 天相 天梁 七杀 破军 左辅 右弼 文昌 文曲 禄存 天马 '
         '命宫 兄弟宫 夫妻宫 子女宫 财帛宫 疾厄宫 迁移宫 官禄宫 田宅宫 福德宫 父母宫 化禄 化权 化科 化忌 杀破狼 机月同梁 府相朝垣 '
         '天機 太陽 武曲星 紫微星 天府星 太陰星 七殺 破軍 文昌星 文曲星 妻宫 奴仆宫 事业宫 子息宫 化祿 化權 祿存 天馬').split()


class KnowledgeV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.env=patch.dict(os.environ,{'ZIWEI_KB_V2_DB':str(Path(cls.tmp.name)/'v2.sqlite')})
        cls.env.start()
        cls.catalog=service.catalogue()
        cls.raw={rev:(legacy.DATA/f'quanshu-{rev}.wiki').read_bytes().decode('utf8') for rev,h in legacy.VOLUMES.values()}

    @classmethod
    def tearDownClass(cls):
        cls.env.stop();cls.tmp.cleanup()

    def test_fixed_sha_legacy_ids_counts_and_no_missing_mapping(self):
        for rev,digest in legacy.VOLUMES.values():
            self.assertEqual(hashlib.sha256(self.raw[rev].encode()).hexdigest(),digest)
        stats=self.catalog['stats']
        self.assertEqual((stats['legacy_passage'],stats['passage'],stats['chapter']),(2034,712,93))
        self.assertEqual(stats['block_types'],{'prose':386,'poem':198,'diagram_or_preformatted':6,'lead_in':122})
        self.assertEqual(sum(x['legacy_nonempty_chapters'] for x in stats['parser_difference']),89)
        self.assertTrue(all(not x['unmatched'] for x in stats['parser_difference']))
        with store.index() as db:
            for old in legacy.source_rows():
                row=db.execute('SELECT payload,passage_id FROM legacy_passage WHERE id=?',(old['paragraph_id'],)).fetchone()
                self.assertEqual(json.loads(row[0]),old)
                self.assertIsNotNone(service.passage(old['paragraph_id']))

    def test_fifty_six_real_source_queries(self):
        self.assertEqual(len(QUERIES),56)
        for query in QUERIES:
            with self.subTest(query=query):
                result=service.search(query,limit=3)
                self.assertTrue(result['items'],query)
                for p in result['items']:
                    loc=p['source_locator'];raw=self.raw[p['source_revision']]
                    self.assertEqual(raw[loc['char_start']:loc['char_end']],p['original_text'])
                    self.assertEqual(parser.digest(p['original_text']),p['original_sha256'])
                    self.assertIn('oldid='+p['source_revision'],p['source'])

    def test_stable_block_ids_and_multiline_preservation(self):
        for v,(rev,_) in legacy.VOLUMES.items():
            first=parser.parse(self.raw[rev],v,rev)
            second=parser.parse(self.raw[rev],v,rev)
            self.assertEqual(first[1],second[1])
            old={o['paragraph_id']:o for o in first[2]}
            ordered=[]
            for p in first[1]:
                for loc in p['legacy_locators']:
                    witness=p['display_text'][loc['display_char_start']:loc['display_char_end']].strip()
                    self.assertEqual(witness,old[loc['paragraph_id']]['original_text'])
                    ordered.append(loc['paragraph_id'])
            self.assertEqual(ordered,[o['paragraph_id'] for o in first[2]])
            poems=[p for p in first[1] if p['block_type']=='poem']
            self.assertTrue(any(p['display_text'].count('\n')>2 for p in poems))
            self.assertTrue(all('<poem>' in p['original_text'] for p in poems))

    def test_parser_structures_and_annotations_are_not_classical_prose(self):
        # Fixtures exercise markup only, and never enter a formal index.
        raw='<onlyinclude>\n==卷==\n===篇===\n甲\n乙\n\n<poem>\n诗甲\n诗乙\n</poem>\n<nowiki>\n图  甲\n</nowiki>\n{|\n| 表\n|}\n[[File:demo.png|图注]]\n<ref>现代注释</ref>\n{{注|现代整理}}\n</onlyinclude>'
        _,blocks,_,_=parser.parse(raw,9,'fixture')
        self.assertEqual([p['block_type'] for p in blocks],['prose','poem','diagram_or_preformatted','table','image_reference','annotation','annotation'])
        self.assertIn('甲\n乙',blocks[0]['original_text'])
        raw='<onlyinclude>\n==卷==\n<poem>\n诗<ref>现代注</ref>\n</poem>\n</onlyinclude>'
        self.assertEqual(parser.parse(raw,9,'fixture')[1][0]['block_type'],'annotated_poem_or_preformatted')

    def test_aliases_twelve_palaces_and_shen_is_separate(self):
        entities=ontology.entities()
        self.assertEqual(sum(e['entity_type']=='palace' for e in entities),12)
        self.assertEqual([e['canonical_name'] for e in entities if e['entity_type']=='chart_position'],['身宫'])
        for query in ['天機星','奴僕宮','妻宮','事业宫']:
            self.assertTrue(service.search(query)['items'],query)
        self.assertTrue(all(e['description'] is None for e in entities))

    def test_combined_filters_phrase_ranking_and_empty_results(self):
        self.assertTrue(service.search('紫微 天府',star='天府星',edition=sources.EDITION)['items'])
        self.assertTrue(service.search('化禄',sihua='化禄')['items'])
        self.assertTrue(service.search('夫妻',palace='妻宫')['items'])
        self.assertTrue(service.search('骨髓赋',book='gusuifu')['items'])
        self.assertEqual(service.search('紫微',edition='naj-1078787-seven-volumes')['items'],[])
        self.assertEqual(service.search('量子隧穿')['items'],[])
        self.assertEqual(service.search('紫微',star='虚构星')['items'],[])
        structured=service.search('',include_structural=True,limit=50)
        self.assertEqual(structured['total'],712)
        self.assertEqual(service.search('')['total'],584)
        quote='太陽會文昌於官祿'
        found=service.search(quote,phrase=True)
        self.assertTrue(found['items'])
        self.assertIn('exact_phrase_in_original',found['items'][0]['hit_reasons'])
        self.assertTrue(all(ontology.normalize(quote) in p['normalized_text'] for p in found['items']))
        first=found['items'][0]
        scoped=service.search('',volume=first['volume_id'],chapter=first['chapter_id'])
        self.assertTrue(scoped['items'])
        self.assertTrue(all(p['chapter_id']==first['chapter_id'] for p in scoped['items']))

    def test_relation_sources_claims_and_verified_scopes(self):
        item=service.entity('太阳')
        self.assertTrue(item['relations']);self.assertTrue(item['claims'])
        for r in item['relations']:
            p=service.passage(r['source_passage_id'])
            self.assertIn(r['evidence_text'],p['original_text'])
            self.assertEqual(r['source_edition_id'],p['edition_id'])
            if r['extraction_method'].startswith('automatic'):self.assertEqual(r['verification_status'],'candidate')
        self.assertEqual(self.catalog['stats']['relation_statuses']['verified'],2)
        self.assertEqual(self.catalog['stats']['human_verified_relations'],0)
        self.assertTrue({'palace_association_candidate','transformation_palace_candidate','pattern_condition_candidate',
                         'geometry_statement_candidate'}.issubset(self.catalog['stats']['relation_types']))
        self.assertTrue(all(c['school']=='unconfirmed' for c in item['claims']))

    def test_fake_source_or_relation_evidence_rejected(self):
        item=service.search('紫微')['items'][0]
        for field,value in [('source','https://example.invalid/fake'),('original_text','伪造原文'),('edition_id','made-up')]:
            forged={**item,field:value}
            with self.assertRaises(legacy.KnowledgeUnavailable):service.checked(forged)
        rel=deepcopy(service.entity('太阳')['relations'][0]);rel['relation_id']='test-invalid';rel['evidence_text']='不属于原文的依据'
        with store.index() as db:
            with self.assertRaises(ValueError):store.insert_relation(db,rel)
        rel['source_passage_id']='fake-passage'
        with store.index() as db:
            with self.assertRaises(ValueError):store.insert_relation(db,rel)

    def test_context_navigation_and_comparison_preserve_originals(self):
        p=service.search('紫微')['items'][0];ctx=service.context(p['passage_id'])
        with store.index() as db:
            count=db.execute('SELECT count(*) FROM passage WHERE chapter_id=?',(p['chapter_id'],)).fetchone()[0]
        self.assertEqual(len(ctx['paragraphs']),count)
        self.assertEqual([x['paragraph_order'] for x in ctx['paragraphs']],list(range(1,count+1)))
        other=service.search('天机')['items'][0]
        comparison=service.compare(p['passage_id'],other['passage_id'])
        self.assertEqual(comparison['left']['original_text'],p['original_text'])
        self.assertEqual(comparison['verification_status'],'text_comparison_only')
        self.assertIsNone(service.compare('fake',other['passage_id']))

    def test_distinct_witness_rows_never_merge_and_unverified_edition_is_blocked(self):
        with store.index() as db:
            item=service.search('紫微')['items'][0]
            second_id=parser.passage_id('test-only-second-edition',item['source_revision'],item['source_locator']['char_start'],item['original_text'])
            self.assertNotEqual(second_id,item['passage_id'])
            second={**item,'passage_id':second_id,'edition_id':'test-only-second-edition'}
            db.execute('INSERT INTO edition VALUES(?,?,?)',('test-only-second-edition','quanshu',json.dumps({'test_only':True})))
            db.execute('INSERT INTO passage VALUES(?,?,?,?,?,?,?)',(second['passage_id'],item['chapter_id'],second['edition_id'],item['volume_id'],999,'prose',json.dumps(second)))
            self.assertEqual(db.execute('SELECT count(*) FROM passage WHERE id IN (?,?)',(item['passage_id'],second['passage_id'])).fetchone()[0],2)
            with self.assertRaises(legacy.KnowledgeUnavailable):service.checked(second)
            db.rollback()

    def test_catalogue_rights_and_no_duplicate_gusuifu(self):
        archive=next(e for e in self.catalog['editions'] if e['edition_id']=='naj-1078787-seven-volumes')
        self.assertEqual((archive['volume_count'],archive['verification_status'],archive['image_reuse_status']),(7,'catalog_verified','reuse_unknown'))
        self.assertIsNone(archive['sha256'])
        with store.index() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM passage WHERE edition_id!=?',(sources.EDITION,)).fetchone()[0],0)
        self.assertTrue(service.search('骨髓赋')['items'])

    def test_foreign_database_refused_unchanged(self):
        path=Path(self.tmp.name)/'foreign.sqlite'
        db=sqlite3.connect(path);db.execute('CREATE TABLE private_data(id)');db.commit();db.close()
        before=path.read_bytes()
        with patch.dict(os.environ,{'ZIWEI_KB_V2_DB':str(path)}):
            with self.assertRaises(legacy.KnowledgeUnavailable):service.catalogue()
        self.assertEqual(path.read_bytes(),before)

    def test_repeated_queries_do_not_write_index_file(self):
        path=Path(os.environ['ZIWEI_KB_V2_DB'])
        before=hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertTrue(service.search('紫微')['items'])
        self.assertTrue(service.search('天机')['items'])
        service.catalogue()
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),before)

    def test_native_chart_and_rules_are_unchanged_by_knowledge(self):
        root=Path(__file__).resolve().parents[3]
        code="import {calculate} from './server.ts';console.log(JSON.stringify(calculate({year:1990,month:5,day:15,hour:10,gender:'male'})));"
        chart=json.loads(subprocess.check_output(['node','--import','tsx','--input-type=module','-e',code],cwd=root/'services/ziwei',encoding='utf8'))
        before=deepcopy(chart)
        answer=service.palace(chart,chart['mingGongBranch'])
        self.assertEqual(chart,before)
        self.assertEqual(answer['computed_facts']['stars'],next(p for p in chart['palaces'] if p['branch']==chart['mingGongBranch'])['stars'])
        self.assertTrue(all(x['verification_status']=='candidate' for r in answer['rule_evidence'] for x in r['links']))
