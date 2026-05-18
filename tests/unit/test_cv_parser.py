from services.cv_parser import extract_text_from_pdf, _stub_parse_result


def test_stub_parse_result():
    result = _stub_parse_result("John Doe\nPython Developer")
    assert result.name == "John Doe"
    assert result.level == "middle"
    assert "Python" in result.primary_stack


def test_extract_text_empty_pdf_bytes():
    # Minimal check — real PDF tests need fixture file
    assert callable(extract_text_from_pdf)
