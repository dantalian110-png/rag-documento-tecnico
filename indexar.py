"""Corre la ingesta y reconstruye el índice vectorial del corpus elegido:  CORPUS=ficticio|real python indexar.py

Cada corpus tiene su propio índice (config.CHROMA_DIR): reindexar uno no toca el otro."""
import sys

import config
import ingest
import vector_store

if __name__ == "__main__":
    print(f"Corpus={config.CORPUS} | manifiesto={config.MANIFEST.name} | índice={config.CHROMA_DIR.name}")
    fragmentos = ingest.ingestar_carpeta()
    if not fragmentos:
        print("Ningún PDF del manifiesto está disponible: el índice NO se modifica.")
        sys.exit(1)
    n = vector_store.reiniciar_indice(fragmentos)
    print(f"Índice listo: {n} fragmentos")
