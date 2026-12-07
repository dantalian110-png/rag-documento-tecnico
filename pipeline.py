"""Flujo completo de consulta + registro de auditoría (qué recuperó el sistema, para quién)."""
import json
import time

import config
import generator
import retriever


def responder(pregunta: str, rol: str) -> dict:
    """`rol` lo debe fijar el backend a partir de la sesión autenticada, nunca el texto de la pregunta."""
    utiles, candidatos = retriever.recuperar(pregunta, rol)
    if not utiles:
        resultado = {"respuesta": config.MSG_SIN_INFO, "fuentes": [], "llamo_llm": False}
    else:
        resultado = {**generator.responder(pregunta, utiles), "llamo_llm": True}
    resultado["recuperados"] = [{"id": c["id"], "similitud": c["similitud"],
                                 "rol_permitido": c["meta"]["rol_permitido"],
                                 "paso_umbral": c["similitud"] >= config.UMBRAL} for c in candidatos]
    config.LOG_FILE.parent.mkdir(exist_ok=True)
    with open(config.LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "rol": rol, "pregunta": pregunta,
                            **resultado}, ensure_ascii=False) + "\n")
    return resultado
