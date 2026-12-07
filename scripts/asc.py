#!/usr/bin/env python3
"""A tiny App Store Connect API client for the App Store edition (no dependencies).

The JWT is signed with openssl (ES256). The key itself never goes in this repo: it stays in
~/.appstoreconnect/private_keys/AuthKey_<KEY_ID>.p8, and the ids come from the environment.

    export ASC_KEY_ID=...  ASC_ISSUER_ID=...
    python3 scripts/asc.py GET /v1/apps/<app id>/reviewSubmissions
    python3 scripts/asc.py PATCH /v1/reviewSubmissions/<id> '{"data": {...}}'

Or import it: `import asc; asc.call("GET", "/v1/...")` with scripts/ on sys.path.
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

API = "https://api.appstoreconnect.apple.com"


def _b64(data: bytes) -> bytes:
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def _der_to_raw(der: bytes) -> bytes:
    # openssl returns an ASN.1 DER signature; JWT wants the raw 64-byte r||s.
    i = 2 if der[1] < 0x80 else 2 + (der[1] & 0x7F)
    out = b""
    for _ in range(2):
        assert der[i] == 2
        n = der[i + 1]
        out += der[i + 2:i + 2 + n].lstrip(b"\0").rjust(32, b"\0")
        i += 2 + n
    return out


def token() -> str:
    key_id = os.environ["ASC_KEY_ID"]
    issuer = os.environ["ASC_ISSUER_ID"]
    key = os.path.expanduser(f"~/.appstoreconnect/private_keys/AuthKey_{key_id}.p8")
    now = int(time.time())
    header = _b64(json.dumps({"alg": "ES256", "kid": key_id, "typ": "JWT"}).encode())
    claims = _b64(json.dumps({"iss": issuer, "iat": now, "exp": now + 1100,
                              "aud": "appstoreconnect-v1"}).encode())
    message = header + b"." + claims
    der = subprocess.run(["openssl", "dgst", "-sha256", "-sign", key], input=message,
                         capture_output=True, check=True).stdout
    return (message + b"." + _b64(_der_to_raw(der))).decode()


def call(method: str, path: str, body=None):
    url = path if path.startswith("http") else API + path
    request = urllib.request.Request(url, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": "Bearer " + token(),
                                              "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request) as response:
            data = response.read()
            return json.loads(data) if data else {}
    except urllib.error.HTTPError as error:
        print(f"HTTP {error.code} {method} {path}\n{error.read().decode()}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        raise SystemExit(2)
    payload = json.loads(sys.argv[3]) if len(sys.argv) > 3 else None
    print(json.dumps(call(sys.argv[1].upper(), sys.argv[2], payload), indent=2))
