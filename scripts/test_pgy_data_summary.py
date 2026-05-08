#!/usr/bin/env python3
"""Test PGY data_summary with xhshow-generated signature headers.

Usage:
    PGY_COOKIE='a1=...; web_session=...' uv run python scripts/test_pgy_data_summary.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from http.cookiejar import CookieJar
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener

from xhshow import Xhshow


DEFAULT_USER_ID = "60379f3c000000000101e53f"
DEFAULT_BUSINESS = "0"
DEFAULT_XSEC_APPID = "ratlin-carryon-merchant"
BASE_URL = "https://pgy.xiaohongshu.com/api/pgy/kol/data/data_summary"
REFERER_TEMPLATE = (
    "https://pgy.xiaohongshu.com/solar/pre-trade/blogger-detail/{user_id}"
    "?track_id=kolSearch_d4182bdee3c645cc9bde2495c84d0846"
    "&fromRoute=Advertiser_Kol&source=Advertiser_Kol"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Call PGY data_summary using xhshow-generated signature headers.")
    parser.add_argument("--user-id", default=DEFAULT_USER_ID, help="PGY blogger userId.")
    parser.add_argument("--business", default=DEFAULT_BUSINESS, help="business query value.")
    parser.add_argument("--xsec-appid", default=DEFAULT_XSEC_APPID, help="xsec app id used for signing.")
    parser.add_argument("--show-headers", action="store_true", help="Print generated signature headers.")
    parser.add_argument("--timeout", type=float, default=20.0, help="Request timeout in seconds.")
    return parser.parse_args()


def get_cookie() -> str:
    cookie = os.environ.get("PGY_COOKIE", "").strip()
    if not cookie:
        raise SystemExit("Missing PGY_COOKIE. Example: PGY_COOKIE='a1=...; web_session=...' uv run python ...")
    return cookie


def build_request(cookie: str, user_id: str, business: str, xsec_appid: str) -> tuple[Request, dict[str, str]]:
    client = Xhshow()
    params = {"userId": user_id, "business": business}
    url = f"{BASE_URL}?{urlencode(params)}"
    generated_headers = client.sign_headers_get(
        uri=BASE_URL,
        cookies=cookie,
        xsec_appid=xsec_appid,
        params=params,
    )

    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "zh-CN,zh;q=0.9",
        "cookie": cookie,
        "priority": "u=1, i",
        "referer": REFERER_TEMPLATE.format(user_id=user_id),
        "sec-ch-ua": '"Google Chrome";v="147", "Not.A/Brand";v="8", "Chromium";v="147"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36"
        ),
        **generated_headers,
    }

    return Request(url, headers=headers, method="GET"), generated_headers


def print_response(status: int, body: bytes) -> None:
    text = body.decode("utf-8", errors="replace")
    print(f"HTTP {status}")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        print(text[:2000])
        return

    print(json.dumps(data, ensure_ascii=False, indent=2)[:4000])


def main() -> int:
    args = parse_args()
    cookie = get_cookie()
    request, generated_headers = build_request(cookie, args.user_id, args.business, args.xsec_appid)

    if args.show_headers:
        print("Generated signature headers:")
        print(json.dumps(generated_headers, ensure_ascii=False, indent=2))

    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    try:
        with opener.open(request, timeout=args.timeout) as response:
            print_response(response.status, response.read())
            return 0
    except HTTPError as exc:
        print_response(exc.code, exc.read())
        return 1
    except URLError as exc:
        print(f"Request failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
