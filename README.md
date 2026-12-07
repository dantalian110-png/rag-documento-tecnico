# Prototipo RAG para documentos técnicos (caso AECO)

Preguntas en lenguaje natural sobre PDF, con respuesta basada en evidencia, fuente (documento y página),
control de permisos y capacidad de decir "no encontré información".

## Qué hace
- Responde preguntas en lenguaje natural sobre PDF técnicos: texto digital, tablas y páginas
  escaneadas (con OCR).
- Cada respuesta cita documento y página; las fuentes salen de los metadatos, no del texto del LLM.
- Filtra por rol **antes** de buscar: cada rol solo ve los documentos que tiene permitidos.
- No oculta las versiones obsoletas: las recupera y las marca, para avisar de contradicciones.
- Si no hay evidencia suficiente, responde "No encontré información…" sin llamar al LLM.
- Funciona sin clave ni costo (`LLM_PROVIDER=extractivo`) o con Gemini o Claude.

## Documentos reales (no incluidos en el repositorio)
Los 5 PDF del corpus de construcción son públicos, pero no se redistribuyen aquí.
`documentos/manifest_reales.json` guarda la URL, el tamaño y el SHA-256 de cada uno. Para bajarlos:
```
python descargar_documentos.py            # Windows: .\.venv\Scripts\python descargar_documentos.py
```
Los guarda en `documentos/reales/` y solo acepta un archivo si su SHA-256 coincide con el del
manifiesto; si el sitio cambió el documento, lo descarta y lo reporta.

| Documento | Fuente |
|---|---|
| Reglamento de Construcciones CDMX, reforma 08/05/2024 (obsoleto) | PAOT, paot.org.mx |
| Reglamento de Construcciones CDMX, reforma 04/10/2024 (vigente) | PAOT, paot.org.mx |
| Manual de Procedimientos de Obras Públicas, Zumpango | zumpango.gob.mx |
| Manual de Procedimientos de Obras Públicas, Tepetlixpa | tepetlixpa.gob.mx |
| Estrategia MIC (BIM) en México, SHCP | espejo de terceros, globalbim.org (ver abajo) |

**El Plan MIC no se baja solo:** su URL es de un espejo cuyo certificado TLS no es válido, y el
script no desactiva la verificación. Lo normal es que termine en `4/5 documentos` y salga con
código 1. Si consigues una copia, pásala con `python descargar_documentos.py --desde CARPETA`
(también verifica el hash). Sin ella, `evaluar.py` salta los escenarios que dependen de ese PDF;
no los cuenta como fallas.

## Guía rápida para quien no es técnico (Windows)

Lo mínimo para probarlo es: **instalar (pasos 1 a 5), descargar e indexar (paso 6), abrir la app (paso 7) y hacer
las 3 preguntas del paso 8**. No hace falta ninguna clave ni se paga nada.

**1. Instala Python 3.10 o más reciente** desde python.org. En la primera pantalla del instalador marca
la casilla **"Add python.exe to PATH"** y luego "Install Now".

**2. Instala Tesseract** (lee el texto de las páginas escaneadas) con el instalador de UB Mannheim
(github.com/UB-Mannheim/tesseract/wiki). En "Additional language data" marca **Spanish**. Al terminar,
agrega su carpeta (normalmente `C:\Program Files\Tesseract-OCR`) al PATH de Windows: busca "variables
de entorno" en el menú Inicio → "Variables de entorno…" → selecciona "Path" → "Editar" → "Nuevo" →
pega la ruta → "Aceptar" en todas las ventanas.

**3. Descarga el proyecto.** En la página del repositorio en GitHub: botón verde **"Code"** →
**"Download ZIP"**, y descomprímelo (clic derecho → "Extraer todo…"). Queda una carpeta
`rag-aeco-prototipo-main` (o `rag-aeco-prototipo` si lo clonas con `git clone`), la que contiene
`README.md`.

**4. Abre una terminal en esa carpeta**: entra a esa carpeta en el Explorador, clic derecho en
un espacio vacío → "Abrir en Terminal". Comprueba las instalaciones:
```
python --version
tesseract --list-langs
```
El primero debe mostrar `Python 3.10` o mayor; el segundo, una lista que incluya `spa`. Si acabas de
instalar algo, cierra la terminal y ábrela de nuevo antes de probar.

