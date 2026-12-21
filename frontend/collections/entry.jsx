import { screen } from '../screen.jsx'

export const { mount, unmount } = screen('Collections', '/api/collections/collections',
  ['Collection', 'Book'], item =>
    <tr key={item.id}><td>{item.name}</td><td>{item.title}</td></tr>)
