from services.analytics import _extract_skill_tokens, format_stats_message
from services.analytics import UserStats


def test_extract_skills():
    tokens = _extract_skill_tokens("Senior Python Developer FastAPI PostgreSQL")
    assert "python" in tokens
    assert "fastapi" in tokens


def test_format_stats():
    msg = format_stats_message(
        UserStats(
            jobs_week=10,
            jobs_month=50,
            jobs_by_site={"djinni": 30, "dou": 20},
            avg_match=72.5,
            matches_count=15,
            saved_count=3,
            cv_versions=2,
            alerts_week=5,
            salary_min=2000,
            salary_max=5000,
            salary_median=3500,
            salary_samples=12,
        )
    )
    assert "72.5" in msg
    assert "Djinni" in msg or "djinni" in msg