**5. Prepara el entorno e instala las dependencias.** Estos comandos funcionan igual en PowerShell y
en CMD, y no hace falta "activar" nada:
```
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
notepad .env
```
La instalación descarga bastante y puede tardar varios minutos. En el Bloc de notas que se abre,
agrega al final estas dos líneas y guarda:
```
LLM_PROVIDER=extractivo
CORPUS=real
```
`LLM_PROVIDER=extractivo` hace que funcione **sin clave y sin costo**: en vez de redactar una
respuesta, muestra el texto de los documentos donde encontró la información, con sus fuentes.
`CORPUS=real` elige los documentos reales de construcción.

**6. Descarga los documentos reales e indexa** (baja los PDF públicos, lee los PDF y arma el índice
de búsqueda):
```
.\.venv\Scripts\python descargar_documentos.py
.\.venv\Scripts\python indexar.py
```
El primer comando debe terminar en `4/5 documentos en …`: el Plan MIC no se puede bajar solo (ver
**Documentos reales**). Es normal y no afecta las preguntas del paso 8.
La primera línea de `indexar.py` debe decir `Corpus=real`. La primera vez necesita internet para descargar el modelo
de búsqueda (unos cientos de MB), y los PDF de construcción son largos: puede tardar varios minutos.
Al final debe decir `Índice listo: … fragmentos`.

**7. Abre la app:**
```
.\.venv\Scripts\python app.py
```
Cuando la terminal muestre una dirección como `http://127.0.0.1:7860`, ábrela en el navegador. Deja la
terminal abierta mientras usas la app; para cerrarla, presiona `Ctrl + C` en la terminal.

**8. Haz las preguntas de prueba** con el rol **general**: escribe la pregunta y presiona "Consultar".

| # | Pregunta | Qué debe pasar |
|---|---|---|
| 1 | ¿Qué altura mínima tiene un tapial fijo y cuándo se exige el de paso cubierto? (Art. 194) | Aparece **2.40**; entre las fuentes, `reglamento_construcciones_cdmx_2024-10-04.pdf`, pág. 117 o 118. |
| 2 | ¿Cuándo se permite vidrio espejo en fachada y qué se debe demostrar? (Art. 122) | Aparecen **20 m** (tamaño de la superficie) y **asoleamiento**; entre las fuentes, `reglamento_construcciones_cdmx_2024-10-04.pdf`, pág. 93. |
| 3 | ¿En cuánto tiempo se entrega la constancia de registro al padrón de contratistas? | Aparece **15 días hábiles**; entre las fuentes, `zumpango_manual_obras_publicas.pdf, pág. 119`. |

### Probar permisos por rol (documentos de ejemplo)

Esta ruta usa los documentos de ejemplo (viáticos y un tabulador salarial que solo puede ver RR. HH.):

1. Cierra la app (`Ctrl + C`), abre `notepad .env`, **borra la línea `CORPUS=real`** (deja
   `LLM_PROVIDER=extractivo`) y guarda.
2. Vuelve a indexar con `.\.venv\Scripts\python indexar.py`. La primera línea debe decir
   `Corpus=ficticio`.
3. Abre la app con `.\.venv\Scripts\python app.py` y haz estas preguntas, cambiando el rol:

| # | Rol | Pregunta | Qué debe pasar |
|---|---|---|---|
| 1 | general | ¿Cuál es el tope diario de transporte terrestre en los viajes? | Aparece **$35**; entre las fuentes, `Politica_Viaticos_2024.pdf, pág. 2`. |
| 2 | general | ¿Cuáles son las bandas salariales asignadas a cada puesto? | Responde "No encontré información suficiente en los documentos a los que tienes acceso.": el rol general no puede ver el tabulador. |
| 3 | rrhh | ¿Cuáles son las bandas salariales asignadas a cada puesto? | Aparece la tabla con las bandas (2,000 - 3,000, 4,500 - 6,500…); fuente `Tabulador_Salarial_2024.pdf, pág. 2`. |

Cada corpus guarda su propio índice: para volver a los documentos de construcción basta con agregar
otra vez `CORPUS=real` al `.env` y abrir la app; no hace falta volver a indexar.

**Comprobación automática (opcional):** `.\.venv\Scripts\python evaluar.py`, con
`LLM_PROVIDER=extractivo`:
- Con `CORPUS=real` y los 5 PDF reales, debe terminar en
  `Resultado: 4/8 escenarios correctos, 10 saltados`. Es lo esperado en este modo: #12 y #13 fallan por recuperación, y #17 y #18 solo pueden pasar con un LLM
  (ver **Resultados** y **Limitaciones**).
- Con los documentos de ejemplo (sin `CORPUS=real`) debe terminar en
  `Resultado: 10/10 escenarios correctos, 8 saltados`.

