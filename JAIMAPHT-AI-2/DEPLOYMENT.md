# Plan Para Publicar JAIMAPHT AI

## Objetivo

Que JAIMAPHT AI pueda abrirse desde cualquier celular, tablet o computadora sin dar acceso a tus claves privadas ni a tus datos internos.

## Etapas

1. Preparar app segura
   - Clave privada en `.env` o variables del servidor.
   - Nunca poner claves en `index.html`, `script.js` o `style.css`.

2. Publicar en hosting
   - Opciones posibles: Render, Railway, Fly.io, Azure, AWS o un VPS.
   - El hosting debe usar `gunicorn wsgi:app`.
   - El archivo `Procfile` ya contiene el comando de inicio.

3. Agregar dominio
   - Ejemplo: `jaimapht-ai.com`.
   - Activar HTTPS.

4. Crear acceso de administradora
   - Tu cuenta controla configuracion e historial privado.
   - Los usuarios publicos solo usan el chat.
   - La clave se configura con `ADMIN_PASSWORD`.
   - La sesion se protege con `SECRET_KEY`.

5. Mejoras futuras
   - Historial con base de datos.
   - Cuentas de usuario.
   - App instalable para celular.
   - Widget para incrustar en paginas web.
   - Extension de navegador.

## Archivos agregados para funcionar como web normal

- `wsgi.py`: entrada para servidores de produccion.
- `Procfile`: comando de arranque para hosting.
- `static/manifest.json`: datos para instalar la app en celular.
- `static/service-worker.js`: cache basico para comportamiento de app web.
- `static/icon.svg`: icono de JAIMAPHT AI.
- `templates/login.html`: pantalla de acceso privado.
- `templates/admin.html`: panel interno de administradora.
- `data/`: carpeta local donde se guardan estadisticas, historial y configuracion durante el desarrollo.
- `render.yaml`: configuracion para publicar en Render.
- `runtime.txt`: version de Python sugerida.
- `PUBLICAR.md`: pasos simples de publicacion.

## Nota sobre historial

En local, JAIMAPHT AI guarda datos en archivos JSON dentro de `data/`.
Para internet, lo ideal es cambiar esa carpeta por una base de datos real.
