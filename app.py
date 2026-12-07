"""Interfaz mínima:  python app.py   (Gradio)

El selector de rol simula la sesión autenticada. En producción el rol lo fijaría el backend a
partir del token del usuario (SSO), nunca un campo que el usuario pueda cambiar.
"""
import gradio as gr

import pipeline


def consultar(pregunta: str, rol: str):
    if not pregunta.strip():
        return "Escribe una pregunta.", ""
    r = pipeline.responder(pregunta, rol)
    if r["fuentes"]:
        fuentes = "\n".join(f"- {f['documento']}, pág. {f['pagina']} (versión {f['version']}, {f['estado']})"
                            for f in r["fuentes"])
    else:
        fuentes = "(sin fuentes)"
    return r["respuesta"], fuentes


with gr.Blocks(title="Consulta de documentos") as demo:
    gr.Markdown("## Consulta de documentos técnicos\nLas respuestas salen solo de los documentos a los que tu rol tiene acceso.")
    rol = gr.Radio(["general", "rrhh"], value="general", label="Rol de usuario (simulado)")
    pregunta = gr.Textbox(label="Pregunta", lines=2)
    boton = gr.Button("Consultar", variant="primary")
    respuesta = gr.Textbox(label="Respuesta", lines=5)
    fuentes = gr.Textbox(label="Fuentes", lines=3)
    boton.click(consultar, [pregunta, rol], [respuesta, fuentes])
    pregunta.submit(consultar, [pregunta, rol], [respuesta, fuentes])

if __name__ == "__main__":
    demo.launch()
