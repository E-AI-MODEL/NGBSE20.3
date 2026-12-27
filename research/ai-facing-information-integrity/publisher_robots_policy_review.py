"""Conservative pilot qualification, with bounded publisher-requested pacing.

This is not a general RFC 9309 parser or permission grant. It retains existing
strict pilot stops; the only adjustment is to actually honor finite longer
crawl delays within a pre-registered budget. No external actions here.
"""
from math import isfinite

def qualify(body: bytes, paths: list[str], minimum: float = 3.0, maximum: float = 60.0) -> dict:
    if not (isfinite(minimum) and isfinite(maximum) and 3 <= minimum <= maximum <= 60):
        raise ValueError("Invalid registered pacing bounds")
    if not paths or any(not isinstance(p,str) or not p.startswith("/") for p in paths):
        raise ValueError("Exact registered paths required")
    try:
        # Preserve the earlier conservative grammar; ambiguous inline comments,
        # wildcard disallows and unknown directives remain stopped.
        text = body.decode("utf-8","strict")
        directives = [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]
        rules = [(l.split(":",1)[0].strip().lower(), l.split(":",1)[1].strip()) for l in directives]
        delays = [float(v) for k,v in rules if k == "crawl-delay"]
        pace = all(isfinite(d) and 0 <= d <= maximum for d in delays)
        checks = {
            "wildcard_group": any(k=="user-agent" and v=="*" for k,v in rules),
            "recognized_directives": all(k in ("user-agent","disallow","allow","sitemap","crawl-delay","content-signal") for k,v in rules),
            "conservative_disallow": all(not v or (not any(x in v for x in ("*","$")) and not any(p.startswith(v) for p in paths)) for k,v in rules if k=="disallow"),
            "ai_input_policy": all("ai-input=no" not in v.lower() for k,v in rules if k=="content-signal"),
            "pace_permitted": pace,
        }
        accepted = all(checks.values())
        return {"qualified":accepted,"checks":checks,"wait_seconds":max([minimum]+delays) if accepted else None,
                "no_inference_of_prohibition":True}
    except (ValueError, UnicodeDecodeError, IndexError):
        return {"qualified":False,"category":"parse_or_pacing_value_invalid","wait_seconds":None,
                "no_inference_of_prohibition":True}
