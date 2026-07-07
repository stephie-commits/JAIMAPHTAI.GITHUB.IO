# Como publicar JAIMAPHT AI

Este archivo explica que falta para que JAIMAPHT AI funcione como una pagina web real en internet.

## Lo que ya esta listo

- Interfaz web publica.
- Panel privado de administradora.
- Logo personalizado.
- Estadisticas e historial local.
- Archivo `Procfile` para hosting.
- Archivo `wsgi.py` para produccion.
- Archivo `render.yaml` para Render.
- Variables privadas preparadas.
- Conexion preparada para una IA real mediante `OPENAI_API_KEY`.

## Lo que necesitas para publicarla

1. Una cuenta en un hosting como Render o Railway.
2. Una clave privada de OpenAI si quieres que responda como IA real.
3. Una clave privada para el panel de administradora.

## Variables privadas que debes configurar en el hosting

```text
OPENAI_API_KEY=tu_clave_real_de_openai
ADMIN_PASSWORD=tu_clave_privada_de_admin
SECRET_KEY=una_clave_larga_y_dificil
JAIMAPHT_MODEL=gpt-5.5
FLASK_DEBUG=0
```

Importante: estas claves no van en `index.html`, `script.js` ni `style.css`.
Van en el panel privado del hosting o en el archivo `.env` cuando trabajas localmente.

## Comando de instalacion

```text
pip install -r requirements.txt
```

## Comando de inicio en hosting

```text
gunicorn wsgi:app
```

## Paginas principales

Chat publico:

```text
/
```

Panel privado:

```text
/admin
```

Estado de la app:

```text
/health
```

## Nota importante

Actualmente el historial se guarda en archivos JSON dentro de `data/`.
Para una version publica con muchos usuarios, lo ideal es cambiar eso por una base de datos.
