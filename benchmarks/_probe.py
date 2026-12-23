import json, ssl, time
from urllib.parse import urlencode
from ngbse.public_transport import PinnedHTTPS
Q = "Does left atrial appendage occlusion device alter the echocardiography and electrocardiogram parameters"
def get(host, path, params=(), accept="*/*", timeout=24):
    time.sleep(1); begun = time.monotonic()
    c = PinnedHTTPS(host, port=443, timeout=timeout, context=ssl.create_default_context())
    try:
        c.request("GET", path + ("?" + urlencode(params) if params else ""), headers={"User-Agent": "NGBSE-research/1 (https://eaimodel.nl/ngbse/)", "Accept": accept, "Accept-Encoding": "identity", "Connection": "close"})
        r = c.getresponse(); b = r.read(400000)
        print(json.dumps({"host": host, "path": path[:80], "accept": accept[:30], "http": r.status, "headers": {k: v[:80] for k, v in r.getheaders() if k.lower() in {"content-type", "content-encoding", "content-length", "location", "server", "retry-after"}}, "read": len(b), "seconds": round(time.monotonic() - begun, 1), "start": b[:160].decode("utf-8", "replace")}))
    except Exception as e:
        print(json.dumps({"host": host, "path": path[:80], "failed": type(e).__name__, "seconds": round(time.monotonic() - begun, 1)}))
    finally: c.close()
doc = "application/geo+json, application/json, application/vnd.api+json, application/xhtml+xml, text/csv, text/html, text/markdown, text/plain"
get("pubmed.ncbi.nlm.nih.gov", "/21645374/", accept=doc)
get("pubmed.ncbi.nlm.nih.gov", "/21645374/", accept="text/html")
for a in ("application/json", "*/*"): get("www.ebi.ac.uk", "/europepmc/webservices/rest/article/MED/21645374", accept=a)
get("eutils.ncbi.nlm.nih.gov", "/entrez/eutils/efetch.fcgi", (("db", "pubmed"), ("id", "21645374"), ("rettype", "abstract"), ("retmode", "text")), accept="text/plain")
for q in (Q, "who carried the weight of the world on his shoulders", "left atrial appendage"):
    for p in ((("query", q), ("page[size]", 5), ("disable-facets", "true")), (("query", q), ("page[size]", 5))): get("api.datacite.org", "/dois", p, accept="application/json")
