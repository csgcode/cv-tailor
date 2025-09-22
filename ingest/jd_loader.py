from pathlib import Path

try:
    import trafilatura
except Exception:
    trafilatura = None

try:
    from pdfminer.high_level import extract_text as pdf_extract_text
except Exception:
    pdf_extract_text = None

def read_text_from_file(path: str) -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(path)
    suf = p.suffix.lower()
    if suf == ".pdf":
        if not pdf_extract_text:
            raise RuntimeError("pdfminer.six not installed")
        return pdf_extract_text(path) or ""
    return p.read_text(encoding="utf-8", errors="ignore")

def read_text_from_url(url: str) -> str:
    if not trafilatura:
        raise RuntimeError("trafilatura not installed")
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        raise RuntimeError("failed to fetch url")
    return trafilatura.extract(downloaded, include_comments=False, include_tables=False) or ""
