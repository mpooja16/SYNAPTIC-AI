import test from 'node:test'
import assert from 'node:assert/strict'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { ResearchPanels, researchPages } from '../src/ResearchPanels'

test('research navigation includes evaluation and governance', () => {
  assert.ok(researchPages.includes('Model evaluation'))
  assert.ok(researchPages.includes('Governance console'))
})

test('empty evidence workspace prompts for a selection', () => {
  const html = renderToStaticMarkup(<ResearchPanels page="Intent analysis" runs={[]} selected={null} select={() => {}} refresh={async () => {}} />)
  assert.match(html, /Select an evaluation/)
})

test('configuration renders resource form', () => {
  const html = renderToStaticMarkup(<ResearchPanels page="System configuration" runs={[]} selected={null} select={() => {}} refresh={async () => {}} />)
  assert.match(html, /Create local resource/)
})
