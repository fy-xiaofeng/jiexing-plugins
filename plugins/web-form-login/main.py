import time
from jiexing_sdk import call_action, fail, ok, read_input


def main():
    payload = read_input()
    cfg = payload.get("config") or {}
    call_action("action.open", {"targetRef": "web:browser", "url": cfg["url"], "timeoutMs": 25000})
    call_action("action.activate", {"targetRef": "web:browser", "timeoutMs": 10000})
    time.sleep(1.2)
    call_action("action.input", {
        "targetRef": "web:browser",
        "selector": {"target": "web", "strategy": "css", "value": cfg["usernameSelector"]},
        "text": str(cfg.get("username") or ""),
    })
    call_action("action.input", {
        "targetRef": "web:browser",
        "selector": {"target": "web", "strategy": "css", "value": cfg["passwordSelector"]},
        "text": str(cfg.get("password") or ""),
    })
    call_action("action.click", {
        "targetRef": "web:browser",
        "selector": {"target": "web", "strategy": "css", "value": cfg["submitSelector"]},
    })
    ok({"submitted": True, "url": cfg["url"]})


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        fail(error)
