"""Check the live route without a key. Spends nothing: a call with no key, or a made up key, is refused before any search.

    python check_live.py
"""
import json
import urllib.error
import urllib.request

BASE = "https://api.specstream.ai/yandex"


def call(url, key=None, body=None):
    headers = {"Accept": "application/json", "Content-Type": "application/json", "User-Agent": "yandex-migration-check/1.0"}
    if key is not None:
        headers["Authorization"] = f"Api-Key {key}"
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=60) as reply:
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        with error:
            return error.code, json.load(error)


status, about = call(BASE)
assert status == 200 and about["replaces"] == "https://searchapi.api.cloud.yandex.net", (status, about)
print(f"{about['base_address']} replaces {about['replaces']}, key in the {about['key']}")
body = {"query": {"searchType": "SEARCH_TYPE_COM", "queryText": "best ski resorts in Kazakhstan"}}
for label, key in (("no key", None), ("made up key", "made-up-key")):
    status, reply = call(BASE + "/v2/web/search", key, body)
    assert status == 401 and reply.get("code") == 16 and "message" in reply, (status, reply)
    print(f"{label:12} 401 code 16: {reply['message'][:90]}")
print("The route answers in Yandex Cloud's own error shape. Set SPECSTREAM_API_KEY to search.")
