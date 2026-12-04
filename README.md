# Move from the Yandex Search API to SpecStream in one line

Keep your Yandex Search API v2 code. Change the base URL from `https://searchapi.api.cloud.yandex.net` to `https://api.specstream.ai/yandex` and send a [SpecStream](https://specstream.ai/docs/integrations/drop-in-search?src=gh-yandex-migration) key as `Authorization: Api-Key <key>`. The path, the JSON body and the base64 XML reply in `rawData` stay Yandex's own, so your XML parser keeps working.

```diff
- https://searchapi.api.cloud.yandex.net/v2/web/search
+ https://api.specstream.ai/yandex/v2/web/search
```

SpecStream is the live web data engine: first on WideSearch and 99 on SimpleQA Verified ([benchmarks](https://specstream.ai/benchmarks)). Each Yandex call runs on its fast tier, at a 937 ms median over 6,548 live calls in the 7 days to December 1, 2026, for $1 per 1,000 calls. It needs no Yandex Cloud folder, IAM token or service account.

## cURL

```bash
curl https://api.specstream.ai/yandex/v2/web/search \
  -H "Authorization: Api-Key $SPECSTREAM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"query": {"searchType": "SEARCH_TYPE_COM", "queryText": "best ski resorts in Kazakhstan"}, "groupSpec": {"groupsOnPage": 10}}' \
  | python3 -c "import base64, json, sys; print(base64.b64decode(json.load(sys.stdin)['rawData']).decode())"
```

## Python

```python
import base64, os, requests
from xml.etree import ElementTree as ET

r = requests.post(
    "https://api.specstream.ai/yandex/v2/web/search",      # was https://searchapi.api.cloud.yandex.net/v2/web/search
    headers={"Authorization": f"Api-Key {os.environ['SPECSTREAM_API_KEY']}"},
    json={"query": {"searchType": "SEARCH_TYPE_COM", "queryText": "best ski resorts in Kazakhstan"}},
)
xml = ET.fromstring(base64.b64decode(r.json()["rawData"]))
for doc in xml.iterfind("response/results/grouping/group/doc"):
    print("".join(doc.find("title").itertext()), doc.findtext("url"))
```

[`python/yandex_search.py`](python/yandex_search.py) is the same call with the standard library only. It reads `<hlword>` highlights, a doc with no passage, and error 15, Yandex's answer for a search with no results:

```bash
export SPECSTREAM_API_KEY=your_key
python python/yandex_search.py "best ski resorts in Kazakhstan"
```

## Node

[`node/yandexSearch.mjs`](node/yandexSearch.mjs) makes the call with `fetch` and reads the XML with no dependencies, for Node 18 and later:

```js
import { webSearch, documents } from './node/yandexSearch.mjs'

const { docs, error } = documents(await webSearch('best ski resorts in Kazakhstan', { searchType: 'SEARCH_TYPE_KK' }))
for (const d of docs) console.log(d.title, d.url)
```

## What carries over

| Yandex Search API v2 | On SpecStream |
|---|---|
| `POST /v2/web/search` | `POST /yandex/v2/web/search` |
| `query` (`searchType` RU, TR, KK, BE, UZ or COM, `queryText` up to 400 characters, `familyMode`, `page`), `sortSpec` (by relevance or time), `groupSpec` (`groupsOnPage` 1 to 100), `period` | the same; `fixTypoMode`, `maxPassages`, `region`, `l10n`, `folderId` and `userAgent` are accepted |
| `rawData`: the XML document with `response/results/grouping/group/doc` (`url`, `domain`, `title`, `modtime`, `passages`), `found`, `reqid`, and `error` code 15 for no results | the same |
| `Authorization: Api-Key <key>` or `Bearer <token>` | the same places, with a SpecStream key |
| Errors as `{"code": <gRPC code>, "message", "details"}` | the same shape: 16 for a missing or wrong key, 3 for a bad request |

`responseFormat` `FORMAT_XML` is served; `FORMAT_HTML`, Yandex's own results page, and the deferred `searchAsync` operation are not.

## Prices

| | Price |
|---|---|
| A Yandex call with up to 10 groups | $0.001, which is $1 per 1,000 |
| Each started block of 10 more results | $0.0012 more: `groupsOnPage` 100 is $0.0118 |
| Free credit on sign up | $2, which is 2,000 fast searches, no card |
| [Monthly Pro Pass](https://specstream.ai/v1/billing/credit-plans/checkout?plan=starter) | $49 a month: 5,000 ready list rows a month and $49 of API credit |

The default search tier is $5 per 1,000 on [`/v1/web-search`](https://specstream.ai/search-api), and the Extract API reads any page as Markdown for $0.80 per 1,000 pages.

## Check it without a key

```bash
python check_live.py
```

```
https://api.specstream.ai/yandex replaces https://searchapi.api.cloud.yandex.net, key in the Authorization: Api-Key header
no key       401 code 16: Missing API key. Send your SpecStream API key in an Authorization: Api-Key header. Get a k
made up key  401 code 16: SpecStream didn't accept this API key or token. Create a key under Agents & API, or connec
The route answers in Yandex Cloud's own error shape. Set SPECSTREAM_API_KEY to search.
```

A call with no key or a made up key is refused before any search runs, so the check spends nothing.

## Test

```bash
python -m unittest discover -s tests -v
node --test node/test.mjs
```

The tests run against a local stand-in for the route that answers the XML documents in `tests/fixtures`, so they need no key and spend nothing.

## Links

* All 70 drop-in APIs on 78 routes, Yandex included: [specstream.ai/docs/integrations/drop-in-search](https://specstream.ai/docs/integrations/drop-in-search)
* Search API: [specstream.ai/search-api](https://specstream.ai/search-api)
* Moving from another search API: [specstream.ai/migrate](https://specstream.ai/migrate)
* Prices: [specstream.ai/pricing](https://specstream.ai/pricing)
* Get a key: [specstream.ai/workspace](https://specstream.ai/workspace)

## Related data and plans

* Side by side: [SerpApi alternative](https://specstream.ai/alternatives/serpapi), [Exa alternative](https://specstream.ai/alternatives/exa), [Tavily alternative](https://specstream.ai/alternatives/tavily), [Firecrawl alternative](https://specstream.ai/alternatives/firecrawl)
* Open samples with DOIs: [SpecStream tools](https://zenodo.org/records/23904369) and [Open Web Authority 100K](https://zenodo.org/records/24798026)
* API reference, quickstarts and the MCP server: [specstream.ai/docs](https://specstream.ai/docs)
* Every request ready to run in Postman: [SpecStream API collection](https://www.postman.com/specstream-9463290/specstream/collection/b1o0cmn/specstream-api)
* Ready datasets searched in plain words: [dataset finder](https://specstream.ai/tools/dataset-finder)
* Current offers: [specstream.ai/deals](https://specstream.ai/deals)
* Monthly plans: Starter $49, Growth $199 and Scale $499, each fee paid back as API credit; Enterprise from $2,500 a month. Every new account starts with $2 of credit, no card: [specstream.ai/pricing](https://specstream.ai/pricing)

## License

MIT
