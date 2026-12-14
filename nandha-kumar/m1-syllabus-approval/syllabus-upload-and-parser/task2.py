import re
import json
from pathlib import Path
from pypdf import PdfReader
from docx import Document


# 1. PDF file-la irundhu text extract panra function
def extract_text_from_pdf(file_path: Path) -> str:
    reader = PdfReader(str(file_path))
    full_text = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            full_text.append(text)
    return "\n".join(full_text)


# 2. DOCX (Word) file-la irundhu text matrum tables extract panra function
def extract_text_from_docx(file_path: Path) -> str:
    doc = Document(str(file_path))
    full_text = [para.text for para in doc.paragraphs if para.text.strip()]

    # Syllabus tables irundha adhula irukura text-aiyum edukkum
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(
                cell.text.strip() for cell in row.cells if cell.text.strip()
            )
            if row_text:
                full_text.append(row_text)

    return "\n".join(full_text)


# 3. Extract panna text-ah Unit-wise (Unit 1, Unit I, UNIT – 5, Module 1) pirikura function
def parse_units(raw_text: str) -> dict:
    unit_pattern = re.compile(
        r"(?i)(?:^|\n)\s*(?:UNIT|MODULE)\s*[-–—:]?\s*([IVX1-9]+)\b[:\-–—\s]*(.*)"
    )

    matches = list(unit_pattern.finditer(raw_text))

    if not matches:
        return {
            "total_units_found": 0,
            "units": {},
            "raw_text_preview": raw_text[:500]
        }

    units = {}
    for i, match in enumerate(matches):
        unit_num = match.group(1).upper()
        unit_title = match.group(2).strip()

        start_idx = match.end()
        end_idx = matches[i + 1].start() if i + 1 < len(matches) else len(raw_text)

        content = raw_text[start_idx:end_idx].strip()
        cleaned_content = re.sub(r"\n{3,}", "\n\n", content)

        units[f"Unit {unit_num}"] = {
            "title": unit_title if unit_title else f"Unit {unit_num}",
            "content": cleaned_content
        }

    return {
        "total_units_found": len(units),
        "units": units
    }


# 4. Main Parser Function
def parse_syllabus(file_path_str: str) -> dict:
    file_path = Path(file_path_str)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = file_path.suffix.lower()
    
    if ext == ".pdf":
        raw_text = extract_text_from_pdf(file_path)
    elif ext == ".docx":
        raw_text = extract_text_from_docx(file_path)
    else:
        raise ValueError("Unsupported file format. Only .pdf and .docx are supported.")

    parsed_data = parse_units(raw_text)
    parsed_data["file_name"] = file_path.name
    return parsed_data


# 5. Direct Run Test Block
if __name__ == "__main__":
    upload_folder = Path("uploads/syllabi")
    files = list(upload_folder.glob("*.*")) if upload_folder.exists() else []

    if files:
        sample_file = files[0]
        print(f"Parsing file: {sample_file}\n" + "-" * 40)
        result = parse_syllabus(str(sample_file))
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print("uploads/syllabi folder-la entha file-um illa!")