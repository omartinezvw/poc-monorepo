import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'

export function screen(title, url, columns, renderRow) {
  const roots = new WeakMap()
  function Screen() {
    const [rows, setRows] = useState()
    useEffect(() => {
      const controller = new AbortController()
      fetch(url, { signal: controller.signal }).then(r => {
        if (!r.ok) throw Error()
        return r.json()
      }).then(setRows).catch(() => {
        if (!controller.signal.aborted) setRows(null)
      })
      return () => controller.abort()
    }, [])
    return <>
      <h1>{title}</h1>
      {rows === undefined ? <p>Loading…</p> :
        !Array.isArray(rows) ? <p role="alert">Unable to load {title.toLowerCase()}.</p> :
        !rows.length ? <p>No {title.toLowerCase()} yet.</p> :
        <div className="scroll"><table>
          <thead><tr>{columns.map(c => <th key={c}>{c}</th>)}</tr></thead>
          <tbody>{rows.map(renderRow)}</tbody>
        </table></div>}
    </>
  }
  return {
    mount(node) {
      const root = createRoot(node)
      roots.set(node, root)
      root.render(<Screen />)
    },
    unmount(node) {
      roots.get(node)?.unmount()
      roots.delete(node)
    }
  }
}
