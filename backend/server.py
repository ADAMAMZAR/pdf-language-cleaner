"""
FastAPI backend for the PPTX language stripper.

Run with:
    uvicorn backend.server:app --reload

The API serves two endpoints:
    GET  /api/languages  -> list of supported languages
    POST /api/process    -> upload a .pptx + language code, get back the
                             cleaned .pptx as a file download
"""

import io
import os
import tempfile

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from core import LANGUAGES, process_presentation

app = FastAPI(title="Strike / Out API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/languages")
def list_languages():
    return {code: info["name"] for code, info in LANGUAGES.items()}


@app.post("/api/process")
async def process(file: UploadFile = File(...), language: str = Form(...)):
    if not file.filename.lower().endswith(".pptx"):
        raise HTTPException(status_code=400, detail="Only .pptx files are supported.")

    if language not in LANGUAGES:
        raise HTTPException(status_code=400, detail="Unknown language selected.")

    base, ext = os.path.splitext(file.filename)

    with tempfile.TemporaryDirectory() as tmp_dir:
        input_path = os.path.join(tmp_dir, file.filename)
        output_path = os.path.join(tmp_dir, f"{base}_cleaned{ext}")

        with open(input_path, "wb") as f:
            f.write(await file.read())

        try:
            process_presentation(input_path, output_path, language)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Failed to process file: {exc}")

        with open(output_path, "rb") as f:
            output_bytes = io.BytesIO(f.read())

    headers = {"Content-Disposition": f'attachment; filename="{base}_cleaned{ext}"'}
    return StreamingResponse(
        output_bytes,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers=headers,
    )
