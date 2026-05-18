from services.ats import compute_ats_score
from services.jd_parser import JobDescription


def test_ats_score_with_keywords():
    jd = JobDescription(
        title="Python Developer",
        company="X",
        description="Python FastAPI PostgreSQL Docker required",
        url="https://x.com",
        keywords=["python", "fastapi", "postgresql"],
        required_skills=["Docker"],
    )
    cv = "# Dev\nPython FastAPI PostgreSQL experience"
    result = compute_ats_score(cv, jd)
    assert result.score >= 50
    assert "python" in result.found_keywords
