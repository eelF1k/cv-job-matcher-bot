"""PDF generation from Markdown (optional weasyprint)."""

from __future__ import annotations

import re

import structlog

logger = structlog.get_logger()


def markdown_to_pdf_bytes(markdown: str) -> bytes | None:
    try:
        from weasyprint import HTML
    except (ImportError, OSError) as exc:
        logger.debug("weasyprint_unavailable", error=str(exc))
        return None

    try:
        html = _markdown_to_simple_html(markdown)
        return HTML(string=html).write_pdf()
    except Exception as exc:
        logger.warning("pdf_generation_failed", error=str(exc))
        return None


def _markdown_to_simple_html(md: str) -> str:
    lines = []
    for line in md.splitlines():
        if line.startswith("## "):
            lines.append(f"<h2>{_esc(line[3:])}</h2>")
        elif line.startswith("# "):
            lines.append(f"<h1>{_esc(line[2:])}</h1>")
        elif line.startswith("- "):
            lines.append(f"<li>{_esc(line[2:])}</li>")
        elif line.strip():
            lines.append(f"<p>{_esc(line)}</p>")
    body = "\n".join(lines)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
    <style>body{{font-family:sans-serif;max-width:800px;margin:2em;line-height:1.5}}
    h1{{font-size:1.4em}} h2{{font-size:1.1em;margin-top:1.2em}}</style></head>
    <body>{body}</body></html>"""


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
