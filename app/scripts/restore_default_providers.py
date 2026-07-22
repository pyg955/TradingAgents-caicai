#!/usr/bin/env python3
"""恢复默认大模型供应商，同时保留现有供应商的完整配置。"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.core.database import get_mongo_db, init_db
from app.scripts.init_providers import init_providers


async def restore_default_providers() -> None:
    await init_db()
    providers_collection = get_mongo_db().llm_providers

    existing_providers = await providers_collection.find({}).to_list(length=None)
    print(f"已备份 {len(existing_providers)} 个现有供应商")

    await init_providers()

    for provider in existing_providers:
        provider.pop("_id", None)
        await providers_collection.replace_one(
            {"name": provider["name"]}, provider, upsert=True
        )

    providers = await providers_collection.find({}, {"name": 1}).to_list(length=None)
    provider_names = sorted(provider["name"] for provider in providers)
    print(f"恢复完成，共 {len(provider_names)} 个供应商：{', '.join(provider_names)}")


if __name__ == "__main__":
    asyncio.run(restore_default_providers())
