import { test } from 'node:test'
import assert from 'node:assert/strict'
import { setTimeout as wait } from 'node:timers/promises'
import { JSDOM } from 'jsdom'
import pkg from './package.json' with { type: 'json' }

test('mounts and destroys the ratings page', async () => {
  const { window } = new JSDOM('<div></div>')
  Object.assign(globalThis, { window, document: window.document, Node: window.Node,
    HTMLElement: window.HTMLElement, fetch: async () => Response.json([]) })
  const { mount, unmount } = await import(`../../dist/frontend/reviews/${pkg.version}/entry.js`)
  const host = document.querySelector('div')
  mount(host)
  await wait(50)
  assert.equal(host.querySelector('h1').textContent, 'Reviews')
  unmount(host)
  await wait(0)
  assert.equal(host.textContent, '')
})
