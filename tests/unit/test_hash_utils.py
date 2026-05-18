from core.hash_utils import url_hash


def test_url_hash_stable():
    a = url_hash("https://djinni.co/jobs/123/")
    b = url_hash("https://djinni.co/jobs/123")
    assert a == b


def test_url_hash_differs():
    assert url_hash("https://a.com/1") != url_hash("https://a.com/2")
