import os
import json
import uuid
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


try:
    from task4_json_builder import parse_text_to_hierarchy
except ImportError:
    
    import re
    def parse_text_to_hierarchy(raw_text: str, subject_name: str = "Unknown Subject") -> dict:
        unit_pattern = re.compile(r'(?i)UNIT\s*[-:]?\s*([IVX\d]+)\s*[:.-]?\s*(.+)')
        lines = raw_text.strip().split('\n')
        units = []
        current_unit = None
        for line in lines:
            line = line.strip()
            if not line:
                continue
            match = unit_pattern.match(line)
            if match:
                if current_unit:
                    units.append(current_unit)
                current_unit = {"unit_id": match.group(1), "unit_title": match.group(2), "topics": []}
            elif current_unit:
                topics = [t.strip(" .-:") for t in re.split(r'[,;•]+', line) if len(t.strip()) > 2]
                current_unit["topics"].extend(topics)
        if current_unit:
            units.append(current_unit)
        return {"subject": subject_name, "total_units": len(units), "units": units}

app = FastAPI(title="NEXUS Syllabus Parsing API", version="1.0")


STORAGE_DIR = os.path.join("uploads", "extracted_units")
os.makedirs(STORAGE_DIR, exist_ok=True)


class ParseRequest(BaseModel):
    subject_name: str
    file_path: str | None = None
    raw_text: str | None = None

@app.post("/api/syllabus/parse")
def trigger_syllabus_parsing(request: ParseRequest):
    """
 
    """
    text_to_process = ""

  
    if request.file_path:
        if not os.path.exists(request.file_path):
            raise HTTPException(status_code=404, detail=f"File not found: {request.file_path}")
        
        ext = os.path.splitext(request.file_path)[1].lower()
        if ext == ".txt":
            with open(request.file_path, "r", encoding="utf-8") as f:
                text_to_process = f.read()
        elif ext == ".pdf":
            try:
                import pypdf
                reader = pypdf.PdfReader(request.file_path)
                text_to_process = "\n".join([page.extract_text() or "" for page in reader.pages])
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"PDF extraction failed: {str(e)}")
        elif ext == ".docx":
            try:
                import docx
                doc = docx.Document(request.file_path)
                text_to_process = "\n".join([p.text for p in doc.paragraphs])
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"DOCX extraction failed: {str(e)}")
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Use .pdf, .docx, or .txt")

    elif request.raw_text:
        text_to_process = request.raw_text
    else:
        raise HTTPException(status_code=400, detail="Either 'file_path' or 'raw_text' must be provided.")

    if not text_to_process.strip():
        raise HTTPException(status_code=422, detail="Extracted text is empty.")

    structured_syllabus = parse_text_to_hierarchy(
        raw_text=text_to_process,
        subject_name=request.subject_name
    )

    syllabus_id = f"SYL-{uuid.uuid4().hex[:8].upper()}"
    structured_syllabus["syllabus_id"] = syllabus_id
    structured_syllabus["status"] = "PARSED_DRAFT"
    structured_syllabus["created_at"] = datetime.now().isoformat()

    output_file = os.path.join(STORAGE_DIR, f"{syllabus_id}.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(structured_syllabus, f, indent=4, ensure_ascii=False)

    return {
        "message": "Syllabus parsed and extracted units stored successfully.",
        "syllabus_id": syllabus_id,
        "stored_path": output_file,
        "data": structured_syllabus
    }

@app.get("/api/syllabus/{syllabus_id}")
def get_extracted_units(syllabus_id: str):
   
    file_path = os.path.join(STORAGE_DIR, f"{syllabus_id}.json")
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Syllabus ID not found.")
    
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


