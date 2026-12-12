import base64
import hashlib
import hmac
import json
import time
import urllib.parse
import urllib.request
from jiexing_sdk import fail, ok, read_input


def sign_url(url, secret):
    if not secret:
        return url
    timestamp = str(round(time.time() * 1000))
    string_to_sign = f"{timestamp}\n{secret}".encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), string_to_sign, digestmod=hashlib.sha256).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(digest))
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}timestamp={timestamp}&sign={sign}"


def main():
    payload = read_input()
    cfg = payload.get("config") or {}
    conn = payload.get("connection") or {}
    conn_cfg = conn.get("config") or {}

    webhook = str(cfg.get("webhookUrl") or conn_cfg.get("webhookUrl") or "").strip()
    secret = str(conn.get("secret") or "").strip()
    if not webhook:
        fail("请提供 connectionId（钉钉连接）或 webhookUrl")

    title = str(cfg.get("title") or "").strip()
    text = str(cfg.get("text") or "").strip()
    body = (
        {"msgtype": "markdown", "markdown": {"title": title, "text": text}}
        if title
        else {"msgtype": "text", "text": {"content": text}}
    )
    req = urllib.request.Request(
        sign_url(webhook, secret),
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        result = json.loads(resp.read().decode("utf-8"))
    if result.get("errcode", 0) != 0:
        fail(f"钉钉返回错误：{result.get('errmsg', result)}")
    ok(result)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        fail(error)
