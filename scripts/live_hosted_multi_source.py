import io
import json
import tempfile
from pathlib import Path
from ngbse import hosted
from ngbse.ledger import Ledger
from ngbse.orchestrator import report

out = Path("artifacts/hosted-multi-source")
out.mkdir(parents=True, exist_ok=True)
receipts = []
with tempfile.TemporaryDirectory() as tmp:
    root = hosted.init(Path(tmp) / ".ngbse-hosted")
    app = hosted.make_application(root)
    def call(path, body=None, auth=True):
        data = b"" if body is None else json.dumps(body).encode()
        env = {"REQUEST_METHOD": "GET" if body is None else "POST",
               "SCRIPT_NAME": hosted.MOUNT, "PATH_INFO": path, "QUERY_STRING": "",
               "wsgi.url_scheme": "https", "HTTP_HOST": "eaimodel.nl",
               "wsgi.input": io.BytesIO(data), "CONTENT_LENGTH": str(len(data)),
               "CONTENT_TYPE": "application/json", "HTTP_ORIGIN": hosted.ORIGIN,
               "HTTP_X_NGBSE_TOKEN": hosted.token_at(root) if auth else ""}
        status = []
        raw = b"".join(app(env, lambda s,h: status.append(s)))
        return int(status[0].split()[0]), json.loads(raw)
    assert call("/api/runs", auth=False)[0] == 403
    routes = call("/api/runs")[1]["providers"]
    assert routes == ["datacite-metadata", "datacite", "wikipedia"]
    for selected in (routes, ["wikipedia"]):
        body = {"question": "urban heat island", "scope": "Public research descriptions and metadata",
                "providers": selected, "mode": "explore", "actions": 6 if len(selected)>1 else 3,
                "rounds": 1, "hits": 2, "public": True, "model": None}
        code, job = call("/api/runs", body)
        assert code == 202
        rid = job["id"]
        assert call("/api/runs/"+rid)[1]["phase"] == "queued"
        result = hosted.run_once(root)
        assert result == {"id":rid,"phase":"finished"}, result
        data = call("/api/runs/"+rid)[1]
        r = data["report"]
        assert data["phase"] == r["status"] == "finished"
        ledger = Ledger(root/(rid+".sqlite"))
        replay = report(ledger) == r
        searches = [{"provider":s["provider"],"status":s["status"],"hits":len(s["hits"])} for s in r["searches"].values()]
        state = ledger.read()["state"]
        docs = [{"reference":state["sources"][d["source_id"]]["reference"],"sha256":d["raw_sha256"],"size":d["raw_size"]} for d in state["documents"].values()]
        summary = {"selected":selected,"searches":searches,"documents":docs,"actions":r["actions"],"reason":r["reason"],"replay":replay,"model_jobs":len(r["model_jobs"]),"head":r["head"]}
        print("MULTISOURCE_RECEIPT "+json.dumps(summary),flush=True)
        receipts.append(summary)
        (out/"receipts.json").write_text(json.dumps(receipts,indent=2))
        assert replay and not r["model_jobs"] and r["actions"] <= body["actions"]
        assert {s["provider"] for s in searches} == set(selected)
assert any(d["reference"].startswith("https://en.wikipedia.org/") for d in receipts[1]["documents"])
assert all(any(s["provider"]==p and s["status"] in ("observed","partial") and s["hits"] for s in receipts[0]["searches"]) for p in routes)
print("LIVE_HOSTED_MULTI_SOURCE_CONFIRMED")
