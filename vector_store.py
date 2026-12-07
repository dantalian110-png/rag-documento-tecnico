"""Base vectorial (ChromaDB). Único filtro rígido: PERMISOS. La vigencia NO se filtra:
las versiones obsoletas se recuperan y se marcan, para poder avisar y responder sobre el pasado."""
import chromadb

import config
from embeddings import embed

_NOMBRE = "documentos"


def _coleccion():
    cliente = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    # cosine: distancia = 1 - similitud
    return cliente.get_or_create_collection(_NOMBRE, metadata={"hnsw:space": "cosine"})


def reiniciar_indice(fragmentos: list[dict]) -> int:
    cliente = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    try:
        cliente.delete_collection(_NOMBRE)
    except Exception:
        pass
    col = cliente.get_or_create_collection(_NOMBRE, metadata={"hnsw:space": "cosine"})
    textos = [f["texto"] for f in fragmentos]
    col.add(ids=[f["id"] for f in fragmentos], documents=textos,
            embeddings=embed(textos), metadatas=[f["meta"] for f in fragmentos])
    return len(fragmentos)


def documentos_indexados() -> set[str]:
    """Nombres de los documentos presentes en el índice (no en disco: un índice viejo manda)."""
    return {m["documento"] for m in _coleccion().get(include=["metadatas"])["metadatas"]}


def buscar(pregunta: str, rol: str, k: int = config.TOP_K) -> list[dict]:
    """Búsqueda con pre-filtro de permisos. Un rol desconocido no ve nada (falla cerrado)."""
    roles_visibles = config.ROLES_VISIBLES.get(rol, [])
    if not roles_visibles:
        return []
    r = _coleccion().query(
        query_embeddings=embed([pregunta]), n_results=k,
        where={"rol_permitido": {"$in": roles_visibles}},
    )
    return [{"id": i, "texto": d, "meta": m, "similitud": round(1 - dist, 4)}
            for i, d, m, dist in zip(r["ids"][0], r["documents"][0], r["metadatas"][0], r["distances"][0])]
