"""Configuración central. Todo lo que se puede cambiar sin tocar el código va en variables de entorno."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

BASE = Path(__file__).parent
DOCS_DIR = BASE / "documentos"
LOG_FILE = BASE / "logs" / "consultas.jsonl"

# --- Corpus: el ficticio y el real se indexan y evalúan por separado, cada uno en su propio índice ---
# "ficticio": documentos/manifest.json, PDF en documentos/            -> chroma_db/
# "real":     documentos/manifest_reales.json, PDF en documentos/reales/ (descargar_documentos.py) -> chroma_db_real/
_CORPUS = {
    "ficticio": (DOCS_DIR / "manifest.json", DOCS_DIR, BASE / "chroma_db"),
    "real": (DOCS_DIR / "manifest_reales.json", DOCS_DIR / "reales", BASE / "chroma_db_real"),
}
CORPUS = os.getenv("CORPUS", "ficticio")
if CORPUS not in _CORPUS:
    raise ValueError(f"CORPUS desconocido: {CORPUS!r} (valores válidos: {', '.join(_CORPUS)})")
MANIFEST, PDF_DIR, CHROMA_DIR = _CORPUS[CORPUS]

# --- Embeddings -------------------------------------------------------------
# "st"   = sentence-transformers multilingüe (el real; requiere descargar el modelo la primera vez)
# "hash" = vectores por hashing de palabras, sin descargas: SOLO para pruebas sin red.
EMBEDDINGS = os.getenv("EMBEDDINGS", "st")
ST_MODEL = os.getenv("ST_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")

# --- Umbral de similitud (coseno, 0..1). Depende del modelo: hay que CALIBRARLO. ---
_UMBRAL_DEFAULT = {"st": 0.39, "hash": 0.20}
UMBRAL = float(os.getenv("UMBRAL", _UMBRAL_DEFAULT[EMBEDDINGS]))
TOP_K = int(os.getenv("TOP_K", "8"))
# Un fragmento entra al contexto si su similitud >= MARGEN_RELATIVO * la del mejor fragmento.
MARGEN_RELATIVO = float(os.getenv("MARGEN_RELATIVO", "0.65"))

# --- LLM intercambiable: "gemini" | "claude" | "extractivo" (sin LLM, solo para pruebas) ---
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")  # verificar el nombre vigente
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5")

# --- Permisos: decide el BACKEND, nunca el cliente ni el texto de la pregunta ----------
# Qué valores de `rol_permitido` puede ver cada rol de usuario.
ROLES_VISIBLES = {
    "general": ["general"],
    "rrhh": ["general", "rrhh"],
}

# --- OCR --------------------------------------------------------------------
MIN_CHARS_TEXTO_DIGITAL = 30     # menos que esto por página => se manda a OCR
OCR_IDIOMA = os.getenv("OCR_IDIOMA", "spa+eng")  # si falta 'spa' se usa 'eng' automáticamente
CONFIANZA_OCR_ALERTA = 0.85

MSG_SIN_INFO = "No encontré información suficiente en los documentos a los que tienes acceso."
