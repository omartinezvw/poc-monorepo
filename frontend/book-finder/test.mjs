import { test } from 'node:test'
import assert from 'node:assert/strict'
import { setTimeout as wait } from 'node:timers/promises'
import { JSDOM } from 'jsdom'
import pkg from './package.json' with { type: 'json' }

test('isolates two mounts and cleans up independently', async () => {
  const { window } = new JSDOM('<div></div><div></div>')
  Object.assign(globalThis, { window, document: window.document })
  const { mount } = await import(`../../dist/frontend/book-finder/${pkg.version}/entry.js`)
  const [a, b] = document.querySelectorAll('div')
  let closed = false
  const options = { onClose: () => { closed = true }, onSelect: assert.fail }
  const first = mount(a, options)
  const second = mount(b, options)
  await wait(50)
  a.firstChild.shadowRoot.querySelector('button').click()
  assert.ok(closed)
  first()
  assert.equal(a.childElementCount, 0)
  assert.ok(b.firstChild.shadowRoot.querySelector('input'))
  second()
})
