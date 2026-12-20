"""
界行（AutoRPA.Core）社区扩展动作：2FA 动态验证码（TOTP / RFC 6238）。

输入：stdin JSON {"actionId","config","connection","variables","runtime"}
输出：stdout JSON {"ok": true, "value": "123456", "outputs": {...}}

仅依赖 Python 标准库，无需 pip 安装任何三方包。
"""

import base64
import binascii
import hashlib
import hmac
import json
import re
import struct
import sys
import time
from datetime import datetime
from urllib.parse import parse_qs, unquote, urlparse

HASHES = {"SHA1": hashlib.sha1, "SHA256": hashlib.sha256, "SHA512": hashlib.sha512}
DEFAULT_DIGITS = 6
DEFAULT_PERIOD = 30
DEFAULT_ALGORITHM = "SHA1"
# 单个时间窗口最多等待的秒数，避免撞上宿主 30s 的插件超时；可由 config.waitMaxSeconds 覆盖。
MAX_WAIT_SECONDS = 20


def emit(payload):
    print(json.dumps(payload, ensure_ascii=False))
    sys.exit(0)


def fail(message):
    emit({"ok": False, "error": str(message)})


def as_int(value, fallback):
    if value is None or value == "":
        return fallback
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return fallback
    return number if number > 0 else fallback


def parse_otpauth(uri):
    """解析 otpauth://totp/Issuer:account?secret=...&digits=...&period=...&algorithm=..."""
    parsed = urlparse(uri)
    if parsed.scheme.lower() != "otpauth":
        raise ValueError("不是 otpauth 链接")
    if parsed.netloc and parsed.netloc.upper() != "TOTP":
        raise ValueError(f"仅支持 otpauth://totp/，当前为 {parsed.netloc}")

    params = {key.lower(): values[0] for key, values in parse_qs(parsed.query).items() if values}
    secret = (params.get("secret") or "").strip()
    if not secret:
        raise ValueError("otpauth 链接中缺少 secret 参数")

    label = unquote(parsed.path.lstrip("/"))
    issuer = (params.get("issuer") or "").strip()
    account = label
    if ":" in label:
        head, tail = label.split(":", 1)
        issuer = issuer or head.strip()
        account = tail.strip()

    return {
        "secret": secret,
        "digits": as_int(params.get("digits"), None),
        "period": as_int(params.get("period"), None),
        "algorithm": (params.get("algorithm") or "").strip().upper() or None,
        "issuer": issuer,
        "account": account,
    }


def normalize_base32(raw):
    cleaned = re.sub(r"[\s\-_]", "", str(raw)).upper().rstrip("=")
    if not cleaned:
        raise ValueError("密钥为空")
    if not re.fullmatch(r"[A-Z2-7]+", cleaned):
        raise ValueError("密钥不是合法 Base32（仅允许 A-Z 与 2-7）")
    padding = (-len(cleaned)) % 8
    return cleaned + "=" * padding


def totp_code(key, counter, digits, hash_name):
    digest = hmac.new(key, struct.pack(">Q", counter), HASHES[hash_name]).digest()
    offset = digest[-1] & 0x0F
    binary = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(binary % (10 ** digits)).zfill(digits)


def pick_secret(config, connection):
    """密钥优先级：config.secret > 连接 secret/totpSecret > 连接 config.secret。"""
    candidates = [
        config.get("secret"),
        connection.get("secret"),
        connection.get("totpSecret"),
        (connection.get("config") or {}).get("secret") if isinstance(connection.get("config"), dict) else None,
        (connection.get("config") or {}).get("totpSecret") if isinstance(connection.get("config"), dict) else None,
    ]
    for candidate in candidates:
        text = str(candidate or "").strip()
        if text:
            return text
    return ""


def main():
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError as error:
        fail(f"入参不是合法 JSON：{error}")

    config = payload.get("config") or {}
    connection = payload.get("connection") or {}
    if not isinstance(connection, dict):
        connection = {}

    raw_secret = pick_secret(config, connection)
    if not raw_secret:
        fail("请填写 Base32 密钥（secret），或在连接管理中把密钥存到连接的 secret 字段后填写 connectionId")

    uri_meta = {}
    if raw_secret.lower().startswith("otpauth://"):
        try:
            uri_meta = parse_otpauth(raw_secret)
        except ValueError as error:
            fail(f"otpauth 链接解析失败：{error}")
        raw_secret = uri_meta["secret"]

    digits = as_int(config.get("digits"), uri_meta.get("digits") or DEFAULT_DIGITS)
    period = as_int(config.get("period"), uri_meta.get("period") or DEFAULT_PERIOD)
    algorithm = str(config.get("algorithm") or uri_meta.get("algorithm") or DEFAULT_ALGORITHM).strip().upper()
    raw_min_valid = config.get("minValidSeconds")
    if raw_min_valid is None or raw_min_valid == "":
        min_valid = 5
    else:
        try:
            min_valid = int(str(raw_min_valid).strip())
        except (TypeError, ValueError):
            min_valid = 5
    if min_valid < 0:
        min_valid = 0

    if digits < 4 or digits > 10:
        fail("验证码位数需在 4-10 之间")
    if period < 5 or period > 600:
        fail("时间窗口需在 5-600 秒之间")
    if algorithm not in HASHES:
        fail(f"不支持的哈希算法：{algorithm}（仅支持 SHA1 / SHA256 / SHA512）")

    try:
        key = base64.b32decode(normalize_base32(raw_secret))
    except (ValueError, binascii.Error):
        # 报错回显里绝不带出密钥原文，避免日志泄露 2FA 种子。
        fail("密钥 Base32 解码失败，请检查是否复制完整")
    if not key:
        fail("密钥解码结果为空，请检查密钥是否完整")

    now = time.time()
    counter = int(now // period)
    remaining = period - (now % period)
    waited = 0.0
    warning = ""

    if min_valid > 0 and remaining < min_valid:
        # 等过当前码失效点即可拿到新周期的完整有效期，只需等 remaining 秒。
        wait_seconds = remaining + 0.05
        wait_limit = as_int(config.get("waitMaxSeconds"), MAX_WAIT_SECONDS)
        if wait_seconds <= wait_limit:
            time.sleep(wait_seconds)
            waited = round(wait_seconds, 2)
            now = time.time()
            counter = int(now // period)
            remaining = period - (now % period)
        else:
            warning = (
                f"当前验证码仅剩 {int(remaining)} 秒，需要等待 {int(wait_seconds)} 秒才能换新码"
                f"（超过等待上限 {wait_limit} 秒），已直接返回当前验证码"
            )

    code = totp_code(key, counter, digits, algorithm)
    expires_at = datetime.fromtimestamp((counter + 1) * period).strftime("%Y-%m-%d %H:%M:%S")

    outputs = {
        "code": code,
        "remaining": int(remaining),
        "period": period,
        "digits": digits,
        "algorithm": algorithm,
        "expiresAt": expires_at,
        "waitedSeconds": waited,
    }
    if uri_meta.get("issuer"):
        outputs["issuer"] = uri_meta["issuer"]
    if uri_meta.get("account"):
        outputs["account"] = uri_meta["account"]
    if warning:
        outputs["warning"] = warning

    emit({"ok": True, "value": code, "outputs": outputs})


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:  # 兜底：任何未预期异常都以协议格式返回，避免宿主只看到 stderr
        fail(f"生成验证码失败：{type(error).__name__} {error}")
