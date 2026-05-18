from db.models import UserSettings
from parsers.base import ParsedJob
from services.job_filters import get_filter_rejection_reason, job_passes_filters


def _job(
    title: str,
    company: str | None = None,
    description: str | None = None,
    salary_min: int | None = None,
) -> ParsedJob:
    return ParsedJob(
        site="test",
        url="https://example.com/1",
        url_hash="abc",
        title=title,
        company=company,
        description=description,
        salary_min=salary_min,
    )


def test_stop_words_filter():
    settings = UserSettings(user_id=1, stop_words=["Java"], roles=[])
    assert get_filter_rejection_reason(_job("Java Developer"), settings) == "stop_word"
    assert job_passes_filters(_job("Python Developer"), settings)
    assert job_passes_filters(_job("Javascript Developer"), settings)


def test_roles_require_specific_keyword():
    settings = UserSettings(user_id=1, roles=["Python Developer"], stop_words=[])
    assert job_passes_filters(_job("Senior Python Engineer"), settings)
    assert get_filter_rejection_reason(_job("Junior WordPress Developer"), settings) == "role"
    assert job_passes_filters(
        _job("Backend", description="We need strong Python skills"),
        settings,
    )


def test_lang_ua_requires_cyrillic():
    settings = UserSettings(user_id=1, roles=[], stop_words=[], lang_filter="ua")
    assert get_filter_rejection_reason(_job("Affiliate manager"), settings) == "lang_ua"
    assert job_passes_filters(_job("Python розробник"), settings)


def test_only_with_salary():
    settings = UserSettings(user_id=1, roles=[], stop_words=[], only_with_salary=True)
    assert get_filter_rejection_reason(_job("Python Dev"), settings) == "no_salary"
    assert job_passes_filters(_job("Python Dev", salary_min=1000), settings)
