# Datacool

[Français](README.md) · [English](README.en.md) · **Español** · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Português](README.pt.md)

Datacool te permite trabajar con una IA externa (ChatGPT, Claude, Mistral…) sobre documentos confidenciales sin entregarle los nombres, datos de contacto, números e importes que contienen.

Funciona en tu equipo o en tu servidor. Sustituye cada dato sensible por un token y guarda la correspondencia cifrada de tu lado. Cuando llega la respuesta de la IA, vuelve a poner los valores reales en lugar de los tokens.

```
Antes        Reunión del 12 de marzo con Claire Moreau (Nova Industrie), IBAN FR76 3000 6000 0112 3456 7890 189.
Enviado      Reunión del 12 de marzo con [[PER_3F9A1C2B]] ([[ORG_81D04E77]]), IBAN [[REF_C02B5A19]].
Respuesta    [[PER_3F9A1C2B]] debe aprobar la adenda antes de fin de mes.
Restaurado   Claire Moreau debe aprobar la adenda antes de fin de mes.
```

Los tokens se mantienen iguales de un documento a otro dentro de un proyecto, así que la IA puede seguir quién hace qué sin saber quién es.

> La seudonimización reversible no es anonimización. Datacool reduce lo que sale de tu entorno; no garantiza el cumplimiento del RGPD y no lo detecta todo (consulta [Limitaciones](#limitaciones)).

## Dos productos

| | Para qué | Dónde | Empezar |
|---|---|---|---|
| **Datacool Studio** | Documentos: PDF, Word, hojas de cálculo, escaneos. Los añades, revisas la lista de referencias, exportas la versión protegida y después restauras la respuesta. | En tu Mac o en tu servidor | [Instalar en local (Mac)](#instalar-en-local-mac) |
| **Datacool para Chrome** | Conversaciones en Claude, ChatGPT y Gemini. Cada mensaje se revisa en un panel lateral antes de salir, y la respuesta aparece ahí con los nombres reales. | En tu navegador | [`extension/README.es.md`](extension/README.es.md) · [Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) |

Ambos usan el mismo formato de token y las mismas reglas de detección. El motor de la extensión, **Datacool Lite** ([`lite/`](lite/README.md)), es una biblioteca TypeScript sin dependencias que otras aplicaciones pueden integrar.

El resto de este documento trata de Studio; la extensión tiene su propio [README](extension/README.es.md). Las interfaces de ambos productos están disponibles en francés, inglés, español, alemán, italiano y portugués, según el idioma del navegador.

## Cómo funciona (Studio)

1. Importación de PDF (de texto o escaneado), DOCX, TXT, Markdown, imágenes, CSV, XLSX y JSON. El formato se reconoce por el contenido del archivo, sea cual sea su extensión, y cada archivo se cifra en cuanto llega.
2. Detección, mediante varios motores que se complementan: reglas y validadores (IBAN, SIREN, correos electrónicos, números de teléfono…), el modelo GLiNER ejecutado en local para nombres de personas y organizaciones, un diccionario propio del proyecto y, por último, la propagación de los valores ya conocidos.
3. Construcción de la lista de referencias: cada persona, organización o número se convierte en una entidad con un token único. Se proponen variantes probables ("C. Moreau", "Moreau" a secas) para vincularlas, y tú decides.
4. Exportación controlada. Una segunda pasada vuelve a leer cada archivo seudonimizado y retiene el que todavía contenga un valor sospechoso. Si el motor de detección no está disponible, no sale nada.
5. Restauración: pegas la respuesta de la IA y los tokens del proyecto se sustituyen por los valores reales, en local. Los tokens desconocidos o alterados se señalan.

Para las hojas de cálculo, unas reglas por columna eligen la transformación: token, valor ficticio, rango de importe, desplazamiento de fecha, eliminación o conservación tal cual.

Todo pasa por una API HTTP (`/api/v1`). La interfaz web es solo uno de sus clientes, así que otra aplicación puede llamar a Datacool como servicio privado.

## Stack

| Capa | Elección |
|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy 2, SQLite, migraciones Alembic |
| Detección | GLiNER `gliner_multi-v2.1` (local, sin conexión), reglas y validadores propios |
| OCR | Apple Vision en Mac, Tesseract en un contenedor |
| Cifrado | AES-256-GCM (biblioteca `cryptography`), una clave por proyecto, protegida por una clave maestra guardada en el llavero de macOS o en un archivo secreto |
| Interfaz | React, Vite, Tailwind, servida por la API en el mismo puerto |
| Herramientas | uv (Python), npm (interfaz), pytest |
| Despliegue en servidor | Docker, Caddy (HTTPS) |

Ninguna llamada a un LLM externo, ninguna telemetría, ninguna fuente tipográfica ni script cargado desde Internet.

## Instalar en local (Mac)

Requisitos: un Mac con Apple Silicon y 8 GB de memoria, [uv](https://docs.astral.sh/uv/) y Node.js.

```bash
brew install uv node
```

```bash
scripts/install-mac.sh
```

```bash
scripts/start-mac.sh
```

La instalación descarga Python 3.12, las dependencias y el modelo GLiNER (unos 1,2 GB). Después, Datacool funciona sin Internet.

Abre http://127.0.0.1:8765. La documentación interactiva de la API está en http://127.0.0.1:8765/api/v1/docs. Datacool solo escucha en 127.0.0.1.

El modelo GLiNER (unos 2,6 GB en memoria) se carga solo en la primera detección y se descarga tras 15 minutos sin uso; la siguiente detección espera entonces unos 10 s.

En el primer arranque se crea una clave maestra en el llavero de macOS (servicio `fr.datacool.app`). **Sin ella, los proyectos no se pueden leer.** Los datos se guardan en `~/Library/Application Support/Datacool/`.

Detalles y resolución de problemas: [`docs/INSTALL_MAC.md`](docs/INSTALL_MAC.md). Instalación en servidor (Linux, Docker): [`docs/INSTALL_SERVER.md`](docs/INSTALL_SERVER.md). Estas guías están en francés.

### Pruébalo con el corpus ficticio

El repositorio contiene un conjunto de documentos inventados (la empresa Nova Industrie: contrato, actas de reunión, exportación de CRM, contrato de arrendamiento escaneado…) con trampas deliberadas, descritas en `demo/nova/TRAPS.md`.

```bash
cd backend && uv run datacool demo load ../demo/nova
```

Después abre el proyecto en la interfaz, lanza el procesamiento, revisa la lista de referencias y exporta.

### Desarrollar

```bash
cd backend && uv sync --group demo --extra ner
```

```bash
cd backend && DATACOOL_MODE=mac uv run --extra ner datacool serve
```

Para trabajar en la interfaz con recarga en caliente, ejecuta Vite en una segunda terminal (http://127.0.0.1:5173; se accede a la API a través del proxy de Vite). El servidor debe entonces aceptar ese origen: añade `DATACOOL_ALLOWED_ORIGINS='["http://127.0.0.1:5173"]'` al comando anterior.

```bash
cd frontend && npm ci && npm run dev
```

Pruebas (sin acceso a la red saliente):

```bash
cd backend && uv run pytest
```

`uv run datacool --help` muestra el resto: copias de seguridad, rotación de claves, cuentas de servicio, modelos, mediciones de rendimiento.

## Limitaciones

- La detección es imperfecta: en nuestros conjuntos ficticios encuentra entre el 83 y el 97 % de las menciones protegidas según el conjunto (`docs/BENCHMARK.md`). Lo que ningún motor detecta sale en claro: revisa la lista de referencias antes de exportar.
- Un cargo, un lugar o un número dejado en claro puede bastar para reconocer a alguien (identificación indirecta).
- Perder la clave maestra hace que los datos sean irrecuperables. Hacer una copia de seguridad de ella y rotarla son procedimientos manuales.
- Aún no comprobado en condiciones reales: instalación en un Mac nuevo, imagen amd64, despliegue en Scaleway.
- Extensión de Chrome: solo protege el texto (un archivo adjuntado con el botón del sitio se envía tal cual). Sin su modelo de detección, un nombre que no está en el diccionario y no tiene una forma reconocible sale en claro.

Lista completa: [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md). Avance por fases: [`ROADMAP.md`](ROADMAP.md).

## Documentación

Los documentos siguientes están en francés.

| Archivo | Contenido |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Módulos, modelo de datos, API |
| [`SECURITY.md`](SECURITY.md), [`THREAT_MODEL.md`](THREAT_MODEL.md) | Medidas de seguridad, modelo de amenazas |
| [`docs/API_CONTRACTS.md`](docs/API_CONTRACTS.md), [`docs/openapi-v1.json`](docs/openapi-v1.json) | Contratos de la API v1 |
| [`docs/BENCHMARK.md`](docs/BENCHMARK.md) | Mediciones de detección y rendimiento |
| [`docs/DEPLOY_SCALEWAY.md`](docs/DEPLOY_SCALEWAY.md) | Despliegue como servicio privado |
| [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md) | Dependencias y licencias |
| [`docs/adr/`](docs/adr/) | Decisiones de arquitectura |
| [`extension/README.es.md`](extension/README.es.md) | Extensión de Chrome: instalación, uso, pruebas (en español) |
| [`lite/README.md`](lite/README.md) | Datacool Lite, el motor TypeScript |
| [`PRODUCT_SPEC.md`](PRODUCT_SPEC.md), [`UX_SPEC.md`](UX_SPEC.md) | Especificación del producto, decisiones de UX |
| [`TEST_PLAN.md`](TEST_PLAN.md) | Qué cubren las pruebas |

## Licencia

Apache 2.0, consulta [`LICENSE`](LICENSE) y [`NOTICE`](NOTICE). El modelo GLiNER, descargado durante la instalación, tiene su propia licencia (Apache 2.0).
