import '@angular/compiler'
import { Component, signal } from '@angular/core'
import { createApplication } from '@angular/platform-browser'

const url = '/api/reviews/ratings'

async function read(path: string) {
  const response = await fetch(path)
  if (!response.ok) throw Error()
  return response.json()
}

@Component({
  selector: 'library-reviews',
  template: `
    <h1>Reviews</h1>
    <form (submit)="$event.preventDefault(); save(book.value, score.value)">
      <label>Book <select #book required>
        @for (b of books(); track b.id) { <option [value]="b.id">{{b.title}}</option> }
      </select></label>
      <label>Score <select #score>
        @for (n of [5,4,3,2,1]; track n) { <option>{{n}}</option> }
      </select></label>
      <button [disabled]="!books().length || saving()">Rate book</button>
    </form>
    @if (error()) { <p role="alert">{{error()}}</p> }
    <table><thead><tr><th>Book</th><th>Score</th></tr></thead><tbody>
      @for (r of ratings(); track r.id) { <tr><td>{{r.title}}</td><td>{{r.score}} / 5</td></tr> }
      @empty { <tr><td colspan="2">No ratings yet.</td></tr> }
    </tbody></table>
  `
})
class Reviews {
  books = signal([])
  ratings = signal([])
  saving = signal(false)
  error = signal('')

  async ngOnInit() {
    try {
      this.books.set(await read('/api/catalog/books'))
      this.ratings.set(await read(url))
    } catch { this.error.set('Unable to load reviews.') }
  }

  async save(book_id: string, value: string) {
    this.saving.set(true)
    this.error.set('')
    try {
      const result = await fetch(url, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ book_id, score: Number(value) })
      })
      if (!result.ok) throw Error()
      this.ratings.set(await read(url))
    } catch { this.error.set('Unable to save or refresh reviews.') }
    finally { this.saving.set(false) }
  }
}

const apps = new WeakMap()

export function mount(host: HTMLElement) {
  const pending = createApplication()
  apps.set(host, pending)
  pending.then(app => {
    if (apps.get(host) === pending) app.bootstrap(Reviews, host)
    else app.destroy()
  })
}

export function unmount(host: HTMLElement) {
  const pending = apps.get(host)
  apps.delete(host)
  host.replaceChildren()
  pending?.then(app => { if (!app.destroyed) app.destroy() })
}
