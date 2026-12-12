
import os
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Optional

import firebase_admin
from firebase_admin import credentials, firestore, storage
from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Localização da pasta backend
BASE_DIR = Path(__file__).resolve().parent

# Carrega o arquivo .env que está dentro de backend
load_dotenv(BASE_DIR / ".env")

app = FastAPI(title="Biblioteca Digital API", version="1.0.0")

origins = [
    x.strip()
    for x in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173"
    ).split(",")
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


def firebase_clients():
    if not firebase_admin._apps:
        cred_path = os.getenv(
            "GOOGLE_APPLICATION_CREDENTIALS",
            "firebase-service-account.json"
        )

        cred_path = Path(cred_path)

        if not cred_path.is_absolute():
            cred_path = BASE_DIR / cred_path

        if not cred_path.exists():
            raise RuntimeError(
                f"Chave Firebase não encontrada: {cred_path}"
            )

        cred = credentials.Certificate(str(cred_path))

        firebase_admin.initialize_app(
            cred,
            {
                "storageBucket": os.getenv(
                    "FIREBASE_STORAGE_BUCKET",
                    "biblioteca-digital-fce93.firebasestorage.app"
                )
            }
        )

    return firestore.client(), storage.bucket()

def serialize(doc):
    data = doc.to_dict() or {}
    data["id"] = doc.id
    return data

def require_admin(token: Optional[str]):
    expected = os.getenv("ADMIN_TOKEN", "")
    if not expected or not token or token != expected:
        raise HTTPException(status_code=401, detail="Token administrativo inválido.")

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Biblioteca Digital API"}

@app.get("/api/works")
def list_works():
    try:
        db, _ = firebase_clients()
        docs = db.collection("trabalhos").stream()
        works = [serialize(doc) for doc in docs]
        works.sort(key=lambda item: int(item.get("ano", 0)), reverse=True)
        return works
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Falha ao consultar o Firestore: {exc}")

@app.get("/api/works/{work_id}")
def read_work(work_id: str):
    try:
        db, _ = firebase_clients()
        doc = db.collection("trabalhos").document(work_id).get()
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
    try:
        db, bucket = firebase_clients()
        file_url = ""
        file_path = ""
        if arquivo and arquivo.filename:
            if arquivo.content_type != "application/pdf" and not arquivo.filename.lower().endswith(".pdf"):
                raise HTTPException(status_code=400, detail="Envie um arquivo PDF.")
            content = await arquivo.read()
            if len(content) > 25 * 1024 * 1024:
                raise HTTPException(status_code=400, detail="O PDF deve ter no máximo 25 MB.")
            file_path = f"trabalhos/{uuid.uuid4()}.pdf"
            blob = bucket.blob(file_path)
            blob.upload_from_string(content, content_type="application/pdf")
            # URL assinada de longa duração para leitura pública do documento.
            file_url = blob.generate_signed_url(expiration=timedelta(days=3650), method="GET")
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
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Não foi possível salvar o trabalho: {exc}")

@app.delete("/api/works/{work_id}", status_code=204)
def delete_work(work_id: str, x_admin_token: Optional[str] = Header(None)):
    require_admin(x_admin_token)
    try:
        db, bucket = firebase_clients()
        ref = db.collection("trabalhos").document(work_id)
        doc = ref.get()
        if not doc.exists:
            raise HTTPException(status_code=404, detail="Trabalho não encontrado.")
        data = doc.to_dict() or {}
        if data.get("arquivo_path"):
            try:
                bucket.blob(data["arquivo_path"]).delete()
            except Exception:
                pass
        ref.delete()
        return None
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Não foi possível excluir o trabalho: {exc}")
