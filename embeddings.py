"""Modelo de embeddings. La MISMA función se usa al indexar y al consultar."""
import hashlib
import re
import unicodedata

import numpy as np

import config

_modelo = None
_STOP = set("""de la el los las un una unos unas y o u en a al del por para con sin que se es son
su sus lo le les como mas me mi tu te nos si no ya ha han hay ser esta este esto estos estas
cual cuales cuanto cuanta debe deben puede pueden segun sobre entre desde hasta cada todo""".split())


def _tokens(texto):
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return [w for w in re.findall(r"[a-z0-9$]+", t) if w not in _STOP and len(w) > 1]


def _hash_vec(texto, dim=1024):
    v = np.zeros(dim, dtype=np.float32)
    for w in _tokens(texto):
        v[int(hashlib.md5(w.encode()).hexdigest(), 16) % dim] += 1.0
    v = np.sqrt(v)
    n = np.linalg.norm(v)
    return v / n if n else v


def embed(textos: list[str]) -> list[list[float]]:
    global _modelo
    if config.EMBEDDINGS == "hash":
        return [_hash_vec(t).tolist() for t in textos]
    if _modelo is None:
        from sentence_transformers import SentenceTransformer
        _modelo = SentenceTransformer(config.ST_MODEL)
    return _modelo.encode(textos, normalize_embeddings=True).tolist()
