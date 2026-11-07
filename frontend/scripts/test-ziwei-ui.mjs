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
  assert.match(workspace, /晚子时/);
  assert.match(workspace, /闰月规则/);
  assert.match(workspace, /关闭紫微排盘/);
  assert.doesNotMatch(workspace, /value="origin-month"/);
  const { default: InsightPanel } = await vite.ssrLoadModule('/src/components/ziwei/source/InsightPanel.tsx');
  const insight = renderToStaticMarkup(React.createElement(InsightPanel, { chart: {} }));
  assert.match(insight, /未提供 AI 解读服务/);
  assert.match(insight, /disabled/);
  console.log('PASS: 6 migrated UI rendering cases, 17 assertions');
} finally {
  await vite.close();
}
