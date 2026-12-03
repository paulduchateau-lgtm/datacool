# Extensión Chrome de Datacool

[Français](README.md) · [English](README.en.md) · **Español** · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Português](README.pt.md)

Antes de que un mensaje salga hacia Claude, ChatGPT o Gemini, la extensión sustituye por códigos (`[[PER_5A1B2C]]`) los nombres de tu diccionario, los correos electrónicos, los números de teléfono y los identificadores. El panel lateral muestra lo que se va a sustituir y luego la respuesta con los nombres reales. Todo se queda en el navegador.

## Instalación

Calcula cinco minutos, más la descarga del modelo de detección (580 MB).

### 1. Añadirla a Chrome

1. Abre la [ficha de datacool en la Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) y haz clic en «Añadir a Chrome» y luego en «Añadir extensión».
2. Si la protección mejorada de Navegación segura está activada en Chrome, aparece una ventana de advertencia. Chrome la muestra para cualquier extensión de una cuenta de desarrollador reciente; no indica un problema en datacool. Continúa con la instalación.
3. Para tener su icono a la vista, haz clic en la pieza de puzle a la derecha de la barra de direcciones y luego en la chincheta junto a datacool.
4. Recarga las pestañas de Claude, ChatGPT o Gemini que ya estuvieran abiertas.

### 2. Prepararla

1. Haz clic en el icono de datacool: el panel se abre a la derecha de la página.
2. Elige una frase secreta de al menos 12 caracteres y haz clic en «Crear el cofre». No se guarda en ningún sitio: si la olvidas, los códigos ya creados no podrán volver a traducirse.
3. Los ajustes se abren en «Detección de nombres». Haz clic en «Descargar desde Hugging Face (580 MB)» y acepta el acceso a huggingface.co que Chrome pide para esa descarga. **Sin este modelo, solo se sustituyen los nombres de tu diccionario, los correos, los teléfonos y los identificadores**: un nombre como «Paul» sale en claro. Mientras falte el modelo, el panel lo indica arriba.
4. Opcional: en la misma pestaña, enumera las personas, empresas y proyectos que siempre deben sustituirse, con sus apodos (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). También puedes importar un archivo JSON `[{ "category": "PER", "term": "…" }]`.

### Actualizar

Chrome actualiza solo las extensiones de la Chrome Web Store. El cofre y el diccionario se conservan.

### Versión de GitHub (modo de desarrollador)

Para probar una versión aún no publicada en la Chrome Web Store. Tiene un identificador distinto de la versión de la tienda, así que tiene su propio cofre, vacío al principio: exporta el diccionario de una e impórtalo en la otra. No dejes nunca las dos activas a la vez: cada una interceptaría el envío.

#### 1. Obtener la carpeta de la extensión

