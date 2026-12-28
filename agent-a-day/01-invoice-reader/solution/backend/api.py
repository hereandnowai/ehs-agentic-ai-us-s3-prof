"""FastAPI backend for the Invoice Assistant chat."""

import json
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse

import agent

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://localhost:\d+",  # the UI on any local port
    allow_methods=["*"],
    allow_headers=["*"],
)


# Turn model/API failures into a message a learner can act on.
def explain(e: Exception) -> str:
    text = str(e)
    if "401" in text:
        return "OpenRouter rejected the API key (401). Check OPENROUTER_API_KEY in backend/.env, or create a new key at openrouter.ai/keys, then restart the backend."
    if "402" in text:
        return "The OpenRouter account is out of credit (402). Add credit at openrouter.ai/credits."
    if "404" in text and "model" in text.lower():
        return "OpenRouter doesn't know this model. Check MODEL in backend/.env."
    return f"The agent stopped with an error: {text[:300]}"


# The class's sample invoices, for the "Attach sample invoices" button.
@app.get("/samples")
def samples() -> list[dict]:
    return agent.samples()


# A small picture of the first page, so the browser can show PDFs and HEIC photos too.
@app.get("/preview/{filename}")
def preview(filename: str) -> Response:
    if not agent.find_file(filename):
        raise HTTPException(404, "No such file")
    return Response(agent.preview(filename), media_type="image/jpeg")


# One chat message, with optional attachments (uploaded files and/or sample file names).
# Streams one JSON object per line: call, result, reply, done (or error).
@app.post("/chat")
async def chat(thread_id: str = Form(...), message: str = Form(""), samples: list[str] = Form([]),
               files: list[UploadFile] = []) -> StreamingResponse:
    attachments = []
    for f in files:
        name = Path(f.filename).name
        data = await f.read()
        if name.lower().endswith(".xlsx"):
            agent.OUT.mkdir(parents=True, exist_ok=True)
            agent.wb_path(name).write_bytes(data)
        elif Path(name).suffix.lower() in agent.INVOICE_TYPES:
            agent.INBOX.mkdir(parents=True, exist_ok=True)
            (agent.INBOX / name).write_bytes(data)
        else:
            raise HTTPException(400, f"{name}: I can read PDF, PNG, JPG, JPEG and HEIC invoices, and .xlsx spreadsheets.")
        attachments.append(name)
    for name in samples:
        if name == "AP_Invoice_Log.xlsx":
            attachments.append(agent.attach_spreadsheet(agent.DATA / name))
        elif agent.find_file(name):
            attachments.append(Path(name).name)

    def events():
        try:
            for ev in agent.chat(thread_id, message, attachments):
                yield json.dumps(ev) + "\n"
        except Exception as e:
            yield json.dumps({"type": "error", "text": explain(e)}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")


# Current contents of a spreadsheet plus the review list.
@app.get("/sheet/{workbook}")
def sheet(workbook: str) -> dict:
    return {**agent.sheet(workbook), "review": agent.review_list()}


# Download the spreadsheet.
@app.get("/download/{workbook}")
def download(workbook: str) -> FileResponse:
    path = agent.wb_path(workbook)
    if not path.exists():
        raise HTTPException(404, "No such spreadsheet")
    return FileResponse(path, filename=path.name)


# Clear every spreadsheet and attachment.
@app.post("/reset")
def reset() -> dict:
    agent.reset()
    return {"ok": True}
