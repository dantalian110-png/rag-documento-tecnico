"""Verifica los PDF reales del corpus contra su SHA-256 y baja los que falten:  python descargar_documentos.py

Lee url, bytes y sha256 de documentos/manifest_reales.json y guarda en documentos/reales/. Un archivo
solo se acepta si su SHA-256 coincide con el del manifiesto: si el sitio cambió el documento, se
descarta y se reporta (hay que revisar el manifiesto, no forzar). Un intento por archivo, sin reintentos.

  --desde CARPETA   copia desde una carpeta local (verificando el hash) en vez de descargar
  --forzar          vuelve a bajar aunque el archivo ya exista con el hash correcto

Sale con código 1 si algún documento quedó sin bajar; evaluar.py y calibrar.py saltan sus escenarios.
"""
import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

DOCS = Path(__file__).parent / "documentos"
MANIFEST = DOCS / "manifest_reales.json"
DESTINO = DOCS / "reales"
TIMEOUT = 60  # segundos por archivo


def _sha256(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def _obtener(nombre: str, meta: dict, desde: Path | None) -> bytes:
    if desde:
        return (desde / nombre).read_bytes()
    pedido = urllib.request.Request(meta["url"], headers={"User-Agent": "Mozilla/5.0 (rag-aeco-prototipo)"})
    with urllib.request.urlopen(pedido, timeout=TIMEOUT) as r:
        return r.read()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--desde", type=Path, help="carpeta local con los PDF (en vez de descargarlos)")
    p.add_argument("--forzar", action="store_true", help="volver a bajar aunque ya estén correctos")
    args = p.parse_args()

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    DESTINO.mkdir(parents=True, exist_ok=True)
    fallidos = []
    for nombre, meta in manifest.items():
        ruta = DESTINO / nombre
        valido = ruta.exists() and _sha256(ruta.read_bytes()) == meta["sha256"]
        if valido and not args.forzar:
            print(f"[ya estaba] {nombre}")
            continue
        try:
            datos = _obtener(nombre, meta, args.desde)
            error = "" if _sha256(datos) == meta["sha256"] else \
                f"{len(datos)} bytes (esperados {meta['bytes']}), SHA-256 distinto; descartado"
        except Exception as e:  # red caída, 404, timeout o archivo local ausente: se reporta, no se reintenta
            error = str(e)
        if error:
            # Con --forzar, si el intento nuevo falla, la copia anterior correcta se queda y no cuenta como faltante.
            print(f"[FALLO    ] {nombre}: {error}" + ("  (se conserva la copia anterior, correcta)" if valido else ""))
            if not valido:
                fallidos.append(nombre)
            continue
        parcial = ruta.with_name(ruta.name + ".part")  # nunca queda un PDF a medias con el nombre final
        parcial.write_bytes(datos)
        parcial.replace(ruta)
        aviso = "" if meta.get("url_verificada", True) or args.desde else "  (URL sin verificar: ver 'nota')"
        print(f"[ok       ] {nombre}{aviso}")

    print(f"\n{len(manifest) - len(fallidos)}/{len(manifest)} documentos en {DESTINO}")
    if fallidos:
        print("Faltan: " + ", ".join(fallidos) + "  -> sus escenarios se saltarán en evaluar.py")
    return 1 if fallidos else 0


if __name__ == "__main__":
    sys.exit(main())
