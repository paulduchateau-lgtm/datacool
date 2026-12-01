# Ficha de Chrome Web Store, español

## Nombre

datacool

## Descripción corta (108 de 132 caracteres)

Chrome Web Store toma la descripción del manifiesto (`_locales/es/messages.json`, generada por `build.mjs`). No hay nada que escribir.

> Seudonimiza tus mensajes antes de Claude, ChatGPT y Gemini, y devuelve los nombres reales en un panel local.

## Descripción larga

```text
datacool sustituye los nombres, correos, números e identificadores de tus mensajes por códigos antes de que salgan hacia Claude, ChatGPT o Gemini. Cuando llega la respuesta, el panel lateral la muestra con los nombres reales. La tabla que une cada código con su valor se queda cifrada en tu navegador.

Cómo funciona
• Escribes como siempre. Al enviar, el panel muestra lo que se va a sustituir y lo que recibirá el sitio: «Claire Martin» pasa a ser [[PER_5A1B2C]]. Envías la versión protegida o cancelas.
• Una variante conserva el mismo código. «Claire», «Martin» o una errata se vinculan al nombre ya visto, y el panel explica por qué.
• La respuesta de la IA se muestra con los nombres reales en el panel, no en la página del sitio.
• En otro sitio (un CRM, un correo web), activas datacool desde el panel. Chrome pide acceso solo a ese sitio y aparece un botón «Proteger» en sus campos de escritura.

Detección de nombres
Tu diccionario enumera las personas, empresas y proyectos que se sustituyen siempre. De forma opcional, un modelo de detección (GLiNER, 580 MB, descargado desde Hugging Face cuando lo pides) encuentra también nombres que no están en el diccionario. Funciona en el navegador.

Lo que se queda contigo
La extensión no tiene servidor, ni cuenta, ni telemetría. El cofre se cifra con una clave derivada de tu frase secreta (PBKDF2, AES-256-GCM). En caso de duda, no sale nada: un cofre bloqueado, un panel cerrado o un campo de escritura que no se encuentra bloquean el envío.

Límites
• Solo texto: los archivos adjuntos no están protegidos.
• Sin el modelo, un nombre que no está en el diccionario sale tal cual. Con el modelo, algunos nombres aún pueden pasar.
• Lo que escribes en el campo del sitio, el sitio lo ve antes del envío. Para un texto sensible, escribe en la zona «Redactar aquí» del panel.
• En un sitio activado, un mensaje enviado sin hacer clic en «Proteger» sale tal cual.

Interfaz en francés, inglés, español, alemán, italiano y portugués.

Código fuente (Apache-2.0): https://github.com/paulduchateau-lgtm/datacool
Privacidad: https://datacool.ijen.fr/privacy.html
```
