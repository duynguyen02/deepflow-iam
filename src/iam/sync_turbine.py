"""Catalog synchronization from downstream engines such as deepflow-turbine."""

from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from iam.core.config import get_settings
from iam.core.contracts import utc_now
from iam.models import ResourceCatalogRecord


async def sync_turbine_lakes(
    session: AsyncSession,
    *,
    base_url: str | None = None,
    http_client: httpx.AsyncClient | None = None,
) -> int:
    """Fetch lakes from deepflow-turbine GET /api/v1/lakes and upsert into resource_catalog."""
    target_url = (base_url or get_settings().turbine_data_api_url).rstrip("/")
    lakes: list[dict[str, Any]] = []

    async def _fetch_all(client: httpx.AsyncClient) -> None:
        page = 1
        while True:
            resp = await client.get(
                "/api/v1/lakes",
                params={"page": page, "size": 100},
            )
            resp.raise_for_status()
            body = resp.json()
            batch = body.get("data", [])
            lakes.extend(batch)
            pages = int(body.get("pages", 0) or 0)
            if page >= pages or not batch:
                break
            page += 1

    if http_client is not None:
        await _fetch_all(http_client)
    else:
        async with httpx.AsyncClient(base_url=target_url, timeout=10.0) as client:
            await _fetch_all(client)

    now = utc_now()
    existing_rows = (
        await session.scalars(
            select(ResourceCatalogRecord).where(
                ResourceCatalogRecord.service == "turbine",
                ResourceCatalogRecord.resource_type == "lake",
            )
        )
    ).all()
    by_id = {row.resource_id: row for row in existing_rows}

    for lake in lakes:
        lake_id = str(lake["lake_id"])
        display_name = str(lake.get("name") or lake_id)
        meta = {
            "latitude": lake.get("latitude"),
            "longitude": lake.get("longitude"),
            "enabled": lake.get("enabled"),
            "timezone": lake.get("timezone"),
        }
        rec = by_id.get(lake_id)
        if rec is None:
            session.add(
                ResourceCatalogRecord(
                    service="turbine",
                    resource_type="lake",
                    resource_id=lake_id,
                    display_name=display_name,
                    metadata_json=meta,
                    synced_at=now,
                )
            )
        else:
            rec.display_name = display_name
            rec.metadata_json = meta
            rec.synced_at = now

    await session.commit()
    return len(lakes)
