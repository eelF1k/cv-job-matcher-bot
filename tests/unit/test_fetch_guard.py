from services.fetch_guard import blocked_site_message, is_blocked_page


def test_detects_djinni_ip_block():
    text = (
        "Your IP address, 5.58.29.49, has been blocked. "
        "Please contact us at magic@djinni.co."
    )
    assert is_blocked_page(text)
    assert "Djinni" in blocked_site_message("https://djinni.co/jobs/1/")


def test_normal_job_not_blocked():
    text = "Middle Python Developer\n\nWe need Python and WebRTC experience."
    assert not is_blocked_page(text)
