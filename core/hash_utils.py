import hashlib


def url_hash(url: str) -> str:
    normalized = url.strip().lower().split("#")[0].rstrip("/")
    return hashlib.sha256(normalized.encode()).hexdigest()[:32]