**Opcional: respuestas redactadas por un LLM (requiere clave y tiene costo).** En `.env`, escribe tu
clave después del `=` de `ANTHROPIC_API_KEY=` o de `GEMINI_API_KEY=`, y cambia la línea
`LLM_PROVIDER=extractivo` por `LLM_PROVIDER=claude` o `LLM_PROVIDER=gemini`, según la clave. Cierra la
app y ábrela de nuevo; no hace falta volver a indexar. Cada pregunta que encuentra evidencia hace una
llamada al proveedor.

**Si algo falla:**

| Síntoma | Qué hacer |
|---|---|
| `python` no se reconoce, o se abre la Microsoft Store | Python no quedó en el PATH: reinstálalo marcando "Add python.exe to PATH" y abre una terminal nueva. |
| `tesseract` no se reconoce, o `indexar.py` falla con "tesseract is not installed or it's not in your PATH" | Revisa el PATH del paso 2 y abre una terminal nueva. |
| `tesseract --list-langs` no muestra `spa` | Reinstala Tesseract marcando Spanish. Sin español funciona, pero lee peor el PDF escaneado. |
| Falla `pip install` | Revisa la conexión a internet y que `python --version` sea 3.10 o mayor; repite el comando. |
| La app muestra "Error" y la terminal dice `KeyError: 'GEMINI_API_KEY'` | Falta la línea `LLM_PROVIDER=extractivo` en `.env`, o está mal escrita. Corrígela, guarda, cierra la app y ábrela de nuevo. |
| `indexar.py` dice `Corpus=ficticio` cuando esperabas `Corpus=real` (o al revés) | Revisa la línea `CORPUS=real` en `.env` y que el archivo esté guardado. |
| Cambiaste `.env` y no pasa nada | Una variable con el mismo nombre definida en Windows tiene prioridad sobre `.env`; bórrala de las variables de entorno o usa la misma. |
| Aparece un aviso de "HF Hub" o "HF_TOKEN" | Es solo un aviso de la descarga del modelo; se puede ignorar. |
| El navegador no abre la página | La terminal con `app.py` debe seguir abierta; usa la dirección exacta que muestra. |

## Suposiciones (el caso no trae documentos)
- Se creó un mini corpus de prueba (`generar_corpus.py`): viáticos 2021 (obsoleta), viáticos 2024 (vigente,
  3 páginas), tabulador salarial (tabla, solo rol `rrhh`) y una página escaneada.
- Los permisos, la versión y el estado viven en `documentos/manifest.json`, no en el texto de los PDF.
- Opcionalmente, un corpus real de construcción (5 PDF públicos, no incluidos en el repositorio: se
  bajan a `documentos/reales/` con `descargar_documentos.py`): Reglamento de Construcciones CDMX
  08/05/2024 (obsoleto) y 04/10/2024 (vigente),
  manuales de obras públicas de Zumpango y Tepetlixpa, y el Plan MIC de la SHCP. Sus metadatos viven en
  `documentos/manifest_reales.json` y se evalúa en un índice aparte (`CORPUS=real`).
- No se sabe dónde guarda sus documentos el cliente (Drive, SharePoint, carpetas). La ingesta lee una carpeta local.

## Instalación
1. Python 3.10+ y **Tesseract** instalado en el sistema, con el idioma español (`spa`).
   - Linux: `sudo apt install tesseract-ocr tesseract-ocr-spa`
   - Windows: instalador de UB Mannheim; marcar "Spanish" y agregar Tesseract al PATH.
2. `pip install -r requirements.txt`
3. Copia `.env.example` a `.env` y coloca ahí tus llaves (`ANTHROPIC_API_KEY`, `GEMINI_API_KEY`);
   `config.py` las carga automáticamente con `load_dotenv()`. `.env` ya está en `.gitignore`.
   La clave es opcional: sin ella hay que poner `LLM_PROVIDER=extractivo`, porque el default (`gemini`)
   la exige y falla en la primera pregunta que llega al LLM.
4. Elige el proveedor de LLM con `LLM_PROVIDER`:
   - `gemini` (default) — usa `GEMINI_API_KEY`.
   - `claude` — usa `ANTHROPIC_API_KEY`.
   - `extractivo` — sin LLM, solo para probar el flujo (no genera una respuesta real). Con los
     embeddings normales (`EMBEDDINGS=st`), la primera ejecución necesita internet para descargar el
     modelo; solo `EMBEDDINGS=hash` evita esa descarga.

