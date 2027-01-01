from typing import Optional
import httpx
from app.core.config import settings


class NoCodeBackendRepository:
    """Adapter HTTP REST para deploy usando NoCodeBackend (instância 778170_health_hub)."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        instance: Optional[str] = None,
        api_key: Optional[str] = None,
        transport: Optional[httpx.BaseTransport] = None,
    ):
        self.base_url = (base_url or settings.NOCODEBACKEND_BASE_URL).rstrip("/")
        self.instance = instance or settings.NOCODEBACKEND_INSTANCE
        self.api_key = api_key if api_key is not None else settings.NOCODEBACKEND_API_KEY
        self._client = httpx.Client(timeout=10.0, transport=transport)

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def health_check(self) -> bool:
        if not self.base_url or not self.instance:
            return False
        resp = self._client.get(
            f"{self.base_url}/read/users",
            params={"Instance": self.instance, "limit": 1},
            headers=self._headers(),
        )
        return resp.status_code == 200

    def list_records(self, table: str, filters: Optional[dict] = None) -> list[dict]:
        params = {"Instance": self.instance, **(filters or {})}
        resp = self._client.get(
            f"{self.base_url}/read/{table}",
            params=params,
            headers=self._headers(),
        )
        resp.raise_for_status()
        payload = resp.json()
        return payload.get("data", payload if isinstance(payload, list) else [])

    def get_record(self, table: str, record_id: int) -> dict:
        resp = self._client.get(
            f"{self.base_url}/read/{table}/{record_id}",
            params={"Instance": self.instance},
            headers=self._headers(),
        )
        resp.raise_for_status()
        payload = resp.json()
        return payload.get("data", payload)

    def create_record(self, table: str, data: dict) -> dict:
        resp = self._client.post(
            f"{self.base_url}/create/{table}",
            params={"Instance": self.instance},
            json=data,
            headers=self._headers(),
        )
        resp.raise_for_status()
        return resp.json()

    def update_record(self, table: str, record_id: int, data: dict) -> dict:
        resp = self._client.put(
            f"{self.base_url}/update/{table}/{record_id}",
            params={"Instance": self.instance},
            json=data,
            headers=self._headers(),
        )
        resp.raise_for_status()
        return resp.json()

    def delete_record(self, table: str, record_id: int) -> dict:
        resp = self._client.delete(
            f"{self.base_url}/delete/{table}/{record_id}",
            params={"Instance": self.instance},
            headers=self._headers(),
        )
        resp.raise_for_status()
        return resp.json() if resp.content else {}
