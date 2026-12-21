import { screen } from '../screen.jsx'

export const { mount, unmount } = screen('Catalog', '/api/catalog/books',
  ['Book', 'Author', 'Pages', 'Price'], book =>
    <tr key={book.id}>
      <td><span className="cover" aria-hidden="true">{book.title.trim().charAt(0).toUpperCase()}</span>{book.title}</td>
      <td>{book.author_name}</td><td>{book.pages ?? '—'}</td><td>{book.price?.toFixed(2) ?? '—'}</td>
    </tr>)
