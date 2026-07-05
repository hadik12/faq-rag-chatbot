import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import ingestion
from rag import KnowledgeBase, QuotaExhaustedError, make_client

ROOT = Path(__file__).resolve().parent.parent
KB_DIR = ROOT / "knowledge_base"
WIDGET_DIR = ROOT / "widget"

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv(ROOT / ".env")
    client = make_client()
    kb = KnowledgeBase(client, persist_dir=str(ROOT / "chroma_db"))
    if kb.count() == 0 and KB_DIR.is_dir():
        chunks = ingestion.chunk_paths(sorted(KB_DIR.iterdir()))
        added = kb.ingest(chunks)
        print(f"[startup] ingested {added} chunks from {KB_DIR.name}/")
    else:
        print(f"[startup] knowledge base ready ({kb.count()} chunks)")
    state["kb"] = kb
    yield
    state.clear()


app = FastAPI(title="FAQ RAG Chatbot", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


class ChatRequest(BaseModel):
    question: str


@app.get("/health")
def health() -> dict:
    kb = state.get("kb")
    return {"status": "ok", "chunks": kb.count() if kb else 0}


@app.post("/chat")
def chat(req: ChatRequest):
    question = req.question.strip()
    if not question:
        return JSONResponse(status_code=400, content={"error": "empty question"})
    try:
        return state["kb"].answer(question)
    except QuotaExhaustedError as err:
        return JSONResponse(status_code=503, content={"error": str(err)})
    except Exception as err:
        return JSONResponse(status_code=500, content={"error": str(err)})


@app.post("/ingest")
async def ingest(files: list[UploadFile] = File(...)):
    saved: list[Path] = []
    with tempfile.TemporaryDirectory() as tmp:
        for f in files:
            suffix = Path(f.filename).suffix.lower()
            if suffix not in ingestion.SUPPORTED_SUFFIXES:
                continue
            dest = Path(tmp) / Path(f.filename).name
            dest.write_bytes(await f.read())
            saved.append(dest)
        chunks = ingestion.chunk_paths(saved)
        added = state["kb"].ingest(chunks)
    return {"files": len(saved), "chunks_added": added, "total_chunks": state["kb"].count()}


if WIDGET_DIR.is_dir():
    app.mount("/widget", StaticFiles(directory=str(WIDGET_DIR)), name="widget")


@app.get("/")
def demo():
    demo_file = WIDGET_DIR / "demo.html"
    if demo_file.is_file():
        return FileResponse(demo_file)
    return JSONResponse({"message": "FAQ RAG Chatbot backend. POST /chat to ask."})
