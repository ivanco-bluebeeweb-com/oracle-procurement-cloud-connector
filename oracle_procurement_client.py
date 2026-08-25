"""Thin OAuth2 / Basic Auth REST client for Oracle Fusion Cloud Procurement.

Pod capability differs by activated offering (Functional Setup Manager), license,
and data security. The client speaks generic Fusion REST and never assumes a
resource exists before the pod confirms it via a real response.
"""
from __future__ import annotations

import time
from typing import Any
from urllib.parse import urljoin

import httpx


class OracleProcurementError(RuntimeError):
    """A safe provider-facing error; never includes credentials."""

    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


def normalise_base_url(value: str) -> str:
    url = (value or "").strip().rstrip("/")
    if not url.startswith("https://"):
        raise OracleProcurementError("Pod base URL must be an HTTPS host, e.g. https://my-pod.fa.us2.oraclecloud.com.")
    return url


def rest_items(body: Any) -> list[dict[str, Any]]:
    """Normalise Oracle Fusion REST collection envelopes to a list of objects."""
    if isinstance(body, list):
        return [item for item in body if isinstance(item, dict)]
    if not isinstance(body, dict):
        return []
    items = body.get("items", body.get("value", []))
    return items if isinstance(items, list) else []


class OracleProcurementClient:
    """REST client supporting OAuth2 client credentials or Basic Auth against
    Oracle Fusion Cloud Procurement's fscmRestApi family."""

    def __init__(
        self,
        auth_mode: str,
        base_url: str,
        *,
        client_id: str | None = None,
        client_secret: str | None = None,
        token_url: str | None = None,
        username: str | None = None,
        password: str | None = None,
        timeout: float = 30.0,
    ):
        self.auth_mode = auth_mode
        self.base_url = normalise_base_url(base_url)
        self.client_id = client_id
        self.client_secret = client_secret
        self.token_url = (token_url or "").strip()
        self.username = username
        self.password = password
        self.timeout = timeout
        self._token: str | None = None
        self._token_expiry: float = 0.0

    async def _get_token(self) -> str:
        if self._token and time.time() < self._token_expiry - 30:
            return self._token
        if not self.token_url:
            raise OracleProcurementError("OAuth2 mode requires a token URL.")
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                resp = await client.post(
                    self.token_url,
                    data={"grant_type": "client_credentials"},
                    auth=(self.client_id or "", self.client_secret or ""),
                )
            except httpx.HTTPError as exc:
                raise OracleProcurementError(f"Could not reach the OAuth2 token endpoint: {exc}", retryable=True) from exc
        if resp.status_code >= 400:
            raise OracleProcurementError(f"OAuth2 token request failed ({resp.status_code}).")
        body = resp.json()
        token = body.get("access_token")
        if not token:
            raise OracleProcurementError("OAuth2 token response did not include an access_token.")
        self._token = token
        self._token_expiry = time.time() + float(body.get("expires_in", 3600))
        return token

    async def _auth_kwargs(self) -> dict[str, Any]:
        if self.auth_mode == "oauth2":
            token = await self._get_token()
            return {"headers": {"Authorization": f"Bearer {token}"}}
        return {"auth": (self.username or "", self.password or "")}

    async def request(self, method: str, path: str, *, params: dict | None = None, json_body: dict | None = None) -> Any:
        url = urljoin(self.base_url + "/", path.lstrip("/"))
        auth_kwargs = await self._auth_kwargs()
        headers = {"Accept": "application/json", **auth_kwargs.pop("headers", {})}
        if json_body is not None:
            headers["Content-Type"] = "application/json"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                resp = await client.request(method, url, params=params, json=json_body, headers=headers, **auth_kwargs)
            except httpx.HTTPError as exc:
                raise OracleProcurementError(f"Could not reach the Oracle Procurement pod: {exc}", retryable=True) from exc
        if resp.status_code == 401:
            raise OracleProcurementError("Authentication failed — check credentials and token/URL.")
        if resp.status_code == 404:
            raise OracleProcurementError("Resource not found — this offering may not be enabled on this pod.")
        if resp.status_code >= 500:
            raise OracleProcurementError(f"Oracle Procurement pod returned a server error ({resp.status_code}).", retryable=True)
        if resp.status_code >= 400:
            raise OracleProcurementError(f"Oracle Procurement pod rejected the request ({resp.status_code}): {resp.text[:300]}")
        if not resp.content:
            return {}
        try:
            return resp.json()
        except ValueError:
            return {}

    async def probe(self, path: str) -> bool:
        """Check whether a resource path is reachable without raising."""
        try:
            await self.request("get", path, params={"limit": 1})
            return True
        except OracleProcurementError:
            return False
