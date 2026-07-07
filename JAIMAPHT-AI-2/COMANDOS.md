# Comandos usados para crear y ejecutar JAIMAPHT AI

## 1. Entrar al Escritorio

```powershell
cd "C:\Users\Maco Miranda\OneDrive\Desktop"
```

## 2. Crear la carpeta principal del proyecto

```powershell
mkdir JAIMAPHT-AI-2
cd JAIMAPHT-AI-2
```

## 3. Crear las carpetas internas

```powershell
mkdir templates
mkdir static
```

## 4. Crear los archivos principales

```powershell
ni app.py
ni requirements.txt
ni .env.example
ni .gitignore
ni README.md
ni DEPLOYMENT.md
```

## 5. Crear los archivos de la pagina web

```powershell
ni templates\index.html
ni static\style.css
ni static\script.js
ni static\manifest.json
ni static\icon.svg
ni static\service-worker.js
ni wsgi.py
ni Procfile
ni render.yaml
ni runtime.txt
ni PUBLICAR.md
ni templates\login.html
ni templates\admin.html
```

## 6. Instalar Flask

```powershell
pip install Flask
```

Tambien se puede instalar usando el archivo `requirements.txt`:

```powershell
pip install -r requirements.txt
```

## 7. Ejecutar la aplicacion

```powershell
python app.py
```

## 7.1. Comando de inicio para hosting

```powershell
gunicorn wsgi:app
```

## 8. Abrir la aplicacion en el navegador

```text
http://127.0.0.1:5001/
```

## 8.1. Abrir el panel privado

```text
http://127.0.0.1:5001/admin
```

## 8.2. La app crea automaticamente datos locales

Cuando se usa el chat, la app puede crear esta carpeta:

```text
data
```

Ahi guarda estadisticas, historial reciente y configuracion del panel privado.

## 9. Probar que el servidor esta funcionando

```powershell
curl http://127.0.0.1:5001/health
```

## 10. Probar el chat desde PowerShell

```powershell
$body = @{ mensaje = "hola"; historial = @() } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:5001/chat" -Method Post -ContentType "application/json" -Body $body
```

## Explicacion corta

Este proyecto usa Flask como servidor, HTML para la estructura, CSS para el diseno y JavaScript para el funcionamiento del chat.

La clave privada de una IA real no se coloca en la pagina web. Se guarda en un archivo privado llamado `.env`, usando `.env.example` como ejemplo.
