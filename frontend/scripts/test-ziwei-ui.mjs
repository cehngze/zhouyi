import assert from 'node:assert/strict';
import { createServer } from 'vite';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';

// Exercise the migrated React components through Vite's real TSX/import pipeline.
// No browser listener, real credentials, API requests, or running database is used.
const vite = await createServer({ server: { middlewareMode: true, hmr: false }, appType: 'custom' });
try {
  const { default: BirthForm } = await vite.ssrLoadModule('/src/components/ziwei/source/BirthForm.tsx');
  const empty = renderToStaticMarkup(React.createElement(BirthForm, { onSubmit() {} }));
  assert.match(empty, /<form/);
  assert.match(empty, /<input/);
  assert.match(empty, /出生/);
  const populated = renderToStaticMarkup(React.createElement(BirthForm, {
    onSubmit() {}, initialData: { year: '1990', month: '5', day: '9', name: 'migration-test', clockHour: '23', clockMinute: '30', gender: 'female' },
  }));
  assert.match(populated, /migration-test/);
  assert.match(populated, /1990/);
  const lunar = renderToStaticMarkup(React.createElement(BirthForm, {
    onSubmit() {}, calendarType: 'lunar', initialData: { year: '2024', month: '2', day: '30', clockHour: '8', clockMinute: '0' },
  }));
  assert.match(lunar, /出生日期（农历）/);
  assert.match(lunar, /value="30" selected/);
  assert.doesNotMatch(lunar, /2月没有30日/);
  const { default: SourceResult } = await vite.ssrLoadModule('/src/components/ziwei/SourceResult.tsx');
  const legacy = renderToStaticMarkup(React.createElement(SourceResult, { result: { result: {} } }));
  assert.match(legacy, /重新排盘/);
  const { default: Workspace } = await vite.ssrLoadModule('/src/components/ziwei/ZiweiWorkspace.tsx');
  const workspace = renderToStaticMarkup(React.createElement(Workspace, { onClose() {} }));
  assert.match(workspace, /公历/);
  assert.match(workspace, /农历/);
  assert.match(workspace, /晚子时<select(?![^>]*disabled)[^>]*>/);
  assert.doesNotMatch(workspace, /未知出生时间按照子时假设排盘，不应用晚子时日期偏移/);
  assert.match(workspace, /闰月规则/);
  assert.match(workspace, /关闭紫微排盘/);
  assert.doesNotMatch(workspace, /value="origin-month"/);
  const { default: InsightPanel } = await vite.ssrLoadModule('/src/components/ziwei/source/InsightPanel.tsx');
  const insight = renderToStaticMarkup(React.createElement(InsightPanel, {}));
  assert.match(insight, /保存命盘后/);
  const saved = renderToStaticMarkup(React.createElement(InsightPanel, {recordId:123}));
  for (const name of ['13维解读','规则分析','古籍知识','AI 助手','报告','父母长辈']) assert.ok(saved.includes(name));
  const { readAnswer } = await vite.ssrLoadModule('/src/api/interpretation.ts');
  const wire = new TextEncoder().encode('event: delta\r\ndata: {"text":"天机"}\r\n\r\nevent: done\ndata: {}\n\n');
  const fragments = new ReadableStream({start(c){for (const byte of wire)c.enqueue(Uint8Array.of(byte));c.close();}});
  const parts = [];
  await readAnswer(fragments, s=>parts.push(s));
  assert.deepEqual(parts,['天机']);
  await assert.rejects(readAnswer(new Blob(['event: delta\ndata: {"text":"部分"}\n\n']).stream(),()=>{}),/连接中断/);
  await assert.rejects(readAnswer(new Blob(['event: error\ndata: {"detail":"服务未配置"}\n\n']).stream(),()=>{}),/服务未配置/);
  const { profileToZiweiBirth, makeZiweiRecord } = await vite.ssrLoadModule('/src/components/ziwei/persistence.ts');
  const midnight = profileToZiweiBirth({ name: 'customer-fixture', birth_date: '1990-05-09', birth_time: '00:00', gender: '女', birth_place: '北京市 北京' });
  assert.equal(midnight.clockHour, '0');
  assert.equal(midnight.clockMinute, '0');
  assert.equal(midnight.gender, 'female');
  assert.equal(midnight.year, '1990');
  assert.equal(midnight.month, '5');
  assert.equal(midnight.day, '9');
  assert.equal(midnight.city, '北京');
  assert.equal(midnight.longitude, 116.4);
  const unknownPlace = profileToZiweiBirth({ name: 'unknown', gender: 'male', birth_place: 'unknown-place' });
  assert.equal(unknownPlace.longitude, undefined);
  assert.equal(unknownPlace.unknownTime, true);
  const rawInput = { year: 1990, month: 5, day: 9, hour: 0, minute: 0, calendar_type: 'lunar', is_leap_month: true, birth_place: '北京市 北京', school_config: { lateZishi: 'current-day' } };
  const chartFixture = { palaces: [{ name: '命宫', stars: [{ name: '紫微' }] }], mingGongBranch: 0 };
  const response = { engine_id: 'ziwei', result: { source_chart: chartFixture, provenance: 'source' }, report: { title: '紫微报告', sections: [] } };
  const record = makeZiweiRecord(response, rawInput, 37, true);
  assert.equal(record.customer_id, 37);
  assert.equal(record.is_public, 1);
  assert.equal(record.engine_type, 'ziwei');
  assert.deepEqual(record.result_data.source_chart, chartFixture);
  assert.deepEqual(record.input_data, rawInput);
  assert.deepEqual(record.report_data, response.report);
  rawInput.school_config.lateZishi = 'next-day';
  chartFixture.palaces[0].name = 'changed';
  assert.equal(record.input_data.school_config.lateZishi, 'current-day');
  assert.equal(record.result_data.source_chart.palaces[0].name, '命宫');
  const privateRecord = makeZiweiRecord(response, {}, null, false);
  assert.equal(privateRecord.customer_id, null);
  assert.equal(privateRecord.is_public, 0);
  assert.throws(() => makeZiweiRecord({ result: {} }, {}, null, false), /缺少来源命盘/);
  for (const gender of ['', undefined, null, 'unknown', '其他']) {
    const mapped = profileToZiweiBirth({ name: 'missing-gender', gender });
    assert.equal(mapped.gender, '');
    const html = renderToStaticMarkup(React.createElement(BirthForm, { onSubmit() { throw Error('Must not submit'); }, initialData: { ...mapped, year: '1990', month: '5', day: '9' } }));
    assert.match(html, /请选择并确认性别后排盘/);
    assert.match(html, /type="submit" disabled/);
    assert.doesNotMatch(html, /aria-pressed="true"/);
  }
  for (const [gender, expected] of [['男','male'],['male','male'],['女','female'],['female','female']]) {
    const mapped = profileToZiweiBirth({ name: 'known-gender', gender });
    assert.equal(mapped.gender, expected);
    const html = renderToStaticMarkup(React.createElement(BirthForm, { onSubmit() {}, initialData: mapped }));
    assert.match(html, /aria-pressed="true"/);
    assert.doesNotMatch(html, /请选择并确认性别后排盘/);
  }
  assert.match(empty, /type="submit" disabled/);
  const { hasZiHourAssumption, ZI_HOUR_NOTICE } = await vite.ssrLoadModule('/src/components/ziwei/persistence.ts');
  const { calculate } = await vite.ssrLoadModule('/@fs/' + new URL('../../services/ziwei/server.ts', import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'));
  const unknownInput = { year: 1990, month: 5, day: 15, gender: 'female', unknown_time: true, time_assumption: 'zi-hour', calendar_type: 'solar', is_leap_month: false, school_config: { brightnessSchool: 'QS', lateZishi: 'next-day', leapMonth: 'split' } };
  const unknownChart = calculate(unknownInput);
  const unknownResponse = { result: { source_chart: unknownChart } };
  const unknownRecord = makeZiweiRecord(unknownResponse, unknownInput, 37, true);
  assert.deepEqual(unknownRecord.input_data, unknownInput);
  assert.equal(unknownRecord.customer_id, 37);
  assert.equal(unknownRecord.is_public, 1);
  assert.equal('hour' in unknownRecord.input_data, false);
  assert.equal('minute' in unknownRecord.input_data, false);
  assert.equal(hasZiHourAssumption(unknownRecord.result_data.source_chart), true);
  assert.equal(hasZiHourAssumption({}), false);
  assert.throws(() => makeZiweiRecord(unknownResponse, { ...unknownInput, hour: 0 }, null, false), /虚构钟表时间/);
  assert.throws(() => makeZiweiRecord({ result: { source_chart: {} } }, unknownInput, null, false), /缺少子时假设/);
  const history = renderToStaticMarkup(React.createElement(SourceResult, { result: { result: unknownRecord.result_data } }));
  assert.ok(history.includes(ZI_HOUR_NOTICE));
  const knownChart = calculate({ year: 1990, month: 5, day: 15, hour: 8, gender: 'female' });
  const knownHistory = renderToStaticMarkup(React.createElement(SourceResult, { result: { result: { source_chart: knownChart } } }));
  assert.equal(knownHistory.includes(ZI_HOUR_NOTICE), false);
  const unknownForm = renderToStaticMarkup(React.createElement(BirthForm, { onSubmit() {}, initialData: { year: '1990', month: '5', day: '15', gender: 'female', unknownTime: true } }));
  assert.match(unknownForm, /子时（23:00—01:00）假设排盘/);
  assert.match(unknownForm, /select disabled/);
  assert.doesNotMatch(unknownForm, /type="submit" disabled/);
  console.log('PASS: chart rendering, saved-record workbench, UTF-8 SSE framing and failures, persistence, gender and time assumptions');
} finally {
  await vite.close();
}
