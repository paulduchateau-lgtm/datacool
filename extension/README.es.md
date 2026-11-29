# Extensión de Chrome de Datacool

[Français](README.md) · [English](README.en.md) · **Español** · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Português](README.pt.md)

Antes de que un mensaje salga hacia Claude, ChatGPT o Gemini, la extensión sustituye por códigos (`[[PER_5A1B2C]]`) los nombres de tu diccionario, los correos electrónicos, los números de teléfono y los identificadores. El panel lateral muestra lo que se va a sustituir y después la respuesta con los nombres reales. Todo se queda en el navegador.

Por ahora, la interfaz de la extensión está en francés. Las etiquetas de abajo se citan en francés, con una traducción.

## Instalar

1. Descarga `datacool-extension-0.1.0.zip` desde la [página de versiones](https://github.com/paulduchateau-lgtm/datacool/releases/latest) y descomprímelo en una carpeta que vayas a conservar (Chrome lee la extensión desde esa carpeta).
2. En Chrome, abre `chrome://extensions` y activa el modo de desarrollador (arriba a la derecha).
3. Haz clic en "Cargar descomprimida" y elige la carpeta descomprimida (la que contiene `manifest.json`).
4. Fija el icono de datacool y después recarga las pestañas de Claude, ChatGPT o Gemini que ya estuvieran abiertas.

Cada versión indica la huella SHA-256 del zip. Para actualizar: sustituye el contenido de la misma carpeta, haz clic en el botón de recarga de la extensión en `chrome://extensions` y después recarga las pestañas abiertas. Tu almacén y tu diccionario se conservan. Cargarla desde otra carpeta da una extensión nueva, con el almacén vacío.

Desde el código fuente:

```bash
cd extension
npm install
npm run build
```

Después carga `extension/dist` de la misma manera.

## Uso

1. Haz clic en el icono: se abre el panel. Elige una frase de contraseña (12 caracteres como mínimo). No se guarda en ningún sitio: si la olvidas, los códigos ya creados no se pueden volver a leer.
2. En « Dictionnaire et réglages » (diccionario y ajustes), anota las personas, empresas y proyectos que hay que sustituir siempre, con sus apodos (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). También puedes importar un archivo JSON `[{ "category": "PER", "term": "…" }]`.
3. Escribe en el sitio como de costumbre, con el panel abierto. Al enviar, el panel muestra lo que se va a sustituir: « Envoyer la version protégée » (enviar la versión protegida) o « Annuler » (cancelar).
4. La respuesta en claro aparece en el panel, bajo « Dernière réponse » (última respuesta).

### Variantes: erratas, iniciales, un nombre solo

La extensión recuerda las personas, empresas y proyectos que ya ha visto (diccionario y mensajes anteriores, en el almacén cifrado). Una variante recibe el mismo código que el nombre completo: "JM" o "Jean-Michel" para Jean-Michel Bernard, "Marchetti" para Hélène Marchetti, "nova industires" para Nova Industrie. Así la IA ve a una sola persona, y la respuesta vuelve con el nombre completo. El panel muestra cada vínculo y su motivo; « séparer » (separar) da a la variante su propio código. Si encajan varios nombres conocidos, no se vincula nada.

### Detección de nombres sin diccionario

En « Dictionnaire et réglages », sección « Détection des noms » (detección de nombres): descarga desde Hugging Face (580 MB) o importa el archivo `model_fp16.onnx` de `onnx-community/gliner_multi-v2.1`. Se comprueban el tamaño y la huella, y después se activa la detección. El modelo encuentra personas, empresas y proyectos que no están en el diccionario, en el navegador, sin enviar nada. Primer envío: unos 2 segundos de carga; después, menos de 100 ms. No lo encuentra todo: el diccionario sigue siendo útil para los apodos y los nombres sueltos. Si el modelo no puede ejecutarse, no se envía nada.

Conviene saber:

- Panel cerrado, almacén bloqueado o cuadro de entrada no encontrado: no se envía nada.
- Todo lo que escribes en el cuadro de entrada del sitio, el sitio lo ve antes del envío. Para un texto sensible, escríbelo en « Rédiger ici » (escribir aquí), en el panel.
- Los archivos no están protegidos.
- Sin la detección de nombres, un nombre que no está en el diccionario y no tiene una forma reconocible ("M. Durand", "Sophie Garnier", "Durand SAS") sale tal cual.
- Después de cada actualización de la extensión, recarga las pestañas que ya estaban abiertas.

Decisiones y limitaciones (en francés): [`../docs/adr/0021-extension-navigateur.md`](../docs/adr/0021-extension-navigateur.md), [`../docs/adr/0022-lite-resolution-des-variantes.md`](../docs/adr/0022-lite-resolution-des-variantes.md).

## Desarrollo

```bash
npm test          # engine, IndexedDB vault, passphrase, dictionary
npm run e2e       # extension loaded in Chromium on a local page that mimics a chat site
DATACOOL_GLINER_FP16=/path/model_fp16.onnx npm run e2e   # also: the real model, empty dictionary
npm run typecheck
```

`npm run build:dev` añade `localhost` a los sitios cubiertos, para la página de prueba (`test/e2e/bench.html`). Los selectores de cada sitio están en `src/content/sites.ts`.
