from datetime import datetime, timezone

from db.models import CV, Job
from services.cv_improver import _fallback_cv_markdown, GapAnalysis
from services.jd_parser import JobDescription, _html_to_job_text


def test_fallback_cv_has_title_and_skills():
    cv = CV(user_id=1, name="Vlad", role="Python Dev", primary_stack=["python", "webrtc"])
    jd = JobDescription(
        title="Backend Developer",
        company="Acme",
        description="Python WebRTC",
        url="https://example.com",
    )
    gap = GapAnalysis(matched=["python"], missing=["webrtc"], transferable=[])
    md = _fallback_cv_markdown(cv, jd, gap)
    assert "Backend Developer" in md
    assert "python" in md
    assert "webrtc" in md


def test_djinni_html_extractor():
    html = """
    <html><body>
    <h1>Middle Python Dev</h1>
    <motion.div class="job-post__description">
    <p>About the role. Python required.</p>
    </motion.div>
    </body></html>
    """
    text = _html_to_job_text(html, "https://djinni.co/jobs/1-test/")
    assert "Middle Python Dev" in text
    assert "Python required" in text
    assert "Всі вакансії" not in text
