const { test } = require('node:test')
const assert = require('node:assert/strict')
const { app, db } = require('./dist/api.cjs')

test('ratings API uses the runtime role and rejects invalid scores', async t => {
  const server = app.listen(0)
  t.after(() => server.close())
  t.after(() => db.$disconnect())
  const url = 'http://localhost:' + server.address().port
  assert.equal((await db.$queryRaw`SELECT current_user::text`)[0].current_user, 'reviews_runtime')
  assert.equal((await fetch(url + '/health')).status, 200)
  assert.ok(Array.isArray(await (await fetch(url + '/ratings')).json()))
  const response = await fetch(url + '/ratings', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ book_id: 1, score: 6 })
  })
  assert.equal(response.status, 400)
})
