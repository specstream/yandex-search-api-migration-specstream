// Yandex Search API v2 web search, answered by SpecStream. Node 18+, no dependencies.
// The one line that moves: BASE. Yandex's path, JSON body, Api-Key header and base64 XML reply stay as they are.
//
//   SPECSTREAM_API_KEY=your_key node node/yandexSearch.mjs "best ski resorts in Kazakhstan"

export const BASE = process.env.YANDEX_BASE_URL ?? 'https://api.specstream.ai/yandex' // was https://searchapi.api.cloud.yandex.net

export class YandexError extends Error {
  constructor(status, code, message) {
    super(`HTTP ${status} (code ${code}): ${message}`)
    Object.assign(this, { status, code, detail: message })
  }
}

export async function webSearch(text, { searchType = 'SEARCH_TYPE_COM', page = 0, groupsOnPage = 10, key = process.env.SPECSTREAM_API_KEY ?? '', ...more } = {}) {
  const res = await fetch(`${BASE}/v2/web/search`, {
    method: 'POST',
    headers: { Authorization: `Api-Key ${key}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query: { searchType, queryText: text, page },
      groupSpec: { groupMode: 'GROUP_MODE_DEEP', groupsOnPage, docsInGroup: 1 },
      responseFormat: 'FORMAT_XML',
      ...more,
    }),
  })
  const reply = await res.json().catch(() => ({}))
  if (!res.ok) throw new YandexError(res.status, reply.code ?? 0, reply.message ?? res.statusText)
  return Buffer.from(reply.rawData ?? '', 'base64').toString('utf8')
}

const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" }
const decode = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|\w+);/gi, (m, e) =>
  e[0] === '#' ? String.fromCodePoint(e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10)) : (ENTITIES[e] ?? m))
// The text of the first <tag> in a block, with its <hlword> highlights kept as plain words.
const pick = (block, tag) => {
  const m = block.match(new RegExp(`<${tag}(?:\\s[^>]*)?>([\\s\\S]*?)</${tag}>`))
  return m ? decode(m[1].replace(/<[^>]+>/g, '')).trim() : ''
}

export function documents(xml) {
  const docs = [...(xml ?? '').matchAll(/<doc(?:\s[^>]*)?>([\s\S]*?)<\/doc>/g)].map(([, d]) => ({
    url: pick(d, 'url'),
    domain: pick(d, 'domain'),
    title: pick(d, 'title'),
    passage: [...d.matchAll(/<passage(?:\s[^>]*)?>([\s\S]*?)<\/passage>/g)].map(([, p]) => decode(p.replace(/<[^>]+>/g, '')).trim()).join(' ').trim(),
    modtime: pick(d, 'modtime'),
  }))
  const err = (xml ?? '').match(/<error code="(\d+)"[^>]*>([\s\S]*?)<\/error>/)
  return { docs, error: err ? { code: err[1], text: decode(err[2]).trim() } : null }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const q = process.argv.slice(2).join(' ')
  if (!q) {
    console.log('node node/yandexSearch.mjs "your question"')
    process.exit(2)
  }
  try {
    const { docs, error } = documents(await webSearch(q))
    if (error) console.log(`Yandex error ${error.code}: ${error.text}`)
    docs.forEach((d, i) => console.log(`${String(i + 1).padStart(2)}. ${d.title}\n    ${d.url}\n    ${d.passage.slice(0, 200)}`))
  } catch (error) {
    console.error(error.message)
    process.exit(1)
  }
}
