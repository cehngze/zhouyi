"""Catalogue facts are separate from transcriptions and image permissions."""
from .. import ziwei_knowledge as legacy

EDITION = 'ws-quanshu-fixed-three-volumes'
PARSER = 'wikitext-blocks/2'
CATALOGUE_VERSION = 'ziwei-catalogue/2'
ARCHIVE_URL = 'https://www.digital.archives.go.jp/file/1078787'


def catalogue():
    books = [dict(book_id='quanshu', title='紫微斗数全书', alternative_titles=['紫微斗數全書', '新鋟希夷陳先生紫微斗数全書'],
                  author=None, attributed_author=None, dynasty=None, introduction='不同文献见证分别保存，作者归属不由索引推定。', source_status='fixed_transcription_available'),
             dict(book_id='quanji', title='紫微斗数全集', alternative_titles=['紫微斗數全集'], author=None,
                  attributed_author=None, dynasty=None, introduction='独立底本未确认；原项目29段精选不作为完整原典。', source_status='edition_review'),
             dict(book_id='gusuifu', title='骨髓赋', alternative_titles=['骨髓賦'], author=None, attributed_author=None,
                  dynasty=None, introduction='复用全书中已有篇章，不重复导入正文。', source_status='contained_work')]
    shared = dict(publisher=None, dynasty=None, archive_id=None, revision_id=None, publication_info=None,
                  sha256=None, image_reuse_status='not_imported', verification_status='edition_review')
    editions = [dict(shared, edition_id=EDITION, book_id='quanshu', edition_title='维基文库三卷固定修订转录合集',
                     volume_count=3, source_type='fixed_wikitext', source_url='https://zh.wikisource.org/wiki/紫微斗數全書',
                     revision_id='7913704.1963110.2268626',
                     publication_info='页头时代标签为清朝；未据此确认具体刊本或刊年。',
                     license='古籍原文公版；受保护的维基文库整理贡献依CC BY-SA 4.0',
                     license_url='https://creativecommons.org/licenses/by-sa/4.0/', verification_status='fixed_revision_verified'),
                dict(shared, edition_id='naj-1078787-seven-volumes', book_id='quanshu',
                     edition_title='新鋟希夷陳先生紫微斗数全書（明刊七卷，两册）', publisher=None, dynasty='明',
                     volume_count=7, source_type='official_catalogue_only', source_url=ARCHIVE_URL, archive_id='1078787',
                     publication_info='刊本:明；2冊；７巻；選者:陳搏（宋）／補訂者:潘希尹（明）',
                     request_number='子060-0001', attributed_author='选者陈搏（宋）；补订者潘希尹（明），照录馆藏书目',
                     license='CC0 applies to catalogue metadata only; image reuse unknown', license_url=ARCHIVE_URL,
                     image_reuse_status='reuse_unknown', verification_status='catalog_verified',
                     verification_evidence=[ARCHIVE_URL, 'https://www.digital.archives.go.jp/img/1078787'],
                     verification_note='官方索引的书目全文可检索；直接页面获取返回403。未下载、转录或分发影像。'),
                dict(shared, edition_id='quanji-unconfirmed', book_id='quanji', edition_title='全集独立底本待核',
                     volume_count=None, source_type='unconfirmed_reference',
                     source_url='https://github.com/Renhuai123/ziwei-doushu/blob/0e39b5c9a17e707291f20ef3cc125b3e885351d4/lib/classics/data/quanji.ts',
                     license='independent edition and permission unconfirmed', license_url=None)]
    return books, editions


def volumes():
    return [dict(volume_id=f'qs-vol{n}', edition_id=EDITION, volume_number=n, volume_title=f'卷{n}',
                 source_locator=f'https://zh.wikisource.org/w/index.php?oldid={revision}', revision_id=revision,
                 sha256=digest, original_filename=f'quanshu-{revision}.wiki')
            for n, (revision, digest) in legacy.VOLUMES.items()]
