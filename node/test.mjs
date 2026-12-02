// node --test node/test.mjs  (Node 18+). A local stand-in for the route, so it runs offline and spends nothing.
import { test, before, after } from 'node:test'
import assert from 'node:assert/strict'
import http from 'node:http'
import { readFileSync } from 'node:fs'

// The same XML documents the Python tests use.
const fixtures = ['found.xml', 'none.xml'].map((name) => readFileSync(new URL(`../tests/fixtures/${name}`, import.meta.url), 'utf8'))
const seen = []
const server = http.createServer((req, res) => {
  let raw = ''
  req.on('data', (c) => (raw += c))
  req.on('end', () => {
    const body = JSON.parse(raw || '{}')
    seen.push({ path: req.url, body, auth: req.headers.authorization })
    res.setHeader('Content-Type', 'application/json')
    if (!req.headers.authorization || req.headers.authorization.trim() === 'Api-Key') {
      res.statusCode = 401
      return res.end(JSON.stringify({ code: 16, message: 'Missing API key.', details: [] }))
    }
    const xml = body.query.queryText === 'nothing at all' ? fixtures[1] : fixtures[0]
    res.end(JSON.stringify({ rawData: Buffer.from(xml).toString('base64') }))
  })
})
let mod
before(async () => {
  await new Promise((r) => server.listen(0, '127.0.0.1', r))
  process.env.YANDEX_BASE_URL = `http://127.0.0.1:${server.address().port}`
  mod = await import('./yandexSearch.mjs')
})
after(() => server.close())

test('same path, body and Api-Key header as Yandex', async () => {
  await mod.webSearch('ski resorts kazakhstan', { searchType: 'SEARCH_TYPE_KK', key: 'test-key' })
  assert.equal(seen.at(-1).path, '/v2/web/search')
  assert.equal(seen.at(-1).auth, 'Api-Key test-key')
  assert.deepEqual(seen.at(-1).body.query, { searchType: 'SEARCH_TYPE_KK', queryText: 'ski resorts kazakhstan', page: 0 })
})

test('documents read highlights, entities and missing parts', async () => {
  const { docs, error } = mod.documents(await mod.webSearch('ski resorts kazakhstan', { key: 'k' }))
  assert.equal(error, null)
  assert.equal(docs[0].title, 'Ski resorts of Almaty & Shymbulak')
  assert.deepEqual(docs[1], { url: 'https://forum.example/t/7', domain: 'forum.example', title: '', passage: '', modtime: '' })
})

test('no results is error 15', async () => {
  const { docs, error } = mod.documents(await mod.webSearch('nothing at all', { key: 'k' }))
  assert.deepEqual(docs, [])
  assert.equal(error.code, '15')
})

test('a missing key is a Yandex Cloud shaped error', async () => {
  await assert.rejects(mod.webSearch('q', { key: '' }), (e) => e.status === 401 && e.code === 16)
})
