import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { openFinder } from '../../contracts/book-finder/v1/open.js'
import { screen } from '../screen.jsx'

const url = '/api/collections/collections'
const list = screen('Collections', url, ['Collection', 'Book'], item =>
  <tr key={item.id}><td>{item.name}</td><td>{item.title}</td></tr>)
const roots = new WeakMap()

function Create({ refresh }) {
  const host = useRef()
  const close = useRef()
  const [book, select] = useState()
  const [error, setError] = useState('')
  useEffect(() => () => close.current?.(), [])

  function find() {
    close.current?.()
    close.current = openFinder(host.current, select)
  }

  async function save(event) {
    event.preventDefault()
    const form = event.currentTarget
    const name = form.elements.namedItem('name').value.trim()
    try {
      const result = await fetch(url, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: Date.now(), name, bookId: book.id })
      })
      if (!result.ok) throw Error()
      setError('')
      form.reset()
      select(undefined)
      refresh()
    } catch { setError('Unable to create collection.') }
  }

  return <>
    <button onClick={find}>Find a book</button>
    <div ref={host} />
    {book && <form onSubmit={save}>
      <strong>{book.title}</strong>
      <input name="name" aria-label="Collection name" placeholder="Collection name" required />
      <button>Create collection</button>
    </form>}
    {error && <p role="alert">{error}</p>}
  </>
}

export function mount(node) {
  const table = document.createElement('div')
  const actions = document.createElement('div')
  node.append(table, actions)
  const root = createRoot(actions)
  roots.set(node, { root, table })
  list.mount(table)
  root.render(<Create refresh={() => {
    if (!roots.has(node)) return
    list.unmount(table)
    list.mount(table)
  }} />)
}

export function unmount(node) {
  const active = roots.get(node)
  if (!active) return
  list.unmount(active.table)
  active.root.unmount()
  roots.delete(node)
  node.replaceChildren()
}