## Uso
```
python generar_corpus.py     # crea documentos/ (solo la primera vez)
python indexar.py            # ingesta + embeddings + ChromaDB
python evaluar.py            # corre el golden dataset (#1–#10 con el corpus ficticio)
python app.py                # interfaz en el navegador, con selector de rol
```
Opcional, corpus real (construcción). Primero baja los PDF (ver **Documentos reales**); `evaluar.py`
salta los escenarios cuyos PDF no estén en el índice.
```
python descargar_documentos.py           # baja los PDF reales a documentos/reales/ y verifica su SHA-256
CORPUS=real python indexar.py            # índice propio del corpus real (chroma_db_real/)
CORPUS=real python evaluar.py
```
Sin red ni API key (solo para probar el flujo, NO es una respuesta generada):
`EMBEDDINGS=hash LLM_PROVIDER=extractivo python indexar.py && ... python evaluar.py`

La sintaxis `VARIABLE=valor python …` de estos comandos es de bash. En Windows (PowerShell o CMD), pon
esas variables en el archivo `.env` (por ejemplo, `CORPUS=real`) y corre solo `python …`; ver la
**Guía rápida**.

## Cómo funciona
**Ingesta** (`ingest.py`): por página, texto digital directo o OCR si la página es escaneada (la confianza del
OCR se guarda por fragmento); las tablas se extraen completas con encabezados a Markdown; cada fragmento
guarda `documento, pagina, version, estado, rol_permitido, es_tabla, confianza_ocr`.

**Consulta** (`pipeline.py`): el rol lo fija el backend → búsqueda en ChromaDB con **pre-filtro de permisos**
(`rol_permitido $in roles_visibles`) → **umbral de similitud**: si el mejor fragmento no lo alcanza, responde
"no encontré información" **sin llamar al LLM** (en el corpus real el umbral no corta los negativos: ver
Limitaciones) → prompt con los fragmentos y su estado de vigencia → el LLM
responde solo con ese contexto → las **fuentes se arman desde los metadatos**, no desde el texto del LLM.
Cada consulta queda en `logs/consultas.jsonl` (qué se recuperó y para quién).

## Decisiones de diseño
- Filtro rígido solo por **permisos**. La vigencia NO se filtra: se recuperan versiones obsoletas y se marcan,
  para poder avisar de contradicciones y responder preguntas sobre el pasado.
- El umbral decide *si* se responde; el contexto incluye también los fragmentos casi tan parecidos como el
  mejor (`MARGEN_RELATIVO`), para no perder la otra versión de un mismo tema.
- Un rol desconocido no ve nada (falla cerrado).
- LLM intercambiable en un solo punto (`llm.py`): Gemini, Claude o el modo sin LLM.

## Resultados

Cada corpus se evalúa en su propio índice (`CORPUS=ficticio` → `chroma_db/`, `CORPUS=real` →
`chroma_db_real/`), con `EMBEDDINGS=st` y `TOP_K=8`. Con el LLM real se hizo una sola corrida por
corpus: 14 llamadas en total, sin reintentos.

