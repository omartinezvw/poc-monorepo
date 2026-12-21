import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

function Module({ item }) {
  const host = useRef(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    const node = host.current
    let disposed = false
    let active
    async function load() {
      if (item.contractVersion !== 1) throw Error()
      const module = await import(item.entry)
      if (disposed) return
      if (typeof module.unmount !== 'function') throw Error()
      module.mount(node)
      active = module
    }
    load().catch(() => { if (!disposed) setFailed(true) })
    return () => {
      disposed = true
      active?.unmount(node)
    }
  }, [item])
  return <section aria-label={item.displayName}>
    {failed ? <p role="alert">{item.displayName} is unavailable.</p> : <div ref={host} />}
  </section>
}

function Shell({ modules }) {
  const pages = modules.filter(m => m.type === 'page')
  const [route, setRoute] = useState(location.hash.slice(1))
  useEffect(() => {
    const navigate = () => setRoute(location.hash.slice(1))
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])
  const page = pages.find(m => m.route === route) ?? pages[0]
  return <>
    <header>
      <strong><svg width="30" height="30" viewBox="0 0 30 30" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M3 4v22M8 4v22M13 4v22M18 6l6 20M22 4l6 20"/>
      </svg>Folio Library</strong>
      <nav>{pages.map(m => <a key={m.id} href={'#' + m.route}
        aria-current={page === m ? 'page' : undefined}>{m.displayName}</a>)}</nav>
    </header>
    <main>
      {page && <Module key={page.id} item={page} />}
      {modules.filter(m => m.type === 'widget').map(m => <Module key={m.id} item={m} />)}
    </main>
  </>
}

const root = createRoot(document.getElementById('app'))
fetch('/modules.json').then(r => {
  if (!r.ok) throw Error()
  return r.json()
}).then(modules => {
  if (!Array.isArray(modules)) throw Error()
  root.render(<Shell modules={modules} />)
}).catch(() => root.render(<p role="alert">Module catalog unavailable.</p>))
