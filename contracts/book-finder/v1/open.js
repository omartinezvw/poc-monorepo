export function openFinder(host, select) {
  const request = new AbortController()
  let cleanup
  function close() {
    request.abort()
    cleanup?.()
    host.replaceChildren()
  }

  async function load() {
    const response = await fetch('/modules.json', { signal: request.signal, cache: 'no-store' })
    if (!response.ok) throw Error()
    const item = (await response.json()).find(m => m.id === 'book-finder' && m.type === 'widget')
    if (item?.contractVersion !== 1) throw Error()
    const finder = await import(item.entry)
    if (request.signal.aborted) return
    cleanup = finder.mount(host, {
      onSelect(book) { close(); select(book) },
      onClose: close
    })
    if (typeof cleanup !== 'function') {
      cleanup = undefined
      throw Error()
    }
  }

  load().catch(() => {
    if (!request.signal.aborted) host.textContent = 'Book Finder is unavailable. Please try again.'
  })
  return close
}
