"""Construcción del prompt y de las citas. Las FUENTES salen de los metadatos, no del texto del LLM."""
import re

import config
import llm

INSTRUCCIONES = f"""Eres un asistente que responde preguntas sobre documentos de la base de conocimiento.
Reglas:
1. Responde SOLO con la información del CONTEXTO. Si el CONTEXTO no contiene la respuesta, responde
   exactamente esta frase y nada más, sin citas: {config.MSG_SIN_INFO}
2. Cada fragmento trae su versión y su estado (vigente u obsoleto). Si hay datos distintos entre
   versiones, responde con la versión vigente y avisa que existe una versión anterior obsoleta
   (menciona su valor). Si la pregunta es sobre una versión antigua, responde con ella y aclara que
   ya no está vigente.
3. Si dos fragmentos igual de vigentes se contradicen, no elijas: muestra ambos e indica la contradicción.
4. Cita los fragmentos que usaste con su etiqueta, por ejemplo [C1]. No inventes etiquetas.
5. Responde en español, en pocas líneas."""


def _bloque(i: int, f: dict) -> str:
    m = f["meta"]
    return (f"[C{i}] documento={m['documento']} | pág={m['pagina']} | versión={m['version']} | "
            f"estado={m['estado']}\n{f['texto']}")


def construir_prompt(pregunta: str, fragmentos: list[dict]) -> str:
    contexto = "\n\n".join(_bloque(i, f) for i, f in enumerate(fragmentos, start=1))
    return f"{INSTRUCCIONES}\n\n### CONTEXTO\n{contexto}\n\n### PREGUNTA\n{pregunta}\n"


def _fuentes(fragmentos: list[dict], respuesta: str) -> list[dict]:
    """Fuentes verificables: solo etiquetas que existen entre los fragmentos recuperados."""
    citadas = {int(n) for n in re.findall(r"\[C(\d+)\]", respuesta)}
    validas = [i for i in sorted(citadas) if 1 <= i <= len(fragmentos)] or range(1, len(fragmentos) + 1)
    return [{"documento": fragmentos[i - 1]["meta"]["documento"],
             "pagina": fragmentos[i - 1]["meta"]["pagina"],
             "estado": fragmentos[i - 1]["meta"]["estado"],
             "version": fragmentos[i - 1]["meta"]["version"],
             "fragmento": fragmentos[i - 1]["id"]} for i in validas]


def responder(pregunta: str, fragmentos: list[dict]) -> dict:
    texto = llm.generar(construir_prompt(pregunta, fragmentos))
    limpio = re.sub(r"\s*\[C\d+\]", "", texto).strip()  # las etiquetas internas no se muestran
    if limpio.strip(" \"'«»") == config.MSG_SIN_INFO:
        # Rechazo del LLM: sin fuentes (si no, _fuentes() daría por citados todos los fragmentos).
        return {"respuesta": config.MSG_SIN_INFO, "fuentes": []}
    return {"respuesta": limpio, "fuentes": _fuentes(fragmentos, texto)}
