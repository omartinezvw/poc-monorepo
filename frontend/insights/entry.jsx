import { screen } from '../screen.jsx'

export const { mount, unmount } = screen('Insights', '/api/insights/statistics',
  ['Collection', 'Snapshots', 'Last snapshot'], item =>
    <tr key={item.collectionId}><td>{item.name}</td><td>{item.snapshotCount}</td>
      <td>{item.lastSnapshotAt ? new Date(item.lastSnapshotAt).toLocaleString() : '—'}</td></tr>)
