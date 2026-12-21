import express from 'express'
import { PrismaPg } from '@prisma/adapter-pg'
import { PrismaClient } from './generated'

const db = new PrismaClient({
  adapter: new PrismaPg({ connectionString: process.env.DATABASE_URL }, { schema: 'reviews' })
})
const app = express()
app.use(express.json())
app.set('json replacer', (_key: string, value: unknown) =>
  typeof value === 'bigint' ? String(value) : value)

app.get('/health', async (_, res) => {
  await db.$queryRaw`SELECT 1`
  res.json({ status: 'UP' })
})

app.get('/ratings', async (_, res) => {
  res.json(await db.$queryRaw`
    SELECT r.id, r.book_id, b.title, r.score FROM reviews.rating r
    JOIN catalog.book_v1 b ON b.id = r.book_id ORDER BY r.id DESC`)
})

app.post('/ratings', async (req, res) => {
  const { book_id, score } = req.body ?? {}
  if (!(Number.isSafeInteger(book_id) || typeof book_id === 'string') ||
      !/^[1-9]\d{0,18}$/.test(book_id) || BigInt(book_id) > 9223372036854775807n ||
      !Number.isInteger(score) || score < 1 || score > 5) {
    return res.sendStatus(400)
  }
  const id = BigInt(book_id)
  const books = await db.$queryRaw<unknown[]>`SELECT id FROM catalog.book_v1 WHERE id = ${id}`
  if (!books.length) return res.sendStatus(404)
  res.status(201).json(await db.rating.create({ data: { book_id: id, score } }))
})

if (require.main === module) app.listen(Number(process.env.PORT ?? 8184))
export { app, db }
