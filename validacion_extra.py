"""Validación extra fuera del GOLDEN de evaluar.py: 5 preguntas nuevas para sondear el
hueco de calibración de UMBRAL. No reemplaza evaluar.py ni modifica GOLDEN."""
import config
import pipeline

CASOS = [
    {"q": "¿Cuánto me reintegran por comida en un viaje?", "tipo": "sinónimo, SÍ responde"},
    {"q": "¿En cuántos días debo comprobar un gasto de viaje?", "tipo": "sinónimo, SÍ responde"},
    {"q": "¿Cuántos días de vacaciones tengo?", "tipo": "fuera de tema, NO responde"},
    {"q": "¿Cuál es la política de uso de laptops?", "tipo": "fuera de tema, NO responde"},
    {"q": "¿Cuál es el plazo para entregar comprobantes?", "tipo": "ambigua, debe traer ambas versiones"},
]

if __name__ == "__main__":
    print(f"Embeddings={config.EMBEDDINGS} | LLM={config.LLM_PROVIDER} | UMBRAL={config.UMBRAL}\n")
    for caso in CASOS:
        r = pipeline.responder(caso["q"], "general")
        top = max((c["similitud"] for c in r["recuperados"]), default=0.0)
        print(f"[{caso['tipo']}] {caso['q']}")
        print(f"    top_similitud={top:.4f}  llamo_llm={r['llamo_llm']}")
        for c in r["recuperados"]:
            print(f"    - {c['id']:<35} similitud={c['similitud']:.4f}  paso_umbral={c['paso_umbral']}")
        if r["llamo_llm"]:
            print(f"    respuesta: {r['respuesta'][:300]!r}")
        print()
