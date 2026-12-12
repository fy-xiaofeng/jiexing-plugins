import time
from jiexing_sdk import call_action, fail, ok, read_input


def main():
    payload = read_input()
    cfg = payload.get("config") or {}
    url = str(cfg.get("url") or "").strip()
    selector = str(cfg.get("selector") or "").strip()
    wait_ms = int(cfg.get("waitMs") or 1500)
    if not url or not selector:
        fail("请提供 url 和 selector")

    call_action("action.open", {"targetRef": "web:browser", "url": url, "timeoutMs": 25000})
    call_action("action.activate", {"targetRef": "web:browser", "timeoutMs": 10000})
    if wait_ms > 0:
        time.sleep(min(wait_ms, 30000) / 1000.0)

    res = call_action("action.getText", {
        "targetRef": "web:browser",
        "selector": {"target": "web", "strategy": "css", "value": selector},
        "timeoutMs": 15000,
    })
    text = (res.get("outputs") or {}).get("value", "")
    ok(text, {"text": text, "url": url})


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        fail(error)
