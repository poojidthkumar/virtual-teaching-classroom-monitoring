"""Syllabus text extraction and unit/topic parsing (Module 1 integration, step 2).

Parsing rules come from Nandha's M1-N03/M1-N04 scripts
(nandha-kumar/m1-syllabus-approval/syllabus-upload-and-parser/):
a line starting with "UNIT I", "UNIT-2", "Unit 3:" starts a unit; the
text under it is split into topics on commas, semicolons, bullets and
new lines; "(9 Hrs)" style hour markers are removed.
"""
import io
import re

ALLOWED_EXTENSIONS = (".pdf", ".docx", ".txt")
MAX_TOPIC_CHARS = 200
MAX_UNIT_CHARS = 150

_ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}
_UNIT_LINE = re.compile(r"^\s*UNIT\s*[-:.]?\s*([IVX]+|\d+)\b\s*[:.\-–]?\s*(.*)$", re.IGNORECASE)
_HOURS = re.compile(r"[\(\[]\s*\d+\s*(?:hrs?|hours?|periods?)\s*[\)\]]", re.IGNORECASE)
_SPLIT = re.compile(r"[,;•\n]+|\s[-–]\s")


class SyllabusError(ValueError):
    """The file or text cannot be turned into units and topics."""


def extract_text(filename: str, data: bytes) -> str:
    """Return the plain text of a PDF, DOCX or TXT syllabus."""
    name = (filename or "").lower()
    if not name.endswith(ALLOWED_EXTENSIONS):
        raise SyllabusError("Only PDF, DOCX and TXT files are supported")
    try:
        if name.endswith(".pdf"):
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if name.endswith(".docx"):
            import docx

            document = docx.Document(io.BytesIO(data))
            return "\n".join(p.text for p in document.paragraphs)
        return data.decode("utf-8", errors="replace")
    except SyllabusError:
        raise
    except Exception as exc:  # corrupt or password-protected files
        raise SyllabusError("The file could not be read. Upload a valid PDF, DOCX or TXT file") from exc


def _unit_number(raw: str) -> int:
    raw = raw.strip().upper()
    return int(raw) if raw.isdigit() else _ROMAN.get(raw, 0)


def _topics(block: str) -> list[str]:
    cleaned = _HOURS.sub("", block)
    topics: list[str] = []
    seen: set[str] = set()
    for part in _SPLIT.split(cleaned):
        topic = " ".join(part.split()).strip(" .-:")
        key = topic.lower()
        if len(topic) > 2 and key not in seen:
            seen.add(key)
            topics.append(topic[:MAX_TOPIC_CHARS])
    return topics


def parse_units(text: str) -> list[dict]:
    """Split syllabus text into [{unit_number, unit_title, topics: [str]}]."""
    units: list[dict] = []
    current: dict | None = None
    buffer: list[str] = []

    def close():
        if current is not None:
            current["topics"] = _topics("\n".join(buffer))
            units.append(current)

    for line in text.splitlines():
        if not line.strip():
            continue
        match = _UNIT_LINE.match(line)
        if match:
            close()
            title = _HOURS.sub("", match.group(2)).strip(" .-:–") or f"Unit {match.group(1)}"
            current = {"unit_number": _unit_number(match.group(1)), "unit_title": title[:MAX_UNIT_CHARS]}
            buffer = []
        elif current is not None:
            buffer.append(line)
    close()

    units = [u for u in units if u["topics"]]
    if not units:
        raise SyllabusError('No units found. Each unit must start on its own line, for example "UNIT I: Introduction"')
    return units
