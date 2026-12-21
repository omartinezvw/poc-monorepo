import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'

function Finder({ onSelect, onClose }) {
  const [query, setQuery] = useState('')
  const [books, setBooks] = useState([])
  const [status, setStatus] = useState('')

  useEffect(() => {
    const term = query.trim()
    setBooks([])
    setStatus('')
    if (!term) return
    const request = new AbortController()
    const timer = setTimeout(async () => {
      try {
        const response = await fetch('/api/book-finder/books/search?q=' + encodeURIComponent(term),
          { signal: request.signal })
        if (!response.ok) throw Error()
        const data = await response.json()
        if (!Array.isArray(data)) throw Error()
        if (!request.signal.aborted) {
          setBooks(data)
          setStatus(data.length ? '' : 'No matching books.')
        }
      } catch {
        if (!request.signal.aborted) setStatus('Search unavailable.')
      }
    }, 180)
    return () => { clearTimeout(timer); request.abort() }
  }, [query])

  return <section onKeyDown={event => { if (event.key === 'Escape') onClose() }}>
    <style>{`
      section { margin: 12px 0; padding: 14px; border: 1px solid #bdcbc8; border-radius: 8px; background: white; color: #173c36; font: 16px system-ui }
      div { display: flex; gap: 8px }
      input { flex: 1; min-width: 0 }
      button, input { font: inherit; padding: 8px; border: 1px solid #78968f; border-radius: 5px }
      button { cursor: pointer; color: inherit; background: #e7f3ef }
      button:hover { background: #cbe6dd }
      section > button { display: block; margin-top: 6px; width: 100%; text-align: left }
    `}</style>
    <div><input autoFocus aria-label="Search books" placeholder="Search by book title" value={query}
      onChange={event => setQuery(event.target.value)} />
    <button onClick={onClose}>Close</button></div>
    <span role="status">{status}</span>
    {books.map(book => <button key={book.id} onClick={() => onSelect(book)}>{book.title}</button>)}
  </section>
}

const instances = new WeakMap()

export function mount(container, options) {
  if (!options) return () => {}
  unmount(container)
  const element = document.createElement('div')
  container.append(element)
  const root = createRoot(element.attachShadow({ mode: 'open' }))
  root.render(<Finder {...options} />)
  const cleanup = () => {
    if (instances.get(container) !== cleanup) return
    instances.delete(container)
    root.unmount()
    element.remove()
  }
  instances.set(container, cleanup)
  return cleanup
}

export function unmount(container) {
  instances.get(container)?.()
}
