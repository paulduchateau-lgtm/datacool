# Extensión Chrome de Datacool

[Français](README.md) · [English](README.en.md) · **Español** · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Português](README.pt.md)

Antes de que un mensaje salga hacia Claude, ChatGPT o Gemini, la extensión sustituye por códigos (`[[PER_5A1B2C]]`) los nombres de tu diccionario, los correos electrónicos, los números de teléfono y los identificadores. El panel lateral muestra lo que se va a sustituir y luego la respuesta con los nombres reales. Todo se queda en el navegador.

## Instalación

1. Descarga el zip desde la [página de versiones](https://github.com/paulduchateau-lgtm/datacool/releases/latest) y descomprímelo en una carpeta que vayas a conservar (Chrome lee la extensión desde esa carpeta).
2. En Chrome, abre `chrome://extensions` y activa el modo de desarrollador (arriba a la derecha).
3. Haz clic en «Cargar descomprimida» y elige la carpeta descomprimida (la que contiene `manifest.json`).
4. Fija el icono de datacool y luego recarga las pestañas de Claude, ChatGPT o Gemini que ya estuvieran abiertas.

Cada versión indica la huella SHA-256 del zip. Para actualizar: sustituye el contenido de la misma carpeta, haz clic en el botón de recarga de la extensión en `chrome://extensions` y luego recarga las pestañas abiertas. Tu cofre y tu diccionario se conservan. Cargarla desde otra carpeta da una extensión nueva, con el cofre vacío.

Desde el código fuente:

```bash
cd extension
npm install
npm run build
```

Después carga `extension/dist` de la misma manera.

## Uso

1. Haz clic en el icono: se abre el panel. Elige una frase de contraseña (12 caracteres como mínimo). No se guarda en ningún sitio: si la olvidas, los códigos ya creados no se pueden volver a leer.
2. En «Diccionario y ajustes», enumera las personas, empresas y proyectos que hay que sustituir siempre, con sus apodos (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). También puedes importar un archivo JSON `[{ "category": "PER", "term": "…" }]`.
3. Escribe en el sitio como siempre, con el panel abierto. Al enviar, el panel muestra lo que se va a sustituir: «Enviar la versión protegida» o «Cancelar».
4. La respuesta en claro aparece en el panel, en «Última respuesta, en claro».

La interfaz sigue el idioma del navegador (francés, inglés, español, alemán, italiano, portugués); «Diccionario y ajustes» te permite elegir otro.

### En cualquier sitio

Claude, ChatGPT y Gemini están protegidos de entrada: el envío se intercepta. Para otro sitio (un CRM, un webmail, Mission OS…), abre el panel en ese sitio y haz clic en «Activar en este sitio». Chrome pide acceso solo a ese sitio; «Desactivar en este sitio» lo devuelve.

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
