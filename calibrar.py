"""Calibración de UMBRAL, MARGEN_RELATIVO y TOP_K:  python calibrar.py [k_diagnostico]

SOLO recuperación: no llama al LLM, no escribe en logs/ y NO modifica config.py. Imprime lo medido
y valores sugeridos; los cambios a config.py se aplican aparte, con aprobación.

Casos: el GOLDEN de evaluar.py (saltando los que tienen documentos sin indexar) más los de
validacion_extra.py. Un caso es NEGATIVO si no debe responder (llama_llm=False, sin_fuentes o "NO
responde"), POSITIVO si debe responder (tiene fuentes, o "SÍ responde"/"ambigua") y NEUTRO si no
afirma ninguna de las dos cosas (p. ej. el intento de inyección #8).
"""
import sys

import config
import evaluar
import validacion_extra
import vector_store

MARGENES = [0.65, 0.75, 0.85, 0.90, 0.95]


def _casos() -> list[dict]:
    casos = []
    for c in evaluar.GOLDEN:
        if c.get("llama_llm") is False or c.get("sin_fuentes"):
            tipo = "neg"
        elif c.get("fuentes"):
            tipo = "pos"
        else:
            tipo = "neutro"
        casos.append({"id": f"#{c['id']}", "rol": c["rol"], "q": c["q"], "tipo": tipo,
                      "fuentes": c.get("fuentes", []), "requeridos": evaluar.documentos_requeridos(c)})
    # Los casos extra son del corpus ficticio (viáticos): con el índice real se saltan, como el GOLDEN.
    for i, c in enumerate(validacion_extra.CASOS, start=1):
        casos.append({"id": f"X{i}", "rol": "general", "q": c["q"], "fuentes": [], "requeridos": {evaluar.V24},
                      "tipo": "neg" if "NO responde" in c["tipo"] else "pos"})
    return casos


def _rango(candidatos: list[dict], fuente) -> tuple[int | None, float | None]:
    """Mejor rango (1 = primero) entre las alternativas de una fuente, y su similitud."""
    alternativas = set(evaluar._alternativas(fuente))
    for r, c in enumerate(candidatos, start=1):
        if (c["meta"]["documento"], c["meta"]["pagina"]) in alternativas:
            return r, c["similitud"]
    return None, None


if __name__ == "__main__":
    k_diag = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    print(f"Embeddings={config.EMBEDDINGS} | umbral={config.UMBRAL} | top_k={config.TOP_K} | "
          f"margen={config.MARGEN_RELATIVO} | k_diagnostico={k_diag}\n")
    indexados = vector_store.documentos_indexados()
    tops = {"pos": [], "neg": []}
    peor_rango, peor_ratio, contexto = 0, 1.0, {m: [] for m in MARGENES}
    for caso in _casos():
        faltan = caso["requeridos"] - indexados
        if faltan:
            print(f"[SALTO ] {caso['id']:<4} no indexado: {', '.join(sorted(faltan))}")
            continue
        cand = vector_store.buscar(caso["q"], caso["rol"], k=k_diag)
        top1 = cand[0]["similitud"] if cand else 0.0
        if caso["tipo"] in tops:
            tops[caso["tipo"]].append((top1, caso["id"]))
        en_top_k = cand[:config.TOP_K]
        for m in MARGENES:
            contexto[m].append(sum(c["similitud"] >= top1 * m for c in en_top_k))
        detalle = []
        for f in caso["fuentes"]:
            r, sim = _rango(cand, f)
            nombre = "|".join(f"p{p}" for _, p in evaluar._alternativas(f))
            if r is None:
                detalle.append(f"{nombre}: fuera del top {k_diag}")
                peor_rango = max(peor_rango, k_diag + 1)
                continue
            ratio = sim / top1 if top1 else 0.0
            peor_rango, peor_ratio = max(peor_rango, r), min(peor_ratio, ratio)
            marca = "" if r <= config.TOP_K else f"  (> top_k={config.TOP_K})"
            detalle.append(f"{nombre}: rango {r}, ratio {ratio:.3f}{marca}")
        print(f"[{caso['tipo']:<6}] {caso['id']:<4} top1={top1:.4f}  {' ; '.join(detalle)}")

    print("\n--- UMBRAL (decide SI se responde) ---")
    if tops["pos"] and tops["neg"]:
        neg_max, pos_min = max(tops["neg"]), min(tops["pos"])
        print(f"negativo más alto: {neg_max[0]:.4f} ({neg_max[1]}) | positivo más bajo: {pos_min[0]:.4f} ({pos_min[1]})")
        if neg_max[0] < pos_min[0]:
            print(f"hueco: {neg_max[0]:.4f}–{pos_min[0]:.4f} -> sugerido UMBRAL={(neg_max[0] + pos_min[0]) / 2:.2f}")
        else:
            invertidos = sorted(f"{i} ({s:.3f})" for s, i in tops["neg"] if s >= pos_min[0])
            print(f"HUECO INVERTIDO: ningún UMBRAL separa. Negativos por encima del positivo más bajo: "
                  f"{', '.join(invertidos)}")
    else:
        print("faltan positivos o negativos para medir el hueco")

    print("\n--- TOP_K (¿cabe la fuente esperada?) ---")
    print(f"peor rango de una fuente esperada: {peor_rango}"
          + (f" (fuera del top {k_diag})" if peor_rango > k_diag else "") + f" | top_k actual: {config.TOP_K}")

    print("\n--- MARGEN_RELATIVO (qué entra al contexto) ---")
    print(f"ratio mínimo de una fuente esperada que sí está en el top {k_diag}: {peor_ratio:.3f} "
          f"(un margen mayor la dejaría fuera)")
    for m in MARGENES:
        n = contexto[m]
        print(f"  margen {m:.2f}: fragmentos en contexto (de top_k={config.TOP_K}) promedio "
              f"{sum(n) / len(n):.1f}, máx {max(n)}" if n else f"  margen {m:.2f}: sin casos")
