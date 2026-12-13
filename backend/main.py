import os
import re
import uuid
from pathlib import Path
from typing import Optional

import firebase_admin
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from firebase_admin import credentials, firestore

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(BASE_DIR / ".env")

app = FastAPI(title="Biblioteca Digital API", version="1.0.0")

origins = [
    x.strip()
    for x in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173"
    ).split(",")
    if x.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


def firestore_client():
    if not firebase_admin._apps:
        cred_path = os.getenv(
            "GOOGLE_APPLICATION_CREDENTIALS",
            "firebase-service-account.json"
        )
        cred_path = Path(cred_path)
        if not cred_path.is_absolute():
            cred_path = BASE_DIR / cred_path

        if not cred_path.exists():
            raise RuntimeError(f"Chave Firebase não encontrada: {cred_path}")

        cred = credentials.Certificate(str(cred_path))
        firebase_admin.initialize_app(cred)

    return firestore.client()


def serialize(doc):
    data = doc.to_dict() or {}
    data["id"] = doc.id
    return data


def parse_year(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def require_admin(token: Optional[str]):
    expected = os.getenv("ADMIN_TOKEN", "")
    if not expected or not token or token != expected:
        raise HTTPException(status_code=401, detail="Token administrativo inválido.")


def safe_filename(filename: str) -> str:
    clean_name = Path(filename).name
    if not re.fullmatch(r"[0-9a-fA-F-]+\.pdf", clean_name):
        raise HTTPException(status_code=400, detail="Nome de arquivo inválido.")
    return clean_name


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Biblioteca Digital API"}


@app.get("/api/works")
def list_works():
    try:
        db = firestore_client()
        docs = list(db.collection("trabalhos").stream())
        if not docs:
            docs = list(db.collection("trabalho").stream())
        works = [serialize(doc) for doc in docs]
        works.sort(key=lambda item: parse_year(item.get("ano", 0)), reverse=True)
        return works
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Falha ao consultar o Firestore: {exc}")


@app.get("/api/works/{work_id}")
def read_work(work_id: str):
    try:
        db = firestore_client()
        doc = db.collection("trabalhos").document(work_id).get()
        if not doc.exists:
            doc = db.collection("trabalho").document(work_id).get()
        if not doc.exists:
            raise HTTPException(status_code=404, detail="Trabalho não encontrado.")
        return serialize(doc)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Falha ao consultar o Firestore: {exc}")


@app.post("/api/works")
async def create_work(
    titulo: str = Form(...),
    autor: str = Form(...),
    orientador: str = Form(...),
    coordenadores: str = Form(""),
    ano: int = Form(...),
    arquivo: Optional[UploadFile] = File(None),
    x_admin_token: Optional[str] = Header(None),
):
    require_admin(x_admin_token)
    if ano < 1900 or ano > 2100:
        raise HTTPException(status_code=400, detail="Informe um ano válido.")

    saved_file_path: Optional[Path] = None
    try:
        db = firestore_client()
        file_url = ""
        file_path = ""

        if arquivo and arquivo.filename:
            if arquivo.content_type != "application/pdf" and not arquivo.filename.lower().endswith(".pdf"):
                raise HTTPException(status_code=400, detail="Envie um arquivo PDF.")

            content = await arquivo.read()
            if len(content) > 25 * 1024 * 1024:
                raise HTTPException(status_code=400, detail="O PDF deve ter no máximo 25 MB.")

            stored_name = f"{uuid.uuid4()}.pdf"
            saved_file_path = UPLOAD_DIR / stored_name
            saved_file_path.write_bytes(content)

            base_url = os.getenv("PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
            file_path = f"uploads/{stored_name}"
            file_url = f"{base_url}/api/files/{stored_name}"

        payload = {
            "titulo": titulo.strip(),
            "autor": autor.strip(),
            "orientador": orientador.strip(),
            "coordenadores": coordenadores.strip(),
            "ano": ano,
            "arquivo_url": file_url,
            "arquivo_path": file_path,
        }
        ref = db.collection("trabalhos").document()
        ref.set(payload)
        return {"id": ref.id, **payload}
    except HTTPException:
        if saved_file_path and saved_file_path.exists():
            saved_file_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        if saved_file_path and saved_file_path.exists():
            saved_file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=503, detail=f"Não foi possível salvar o trabalho: {exc}")


@app.get("/api/files/{filename}")
def view_file(filename: str):
    clean_name = safe_filename(filename)
    file_path = UPLOAD_DIR / clean_name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{clean_name}"'},
    )


@app.get("/api/files/{filename}/download")
def download_file(filename: str):
    clean_name = safe_filename(filename)
    file_path = UPLOAD_DIR / clean_name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=clean_name,
    )


@app.delete("/api/works/{work_id}", status_code=204)
def delete_work(work_id: str, x_admin_token: Optional[str] = Header(None)):
    require_admin(x_admin_token)
    try:
        db = firestore_client()
        ref = db.collection("trabalhos").document(work_id)
        doc = ref.get()
        if not doc.exists:
            ref = db.collection("trabalho").document(work_id)
            doc = ref.get()
        if not doc.exists:
            raise HTTPException(status_code=404, detail="Trabalho não encontrado.")

        data = doc.to_dict() or {}
        rel_path = data.get("arquivo_path", "")
        if rel_path:
            candidate = (BASE_DIR / rel_path).resolve()
            if candidate.parent == UPLOAD_DIR.resolve() and candidate.exists():
                candidate.unlink(missing_ok=True)

        ref.delete()
        return None
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Não foi possível excluir o trabalho: {exc}")