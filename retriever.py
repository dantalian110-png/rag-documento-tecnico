"""Recuperación + umbral. Si nada supera el umbral, el sistema responde 'no sé' SIN llamar al LLM."""
import config
import vector_store


def recuperar(pregunta: str, rol: str) -> tuple[list[dict], list[dict]]:
    """Devuelve (fragmentos que pasan el umbral, todos los candidatos con su similitud)."""
    candidatos = vector_store.buscar(pregunta, rol)
    if not candidatos or candidatos[0]["similitud"] < config.UMBRAL:
        return [], candidatos  # el mejor resultado ya no alcanza: no hay evidencia suficiente
    # El umbral decide SI se responde. El contexto incluye también los fragmentos casi tan
    # parecidos como el mejor (así la versión anterior de un mismo tema no se pierde por décimas).
    corte = candidatos[0]["similitud"] * config.MARGEN_RELATIVO
    return [c for c in candidatos if c["similitud"] >= corte], candidatos
