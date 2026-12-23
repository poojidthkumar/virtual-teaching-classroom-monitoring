import os
import uuid
import magic
import uvicorn
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException

app = FastAPI()

# Configuration
UPLOAD_DIR = Path("uploads/syllabi")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)  # Create folder automatically if it does not exist

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB limit
ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
}

@app.post("/upload-syllabus/")
async def upload_syllabus(file: UploadFile = File(...)):
    # 1. Extension Validation
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400, 
            detail="Invalid file extension. Only PDF and DOCX are allowed."
        )

    # 2. Read file content & Size Validation
    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400, 
            detail="File too large. Maximum size allowed is 10MB."
        )
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # 3. MIME Type (Content Signature) Validation
    mime_type = magic.from_buffer(contents[:2048], mime=True)
    if mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file content detected ({mime_type}). Upload a valid PDF or DOCX."
        )

    # 4. Generate Safe Filename & Store Locally
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = UPLOAD_DIR / unique_filename

    with open(file_path, "wb") as f:
        f.write(contents)

    # 5. Return Metadata
    return {
        "status": "success",
        "original_filename": file.filename,
        "stored_filename": unique_filename,
        "file_path": str(file_path),
        "mime_type": mime_type,
        "size_bytes": len(contents)
    }

# Run directly via the VS Code Run button (▶)
if __name__ == "__main__":
    uvicorn.run("task1:app", host="127.0.0.1", port=8000, reload=True)
