import pytest

from services.llm import parse_json_response


def test_parse_json_plain():
    assert parse_json_response('{"name": "Test"}') == {"name": "Test"}


def test_parse_json_markdown_fence():
    raw = '```json\n{"role": "Dev"}\n```'
    assert parse_json_response(raw) == {"role": "Dev"}


@pytest.mark.asyncio
async def test_complete_json_no_key(monkeypatch):
    from core.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    get_settings.cache_clear()

    from services.llm import complete_json

    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        await complete_json("system", "user")

    get_settings.cache_clear()
