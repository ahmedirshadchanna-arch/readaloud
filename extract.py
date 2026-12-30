"""Get readable paragraphs out of text, Markdown, Word and PDF files."""
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

TYPES = {".txt", ".md", ".docx", ".pdf"}
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_XML = 50_000_000  # bytes, to refuse "zip bombs"


class ExtractError(Exception):
    pass


def _paragraphs(text):
    """Blank lines separate paragraphs; single line breaks are just wrapping."""
    return [" ".join(block.split()) for block in re.split(r"\n\s*\n", text) if block.strip()]


def from_markdown(text):
    text = re.sub(r"^(```|~~~).*?^\1[^\n]*$", "", text, flags=re.MULTILINE | re.DOTALL)  # code blocks
    text = re.sub(r"<!--.*?-->|<[^>\n]+>", "", text, flags=re.DOTALL)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)  # image: its description
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # link: its words
    text = re.sub(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", "", text, flags=re.MULTILINE)  # table rule
    text = re.sub(r"^\s*(?:#{1,6}|>|[-*+]|\d+[.)])\s+(.*)$", "\n\\1\n", text, flags=re.MULTILINE)
    text = text.replace("|", ", ")
    return re.sub(r"(\*\*|__|\*|`|~~)", "", text)


def from_docx(path):
    try:
        with zipfile.ZipFile(path) as archive:
            info = archive.getinfo("word/document.xml")
            if info.file_size > MAX_XML:
                raise ExtractError("This Word file is too large.")
            root = ElementTree.fromstring(archive.read(info))
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError):
        raise ExtractError(f"{path.name} is not a readable Word (.docx) file.") from None
    paragraphs = []
    for paragraph in root.iter(f"{WORD}p"):
        parts = []
        for node in paragraph.iter():
            if node.tag == f"{WORD}t":
                parts.append(node.text or "")
            elif node.tag in (f"{WORD}tab", f"{WORD}br"):
                parts.append(" ")
        text = " ".join("".join(parts).split())
        if text:
            paragraphs.append(text)
    return paragraphs


def from_pdf(path, warn):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ExtractError("Reading PDF files needs pypdf. Run:  pip install pypdf") from None
    try:
        pages = [page.extract_text() or "" for page in PdfReader(path).pages]
    except Exception as error:
        raise ExtractError(f"Could not read {path.name}: {error}") from None
    empty = [str(number) for number, page in enumerate(pages, 1) if not page.strip()]
    if empty:
        warn(f"No text found on page(s) {', '.join(empty)}. Scanned pages need OCR first and will not be read.")
    return _paragraphs(re.sub(r"(?<=\w)-\n(?=[a-z])", "", "\n\n".join(pages)))


def read(path, warn=print):
    path = Path(path)
    kind = path.suffix.lower()
    if kind not in TYPES:
        raise ExtractError(f"Only {', '.join(sorted(TYPES))} files are supported.")
    if not path.is_file():
        raise ExtractError(f"No such file: {path}")
    if kind == ".docx":
        return from_docx(path)
    if kind == ".pdf":
        return from_pdf(path, warn)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise ExtractError(f"Could not read {path.name} as UTF-8 text: {error}") from None
    return _paragraphs(from_markdown(text) if kind == ".md" else text)
