"""Small authenticated Infrai client used by the matter workflow."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(
        self,
        key: str | None = None,
        base_url: str = "https://api.infrai.cc",
        opener: Callable[..., Any] | None = None,
        sleeper: Callable[[float], None] = time.sleep,
    ):
        self.key = key or os.environ.get("INFRAI_API_KEY")
        if not self.key:
            raise ValueError("INFRAI_API_KEY is required")
        self.base_url = base_url.rstrip("/")
        self.opener = opener or urllib.request.urlopen
        self.sleeper = sleeper

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        query: dict[str, str] | None = None,
        request_key: str | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        headers = {"Authorization": f"Bearer {self.key}"}
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode("utf-8")
        if request_key:
            headers["Idempotency-Key"] = request_key
        for attempt in range(3):
            request = urllib.request.Request(url, data=body, headers=headers, method=method)
            try:
                response = self.opener(request)
                status = getattr(response, "status", 200)
                raw = response.read()
            except urllib.error.HTTPError as exc:
                status = exc.code
                raw = exc.read()
                if status >= 500 or status == 429:
                    if attempt < 2:
                        delay = float(exc.headers.get("Retry-After", 2**attempt))
                        self.sleeper(delay)
                        continue
            except urllib.error.URLError:
                if attempt < 2:
                    self.sleeper(2**attempt)
                    continue
                raise
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope.get("data")
        raise RuntimeError("request retries exhausted")

    def dns_domain_get(self, domain: str) -> Any:
        return self.request("GET", "/v1/dns/domain/get", query={"domain": domain})

    def dns_record_upsert(self, record: dict[str, Any], request_key: str) -> Any:
        return self.request("PUT", "/v1/dns/record/upsert", record, request_key=request_key)

    def verify_email_domain(self, domain: str) -> Any:
        return self.request("POST", "/v1/email/domain/verify", {"domain": domain}, request_key=f"verify-{domain}")

    def send_email(self, message: dict[str, Any], request_key: str) -> Any:
        return self.request("POST", "/v1/email/send", message, request_key=request_key)
