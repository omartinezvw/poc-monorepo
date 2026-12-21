import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { setTimeout as delay } from 'node:timers/promises'
import { JSDOM } from 'jsdom'

const { name, version } = JSON.parse(readFileSync('package.json'))
const id = name.slice(9)
const entry = `../dist/frontend/${id}/${version}/entry.js`
const { window } = new JSDOM('<div id="app"></div>', { url: 'http://localhost/' })
Object.assign(globalThis, { window, document: window.document, location: window.location })
const app = document.querySelector('#app')

async function waitFor(selector) {
  for (let i = 0; i < 100 && !app.querySelector(selector); i++) await delay(10)
  assert.ok(app.querySelector(selector), selector)
}

if (id === 'shell') {
  test('discovers pages and widgets, navigates and unmounts', async () => {
    const module = { contractVersion: 1, entry: 'data:text/javascript,export function mount(n){n.textContent="ready"} export function unmount(n){n.textContent=""}' }
    globalThis.fetch = async () => Response.json([
      { ...module, id: 'a', displayName: 'First', type: 'page', route: '/a' },
      { ...module, id: 'b', displayName: 'Second', type: 'page', route: '/b' },
      { ...module, id: 'w', displayName: 'Aside', type: 'widget' }
    ])
    await import(entry)
    await waitFor('[aria-label="Aside"] div:not(:empty)')
    assert.equal(app.querySelectorAll('nav a').length, 2)
    const first = app.querySelector('[aria-label="First"]')
    assert.equal(first.textContent, 'ready')
    location.hash = '/b'
    await waitFor('[aria-label="Second"] div:not(:empty)')
    assert.equal(first.textContent, '')
  })
} else {
  test('loads backend data and releases its host', async () => {
    const routes = { catalog: 'books', collections: 'collections', insights: 'statistics' }
    let requested
    globalThis.fetch = async url => {
      requested = url
      return Response.json([{ id: 1, collectionId: 1, title: 'Moon Archive', name: 'Moon Shelf' }])
    }
    const module = await import(entry)
    module.mount(app)
    await waitFor('tbody tr')
    assert.equal(requested, `/api/${id}/${routes[id]}`)
    assert.match(app.textContent, /Moon/)
    module.unmount(app)
    assert.equal(app.childElementCount, 0)
  })
}
