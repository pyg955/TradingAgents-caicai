import asyncio
from unittest.mock import AsyncMock

from app.models.config import SystemConfig
from app.services.config_service import ConfigService


class _ConfigCollection:
    async def find_one(self, *args, **kwargs):
        return {
            "config_name": "test",
            "config_type": "system",
            "system_settings": {"quick_analysis_model": "test-model"},
        }


class _Database:
    system_configs = _ConfigCollection()


def test_get_system_config_does_not_write_unicode_to_stdout(monkeypatch):
    service = ConfigService()
    service._get_db = AsyncMock(return_value=_Database())

    def fail_on_stdout(*args, **kwargs):
        raise UnicodeEncodeError("gbk", "📊", 0, 1, "illegal multibyte sequence")

    monkeypatch.setattr("builtins.print", fail_on_stdout)

    config = asyncio.run(service.get_system_config())

    assert isinstance(config, SystemConfig)
    assert config.system_settings["quick_analysis_model"] == "test-model"