1. Abre la [última versión](https://github.com/paulduchateau-lgtm/datacool/releases/latest). En «Assets», haz clic en `datacool-extension-<versión>.zip`.
2. Descomprime el zip (doble clic en Mac; clic derecho y luego «Extraer todo» en Windows). Obtienes una carpeta que contiene `manifest.json`.
3. Guarda esa carpeta donde vaya a quedarse, por ejemplo en `Documentos`. Chrome lee la extensión desde esa carpeta cada vez que arranca: si se mueve o se borra, la extensión desaparece.

#### 2. Añadirla a Chrome

1. Escribe `chrome://extensions` en la barra de direcciones.
2. Arriba a la derecha, activa «Modo de desarrollador».
3. Haz clic en «Cargar descomprimida» y elige la carpeta del paso 1.
4. datacool aparece en la lista. Para tener su icono a la vista, haz clic en la pieza de puzle a la derecha de la barra de direcciones y luego en la chincheta junto a datacool.
5. Recarga las pestañas de Claude, ChatGPT o Gemini que ya estuvieran abiertas.

#### Actualizar la versión de GitHub

Descarga el nuevo zip y sustituye el contenido de la **misma carpeta**. En `chrome://extensions`, haz clic en el botón de recarga de datacool y recarga las pestañas abiertas. El cofre y el diccionario se conservan. Cargar la extensión desde otra carpeta crea una nueva, con el cofre vacío. Cada versión indica la huella SHA-256 del zip.

### Desde el código fuente

```bash
cd extension
npm install
npm run build
```

Después carga `extension/dist` del mismo modo.

## Uso

1. Escribe en Claude, ChatGPT o Gemini como siempre, con el panel abierto.
2. Al enviar, el panel muestra lo que se va a sustituir: «Enviar la versión protegida» o «Cancelar».
3. La respuesta aparece en claro en el panel, en «Última respuesta, en claro».

En el primer mensaje de una conversación que contiene códigos, datacool añade una frase que explica a la IA que son seudónimos que debe reutilizar tal cual. Sin ella, la IA suele empezar extrañándose. Se desactiva en «Diccionario y ajustes».

La interfaz sigue el idioma del navegador (francés, inglés, español, alemán, italiano, portugués); «Diccionario y ajustes» te permite elegir otro.

### En cualquier sitio

Claude, ChatGPT y Gemini están protegidos de entrada: el envío se intercepta. Para otro sitio (un CRM, un webmail, Mission OS…), haz clic en el icono de datacool en la barra de herramientas de Chrome, estando en ese sitio: el panel se abre con el botón «Activar en este sitio». Haz clic en él. Chrome pide acceso solo a ese sitio; «Desactivar en este sitio» lo devuelve.

En un sitio que hayas activado, aparece un botón «Proteger» en la esquina del campo en el que escribes (área de texto, campo de texto, editor enriquecido; nunca un campo de contraseña). Sustituye el texto del campo por su versión protegida, tras revisarla en el panel. Después envías con el propio botón del sitio: en un sitio desconocido, datacool no adivina qué desencadena un envío, así que nunca envía nada por sí mismo. Atajo: ⌘⇧E (Ctrl+Shift+E), que puedes cambiar en `chrome://extensions/shortcuts`.

Para leer una respuesta en claro, selecciónala en la página y luego haz clic en «Leer la selección» en el panel.

El sitio guarda lo que recibe: los códigos. En una aplicación que conserva tus datos (Mission OS, un CRM), sus propias funciones (búsqueda, fichas, vínculos entre personas) trabajan entonces sobre códigos, y solo la extensión puede volver a leerlos.

### Variantes: erratas, iniciales, un nombre solo

La extensión recuerda las personas, empresas y proyectos que ya ha visto (diccionario y mensajes anteriores, en el cofre cifrado). Una variante recibe el mismo código que el nombre completo: «JM» o «Jean-Michel» para Jean-Michel Bernard, «Marchetti» para Hélène Marchetti, «nova industires» para Nova Industrie. Así la IA ve una sola persona, y la respuesta vuelve con el nombre completo. El panel muestra cada vínculo y su motivo; «separar» da a la variante su propio código. Si encajan varios nombres conocidos, no se vincula nada.

### Detección de nombres sin diccionario

En «Diccionario y ajustes», sección «Detección de nombres»: descarga desde Hugging Face (580 MB) o importa el archivo `model_fp16.onnx` de `onnx-community/gliner_multi-v2.1`. Se comprueban el tamaño y la huella, y luego se activa la detección. El modelo encuentra personas, empresas y proyectos que faltan en el diccionario, en el navegador, sin enviar nada. Primer envío: unos 2 segundos de carga; después, menos de 100 ms. No lo encuentra todo: el diccionario sigue siendo útil para los apodos y los nombres solos. Si el modelo no puede ejecutarse, no se envía nada.

Conviene saber:

- Panel cerrado, cofre bloqueado o cuadro de entrada no encontrado: no se envía nada.
- En un sitio que hayas activado, no se intercepta nada: si envías sin hacer clic en «Proteger», el texto sale tal cual.
- Todo lo que escribes en el cuadro de entrada del sitio, el sitio lo ve antes del envío. Para un texto sensible, escríbelo en «Redactar aquí», en el panel.
- Los archivos no están protegidos.
- Sin detección de nombres, un nombre que falta en el diccionario y no tiene una forma reconocible («Sr. Durand», «Sophie Garnier», «Durand SAS») sale tal cual.
- Después de cada actualización de la extensión, recarga las pestañas que ya estaban abiertas.

Decisiones y limitaciones (en francés): [`../docs/adr/0021-extension-navigateur.md`](../docs/adr/0021-extension-navigateur.md), [`../docs/adr/0022-lite-resolution-des-variantes.md`](../docs/adr/0022-lite-resolution-des-variantes.md).

## Desarrollo

```bash
npm test          # motor, cofre IndexedDB, frase de contraseña, diccionario, idiomas
npm run e2e       # extensión cargada en Chromium: una página que imita un sitio de chat y una página corriente (modo cualquier sitio)
DATACOOL_GLINER_FP16=/path/model_fp16.onnx npm run e2e   # además: el modelo real, diccionario vacío
npm run typecheck
```

`npm run build:dev` añade `localhost` y `127.0.0.1` a los sitios cubiertos, para las páginas de prueba (`test/e2e/bench.html` en 127.0.0.1, `test/e2e/generic.html` en localhost). Los selectores de cada sitio conocido están en `src/content/sites.ts`; los textos de la interfaz, en `src/i18n.ts`.
