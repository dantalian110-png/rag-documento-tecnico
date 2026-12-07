"""Proveedor de LLM intercambiable: una sola función, generar(prompt) -> str."""
import os

import config


def generar(prompt: str) -> str:
    p = config.LLM_PROVIDER
    if p == "gemini":
        from google import genai
        cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        return cliente.models.generate_content(model=config.GEMINI_MODEL, contents=prompt).text
    if p == "claude":
        import anthropic
        r = anthropic.Anthropic().messages.create(
            model=config.CLAUDE_MODEL, max_tokens=800,
            messages=[{"role": "user", "content": prompt}])
        return r.content[0].text
    if p == "extractivo":
        return _extractivo(prompt)
    raise ValueError(f"LLM_PROVIDER desconocido: {p}")


def _extractivo(prompt: str) -> str:
    """Sustituto SIN LLM, solo para probar el pipeline sin red ni API key: devuelve el contexto
    recuperado, marcando los fragmentos obsoletos. NO es una respuesta generada."""
    bloques = prompt.split("### CONTEXTO")[1].split("### PREGUNTA")[0].strip().split("\n\n[")
    salida = []
    for b in bloques:
        b = b if b.startswith("[") else "[" + b
        cabecera, _, cuerpo = b.partition("\n")
        aviso = " (VERSIÓN OBSOLETA: ya no está vigente)" if "obsoleto" in cabecera else ""
        salida.append(f"{cuerpo.strip()}{aviso} {cabecera.split(']')[0]}]")
    return "\n".join(salida)
