# JAIMAPHT AI

JAIMAPHT AI es una asistente web personal creada para funcionar primero en local y despues publicarse en internet con claves privadas protegidas en el servidor.

## Como ejecutarla

1. Instala dependencias:

```powershell
pip install -r requirements.txt
```

2. Inicia la app:

```powershell
python app.py
```

3. Abre:

```text
http://127.0.0.1:5001/
```

## Como se ejecutaria en hosting

La app incluye `wsgi.py`, `Procfile`, `runtime.txt` y `render.yaml`, que sirven para publicarla en plataformas como Render o Railway.

Comando de inicio para hosting:

```text
gunicorn wsgi:app
```

Para ver los pasos completos de publicacion, revisa `PUBLICAR.md`.

## Como conectar una IA real

1. Copia `.env.example` y renombralo como `.env`.
2. Coloca tu clave privada en `OPENAI_API_KEY`.
3. Reinicia `python app.py`.

El archivo `.env` no debe compartirse ni subirse a internet. Ahi van tus secretos.

## Seguridad

- Los usuarios solo hablan con `/chat`.
- La clave privada vive en el servidor, no en el navegador.
- Si no hay clave privada, JAIMAPHT AI usa respuestas locales.
- Para publicarla, usa un hosting que permita variables de entorno privadas.
- `OPENAI_API_KEY` debe configurarse como variable privada del hosting, no dentro del navegador.

## Acceso privado

La ruta privada es:

```text
http://127.0.0.1:5001/admin
```

Para activarla, agrega `ADMIN_PASSWORD` en `.env` o en las variables privadas del hosting.

Los usuarios publicos pueden usar el chat, pero no pueden entrar al panel privado sin la clave.

El panel privado muestra:

- Estado de la app.
- Modo local o IA real.
- Cantidad de mensajes.
- Historial reciente.
- Configuracion de nombre, modo y personalidad.
