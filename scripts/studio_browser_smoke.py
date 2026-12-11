"""Actual Chrome UI exercise. Uses runner-installed ChromeDriver, no pip/npm.

Fixture runs test interaction and state, live run tests the real public route.
The fixture is never an available mode in the production Studio CLI.
"""
import base64
import contextlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen

from ngbse.studio import LocalServer, Studio
from ngbse.discovery_adapters import datacite_metadata

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_studio import fixture, make_receipt, QUESTION, FOLLOW

OUTPUT = Path("artifacts/studio-browser")
ELEMENT = "element-6066-11e4-a52e-4f735466cecf"


def wait(fn, timeout=30):
    end = time.monotonic() + timeout
    last = None
    while time.monotonic() < end:
        try:
            last = fn()
            if last:
                return last
        except Exception as exc:
            last = type(exc).__name__
        time.sleep(0.2)
    raise AssertionError("Browser condition timed out: " + str(last))


@contextlib.contextmanager
def serve(studio):
    with LocalServer(studio) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()
            studio.join()


class Driver:
    def __init__(self, base, downloads):
        self.base = base
        self.id = None
        result = self.request("POST", "/session", {"capabilities": {"alwaysMatch": {
            "browserName": "chrome", "goog:chromeOptions": {
                "args": ["--headless=new", "--disable-dev-shm-usage", "--window-size=1280,950",
                         "--no-first-run", "--no-default-browser-check"],
                "prefs": {"download.default_directory": str(downloads),
                          "download.prompt_for_download": False}}}}})
        self.id = result["sessionId"]
        self.capabilities = result["capabilities"]

    def request(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        with urlopen(Request(self.base + path, data=data, method=method,
                            headers={"Content-Type": "application/json"}), timeout=30) as resp:
            value = json.loads(resp.read())["value"]
        if isinstance(value, dict) and "error" in value:
            raise RuntimeError(value["error"])
        return value

    def call(self, method, path, body=None):
        return self.request(method, "/session/" + self.id + path, body)

    def js(self, code, *args):
        return self.call("POST", "/execute/sync", {"script": code, "args": list(args)})

    def open(self, url):
        self.call("POST", "/url", {"url": url})

    def find(self, selector):
        return self.call("POST", "/element", {"using": "css selector", "value": selector})[ELEMENT]

    def click(self, selector):
        self.call("POST", "/element/" + self.find(selector) + "/click", {})

    def fill(self, selector, text, clear=True):
        eid = self.find(selector)
        if clear:
            self.call("POST", "/element/" + eid + "/clear", {})
        self.call("POST", "/element/" + eid + "/value", {"text": text, "value": list(text)})

    def text(self, selector):
        return self.call("GET", "/element/" + self.find(selector) + "/text")

    def ready(self):
        wait(lambda: self.js("return document.querySelectorAll('input[name=provider]').length > 0"))

    def phase(self, label, timeout=90):
        wait(lambda: self.text("#phase") == label, timeout=timeout)

    def screenshot(self, name):
        (OUTPUT / (name + ".png")).write_bytes(base64.b64decode(self.call("GET", "/screenshot")))

    def mobile(self):
        self.call("POST", "/goog/cdp/execute",
                  {"cmd": "Emulation.setDeviceMetricsOverride",
                   "params": {"width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True}})

    def close(self):
        if self.id:
            self.call("DELETE", "")


def current(studio):
    rid = studio.list()["runs"][0]["id"]
    return rid, studio.inspect(rid)


def run_fixture(driver, root, downloads):
    studio = fixture(root)
    with serve(studio) as server:
        driver.open(server.launch_url)
        driver.ready()
        driver.screenshot("01-desktop-start")
        driver.fill("#question", QUESTION)
        driver.fill("#actions", "5")
        driver.fill("#hits", "1")
        driver.click("#ballm")
        driver.fill("#model", "fixture-model")
        driver.click("#public")
        driver.click("#start-button")
        driver.phase("Wacht op model")
        rid, checkpoint = current(studio)
        assert checkpoint["report"]["actions"] == 3
        assert checkpoint["phase"] == "awaiting_receipt"
        driver.click('[data-tab="versions"]')
        assert "veldverschillen" in driver.text("#view")
        driver.click('[data-tab="gaps"]')
        assert "structured_difference" in driver.text("#view")
        driver.click('[data-tab="sources"]')
        assert NEW_REFERENCE in driver.text("#view")
        driver.screenshot("02-desktop-checkpoint")
        driver.click("#request-download")
        request_file = downloads / "ngbse-request.json"
        wait(request_file.is_file)
        request = json.loads(request_file.read_text())
        assert request == checkpoint["report"]["model_handoff"]["request"]
        receipt_path = downloads / "fixture-receipt.json"
        receipt_path.write_text(json.dumps(make_receipt(checkpoint["report"])))
        driver.fill("#receipt-file", str(receipt_path), clear=False)
        driver.click("#submit-receipt")
        driver.phase("Kies vervolg")
        assert driver.js("return document.querySelector('.approve-model').disabled")
        driver.click("#approve-question")
        driver.click(".approve-model")
        driver.phase("Afgerond")
        final = studio.inspect(rid)
        assert final["report"]["actions"] == 5
        assert list(final["report"]["rounds"].values())[-1]["query"] == FOLLOW
        driver.click('[data-tab="overview"]')
        assert FOLLOW in driver.text("#view")
        driver.screenshot("03-desktop-result")
        driver.click("#export")
        exported = downloads / ("ngbse-" + rid[:8] + ".json")
        wait(exported.is_file)
        assert json.loads(exported.read_text()) == {"report": final["report"], "events": final["events"]}
        driver.mobile()
        driver.call("POST", "/refresh", {})
        driver.ready()
        driver.phase("Afgerond")
        driver.click('[data-tab="journal"]')
        assert final["report"]["head"]["digest"] in driver.text("#view")
        # Actual narrow viewport, not a resized screenshot.
        widths = driver.js("return [innerWidth,document.documentElement.scrollWidth,document.documentElement.clientWidth]")
        assert widths[0] == 390 and widths[1] <= widths[2] + 1, widths
        driver.js("document.querySelector('.results').scrollIntoView()")
        driver.screenshot("04-mobile-journal")
        # New model-free run in the same mobile viewport.
        driver.fill("#question", QUESTION)
        driver.fill("#actions", "5")
        driver.fill("#hits", "1")
        if not driver.js("return document.querySelector('#public').checked"):
            driver.click("#public")
        if driver.js("return document.querySelector('#ballm').checked"):
            driver.click("#ballm")
        driver.click("#start-button")
        wait(lambda: len(studio.list()["runs"]) == 2)
        second_id = studio.list()["runs"][0]["id"]
        wait(lambda: driver.js("return document.querySelector('#history').value") == second_id and studio.inspect(second_id)["phase"] == "finished")
        driver.phase("Afgerond")
        _, second = current(studio)
        assert second["report"]["productive_followups"][0]["new_capture_count"] == 1
        assert second["report"]["model_jobs"] == {}
        driver.click('[data-tab="overview"]')
        assert "Vervolgonderzoek" in driver.text("#view")
        driver.js("document.querySelector('.results').scrollIntoView()")
        driver.screenshot("05-mobile-modelvrij")
        print("UI_FIXTURE " + json.dumps({"desktop_actions": final["report"]["actions"],
              "mobile_actions": second["report"]["actions"], "reopened": True, "receipt_import": True,
              "request_export": True, "report_export": True, "mobile_widths": widths,
              "selected_query": FOLLOW, "model_free_followups": len(second["report"]["productive_followups"])}))


NEW_REFERENCE = "https://data.example.org/latest.json"


def run_live(driver, root):
    studio = Studio(root, providers={"datacite-metadata": datacite_metadata})
    with serve(studio) as server:
        driver.call("POST", "/goog/cdp/execute", {"cmd": "Emulation.clearDeviceMetricsOverride", "params": {}})
        driver.open(server.launch_url)
        driver.ready()
        q = "water AND relatedIdentifiers.relationType:IsNewVersionOf AND types.resourceTypeGeneral:Dataset"
        driver.fill("#question", q)
        driver.fill("#actions", "7")
        driver.fill("#hits", "2")
        driver.click("#public")
        driver.click("#start-button")
        driver.phase("Afgerond", timeout=150)
        rid, result = current(studio)
        r = result["report"]
        assert r["documents"] and r["structured"]["comparisons"] and not r["model_jobs"]
        driver.click('[data-tab="versions"]')
        assert "veldverschillen" in driver.text("#view")
        driver.screenshot("06-live-versions")
        driver.click('[data-tab="overview"]')
        driver.screenshot("07-live-overview")
        print("UI_LIVE " + json.dumps({"actions": r["actions"], "rounds": len(r["rounds"]),
              "captured_sources": [r["sources"][d["source_id"]]["reference"] for d in r["documents"].values()],
              "comparisons": [c["changes_count"] for c in r["structured"]["comparisons"]],
              "gap_followups": [{"type": f["gap_type"], "new_capture_count": f["new_capture_count"]}
                                for f in r.get("productive_followups", [])],
              "model_jobs": len(r["model_jobs"]), "head": r["head"]}))


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    executable = shutil.which("chromedriver")
    if executable is None and os.environ.get("CHROMEWEBDRIVER"):
        executable = str(Path(os.environ["CHROMEWEBDRIVER"]) / "chromedriver")
    if not executable:
        raise RuntimeError("Preinstalled ChromeDriver required")
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        downloads = temp / "downloads"
        downloads.mkdir()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        with (temp / "chromedriver.log").open("wb") as log:
            process = subprocess.Popen([executable, "--port=" + str(port), "--allowed-ips=127.0.0.1"],
                                       stdout=log, stderr=subprocess.STDOUT)
            driver = None
            try:
                base = "http://127.0.0.1:" + str(port)
                wait(lambda: json.load(urlopen(base + "/status", timeout=2))["value"]["ready"], timeout=15)
                driver = Driver(base, downloads)
                print("BROWSER " + str(driver.capabilities.get("browserVersion")))
                run_fixture(driver, temp / "fixture", downloads)
                run_live(driver, temp / "live")
            except Exception:
                if driver is not None:
                    try:
                        driver.screenshot("error")
                        print("UI_ERROR " + driver.text("#message"))
                    except Exception:
                        pass
                raise
            finally:
                if driver is not None:
                    try:
                        driver.close()
                    except Exception:
                        pass
                process.terminate()
                try:
                    process.wait(10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == "__main__":
    main()
