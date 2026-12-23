"""Opt-in reachability probe: a few spaced requests to two public web archives, printed as status lines only."""
import json
import ssl
import time
from urllib.parse import urlencode

from ngbse.public_transport import PinnedHTTPS, SOCKET_TIMEOUT

PAGE = "https://www.opengrey.eu/"


def get(host, target):
    time.sleep(3)
    connection = PinnedHTTPS(host, port=443, timeout=SOCKET_TIMEOUT * 3, context=ssl.create_default_context())
    try:
        connection.request("GET", target, headers={"User-Agent": "NGBSE-research/1 (https://eaimodel.nl/ngbse/)",
                                                   "Accept-Encoding": "identity", "Connection": "close"})
        r = connection.getresponse()
        body = r.read(200_000)
        return {"host": host, "target": target, "http": r.status, "type": r.getheader("Content-Type"),
                "length": len(body), "location": r.getheader("Location"), "retry_after": r.getheader("Retry-After"),
                "memento": r.getheader("Memento-Datetime")}, body
    except Exception as exc:
        return {"host": host, "target": target, "failed": type(exc).__name__}, b""
    finally:
        connection.close()


def main():
    for host, index, replay in (("web.archive.org", "/cdx/search/cdx", "/web/{ts}id_/{url}"),
                                ("arquivo.pt", "/wayback/cdx", "/noFrame/replay/{ts}id_/{url}")):
        row, body = get(host, index + "?" + urlencode({"url": PAGE, "output": "json", "limit": 5}))
        print(json.dumps(row), "\n ", body[:900].decode("utf-8", "replace").replace("\n", "\n  "))
        for form in (PAGE, PAGE.removeprefix("https://")):
            row, body = get(host, replay.format(ts="2019", url=form))
            print(json.dumps(row), "phrase:", b"grey literature" in body.lower())


if __name__ == "__main__":
    main()
