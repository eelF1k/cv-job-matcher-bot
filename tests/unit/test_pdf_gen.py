from services.pdf_gen import markdown_to_pdf_bytes


def test_pdf_does_not_raise_when_weasyprint_unavailable():
    """On Windows without GTK, PDF is skipped instead of crashing /improve."""
    result = markdown_to_pdf_bytes("# Test\n\nHello world")
    assert result is None or isinstance(result, bytes)