**Corpus ficticio** (escenarios #1–#10):
- **10/10** sin LLM (`LLM_PROVIDER=extractivo`).
- **10/10** con el LLM real (`LLM_PROVIDER=claude`, 6 llamadas). #4, #5, #8 y #10 se cortan antes
  del LLM por falta de evidencia. Antes fallaba el escenario #9: Claude responde con Markdown
  (`ya **no está vigente**`) y los asteriscos rompían la comparación de `evaluar.py`. Se corrigió
  normalizando la respuesta (quitar `*` antes de comparar), no el contenido del LLM ni el criterio
  del escenario.

**Corpus real** (escenarios #11–#18, en adelante Q1–Q8):
- **6/8** con el LLM real (`LLM_PROVIDER=claude`, 8 llamadas). Pasan Q1, Q4, Q5, Q6, Q7 y Q8.
  Fallan dos, ambos por recuperación:
  - **Q2** (#12, Art. 42): el fragmento con "noventa días naturales" queda en el rango 12, fuera
    de `TOP_K=8`.
  - **Q3** (#13, Art. 139): "hospital" aparece en muchos artículos y la página que clasifica en
    grupos A1/A2 no entra en el contexto.
- **4/8** sin LLM (`LLM_PROVIDER=extractivo`): pasan Q1, Q4, Q5 y Q6. Q7 y Q8 no pueden pasar en
  este modo (ver Limitaciones).
- El LLM respondió con la frase exacta de rechazo en #12, #13, #17 y #18. En #17 y #18 era lo
  esperado; en #12 y #13, el contexto no traía el fragmento con la respuesta.

**Parámetros:**
- `UMBRAL=0.39`, calibrado en el corpus ficticio con 15 casos (10 del golden + 5 de validación
  extra): el hueco entre el negativo más alto y el positivo más bajo fue 0.3751–0.4020.
- `MARGEN_RELATIVO=0.65`, calibrado dentro de una ventana de ~0.066 (0.624–0.690) medida en los
  escenarios #2 y #3.

## Limitaciones conocidas / pendiente
- **El umbral hay que calibrarlo** con el modelo de embeddings real (`UMBRAL`); los valores por defecto son
  puntos de partida. El modo `hash` solo sirve para probar el flujo y no capta sinónimos. Ver también
  **Corpus real**, abajo.
- El OCR puede leer mal un número; por eso se guarda la confianza y la fuente permite verificar.
- Escala pequeña: ChromaDB local. Con decenas de miles de PDF, revisar el almacén y la ingesta asíncrona.
- La respuesta correcta del LLM (contradicciones, aviso de versión obsoleta) depende del prompt y debe
  verificarse con el LLM real; las pruebas offline no la cubren.
- **`MARGEN_RELATIVO` es frágil con pocos documentos**: la ventana válida medida fue de solo ~0.066
  (0.624–0.690); con más documentos del mismo tema puede volverse inviable. Solución a escala: un
  *reranker* (ej. cross-encoder) en vez de un corte relativo fijo.
- El PDF escaneado puede ganar como fragmento top por coincidencia de vocabulario en preguntas
  ambiguas (ej. "plazo para entregar comprobantes" recupera primero el procedimiento de comprobantes
  extraviados); en la prueba con LLM real, el modelo ignoró correctamente ese fragmento irrelevante,
  pero no hay garantía de que siempre lo haga.
- La calibración de `UMBRAL` y `MARGEN_RELATIVO` se hizo con una muestra pequeña (15 preguntas); hay
  que recalibrar con preguntas reales del cliente antes de producción.

**Corpus real:**
- Origen: los 5 PDF reales son públicos, pero no se incluyen en el repositorio. Sus fuentes (URL) y
  su SHA-256 están en `documentos/manifest_reales.json`. El Plan MIC se obtuvo de un espejo de
  terceros (ver su `nota` en el manifiesto). `python descargar_documentos.py` los baja a
  `documentos/reales/`; si se vuelve a correr, marca `[ya estaba]` cada PDF cuyo hash coincide y
  solo intenta bajar los que falten o no coincidan.
- **En el corpus real el umbral no separa negativos de positivos.** El hueco está invertido: el
  negativo más alto (0.692) supera al positivo más bajo (0.634). Las preguntas sin respuesta pasan el
  umbral y llegan al LLM, así que el rechazo depende de que el LLM responda con la frase exacta
  (lo hizo en #17 y #18, pero no hay garantía).
- En modo `extractivo`, #17 y #18 no pueden pasar: como el umbral no los corta, el modo sin LLM
  devuelve los fragmentos en vez de la frase de rechazo.
- **Dos fallos de recuperación:** Q3 (#13) pregunta por una palabra común ("hospital") que aparece en
  muchos artículos, y el fragmento correcto no gana; en Q2 (#12) la respuesta está en un párrafo de
  excepción dentro de un artículo largo, y su fragmento queda fuera del top-k. Remedio: un *reranker*
  (ej. cross-encoder) o fragmentar por párrafo en vez de por tamaño fijo.
- `TOP_K=8` sube ~60% los tokens de entrada frente a `TOP_K=5`, en el Reglamento.
- El Plan MIC (SHCP) no tiene URL oficial verificada: el manifiesto apunta a un espejo de terceros
  (`www.globalbim.org`) cuyo certificado TLS no es válido para ese host, y el script no desactiva la
  verificación, así que no puede bajarlo. Si consigues una copia, se agrega con
  `python descargar_documentos.py --desde CARPETA`, que también verifica el SHA-256. Los
  documentos que ya están con el hash correcto se saltan, así que la carpeta solo necesita los que
  falten.
- Solo las dos versiones del Reglamento se compararon artículo por artículo. El estado `vigente` de
  los demás documentos (manuales de Zumpango y Tepetlixpa, Plan MIC) se asume, tal como lo declara
  el manifiesto.
- Las 8 preguntas del corpus real se usaron tanto para diseñar (TOP_K, fragmentación) como para
  medir, así que el 6/8 es **indicativo**: hace falta un conjunto de prueba separado.
