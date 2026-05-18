from db.models import CV, Job
from services.match import _heuristic_match


def test_heuristic_match_python_stack():
    cv = CV(
        user_id=1,
        primary_stack=["Python", "FastAPI"],
        role="Python Developer",
    )
    job = Job(
        id=1,
        site="djinni",
        url_hash="x",
        url="https://x.com",
        title="Senior Python Engineer",
        description="FastAPI PostgreSQL Docker",
    )
    result = _heuristic_match(cv, job)
    assert result.score >= 50
    assert "python" in result.matched
