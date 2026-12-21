"""Syllabus parser (Module 1 integration, step 2)."""
import io

import pytest

from app.services.syllabus_parser import SyllabusError, extract_text, parse_units

OS_SYLLABUS = """
UNIT I: INTRODUCTION TO OPERATING SYSTEMS (9 Hrs)
Concept of Operating Systems, Generations of Operating systems, Types of Operating Systems; OS Services
UNIT-II Process Management (10 Hrs)
Processes: Definition, Process states, Process Control Block (PCB), Context switching
Unit 3: Memory
Paging, Segmentation, Paging
"""


def test_units_and_topics():
    units = parse_units(OS_SYLLABUS)
    assert [u["unit_number"] for u in units] == [1, 2, 3]
    assert units[0]["unit_title"] == "INTRODUCTION TO OPERATING SYSTEMS"
    assert units[0]["topics"] == [
        "Concept of Operating Systems", "Generations of Operating systems",
        "Types of Operating Systems", "OS Services",
    ]
    assert "Process Control Block (PCB)" in units[1]["topics"]
    assert units[2]["topics"] == ["Paging", "Segmentation"]   # duplicate removed


def test_text_without_units_is_rejected():
    with pytest.raises(SyllabusError, match="No units found"):
        parse_units("Just a list of topics, nothing else")


def test_extract_txt_and_docx():
    assert "UNIT I" in extract_text("os.txt", OS_SYLLABUS.encode())
    import docx
    document = docx.Document()
    for line in OS_SYLLABUS.strip().splitlines():
        document.add_paragraph(line)
    buf = io.BytesIO()
    document.save(buf)
    assert len(parse_units(extract_text("os.docx", buf.getvalue()))) == 3


def test_unsupported_and_broken_files():
    with pytest.raises(SyllabusError, match="Only PDF, DOCX and TXT"):
        extract_text("photo.jpg", b"...")
    with pytest.raises(SyllabusError, match="could not be read"):
        extract_text("broken.pdf", b"not a pdf")
