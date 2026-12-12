"""
界行（AutoRPA.Core）零依赖 Python 脚本插件 SDK。
封装 stdin/stdout 协议与调用本机基础动作（POST /api/v1/actions/execute）。
"""
import json
import os
import sys
import urllib.error
import urllib.request


def read_input():
    raw = sys.stdin.read().strip()
    return json.loads(raw) if raw else {}


def ok(value=None, outputs=None):
    payload = {"ok": True, "value": value}
    if isinstance(outputs, dict):
        payload["outputs"] = outputs
    print(json.dumps(payload, ensure_ascii=False))
    sys.exit(0)


def fail(message):
    print(json.dumps({"ok": False, "error": str(message)}, ensure_ascii=False))
    sys.exit(0)


def call_action(action, config, timeout_ms=30000):
    """调用界行本机基础动作（如 action.open / action.click / action.input / action.getText）。"""
    api_url = os.environ.get("JIEXING_API_URL", "http://127.0.0.1:18790").rstrip("/")
    token = os.environ.get("JIEXING_API_TOKEN", "").strip()
    if not token:
        token_file = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Jiexing", "AutoRPA", "api-token")
        if os.path.exists(token_file):
            with open(token_file, "r", encoding="utf-8") as fh:
                token = fh.read().strip()

    body = json.dumps({"action": action, "config": config, "timeoutMs": timeout_ms}).encode("utf-8")
    req = urllib.request.Request(
        f"{api_url}/api/v1/actions/execute",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=max(10, timeout_ms / 1000 + 5)) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"调用基础动作 {action} 失败（HTTP {err.code}）：{detail}") from err
