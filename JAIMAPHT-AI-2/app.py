import json
import os
import re
import secrets
import unicodedata
from datetime import datetime
from urllib import error, request as url_request

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(PROJECT_DIR, "data")
STATS_FILE = os.path.join(DATA_DIR, "stats.json")
MESSAGES_FILE = os.path.join(DATA_DIR, "messages.json")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
MEMORY_FILE = os.path.join(DATA_DIR, "memory.json")
OPENAI_API_URL = "https://api.openai.com/v1/responses"
DEFAULT_MODEL = "gpt-5.5"
DEFAULT_SETTINGS = {
    "assistant_name": "JAIMAPHT AI",
    "mode": "Companera de ideas",
    "personality": "Amable, clara, creativa y practica",
}
LAST_AI_ERROR = None


def cargar_env_local():
    env_path = os.path.join(PROJECT_DIR, ".env")

    if not os.path.exists(env_path):
        return

    with open(env_path, "r", encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.strip()

            if not linea or linea.startswith("#") or "=" not in linea:
                continue

            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


cargar_env_local()
app.secret_key = os.getenv("SECRET_KEY", secrets.token_hex(32))


@app.route("/")
def inicio():
    return render_template("index.html", custom_logo=custom_logo_url())


@app.route("/health")
def health():
    return jsonify({
        "app": "JAIMAPHT AI",
        "status": "online",
        "ai_connected": bool(os.getenv("OPENAI_API_KEY")),
    })


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        clave = request.form.get("password", "").strip()

        if clave and clave == os.getenv("ADMIN_PASSWORD"):
            session["admin"] = True
            return redirect(url_for("admin"))

        return render_template("login.html", error="Clave incorrecta o no configurada.", custom_logo=custom_logo_url())

    if not session.get("admin"):
        return render_template("login.html", error=None, custom_logo=custom_logo_url())

    return render_template(
        "admin.html",
        custom_logo=custom_logo_url(),
        ai_connected=bool(os.getenv("OPENAI_API_KEY")),
        model=os.getenv("JAIMAPHT_MODEL", DEFAULT_MODEL),
        admin_ready=bool(os.getenv("ADMIN_PASSWORD")),
        publish_ready=publish_status(),
        last_ai_error=LAST_AI_ERROR,
        ai_status=ai_status(),
        stats=leer_stats(),
        messages=leer_json(MESSAGES_FILE, [])[-10:],
        settings=leer_settings(),
    )


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return redirect(url_for("inicio"))


@app.route("/admin/settings", methods=["POST"])
def admin_settings():
    if not session.get("admin"):
        return redirect(url_for("admin"))

    settings = {
        "assistant_name": request.form.get("assistant_name", "JAIMAPHT AI").strip() or "JAIMAPHT AI",
        "mode": request.form.get("mode", "Companera de ideas").strip() or "Companera de ideas",
        "personality": request.form.get("personality", "Amable, clara, creativa y practica").strip()
        or "Amable, clara, creativa y practica",
    }
    escribir_json(SETTINGS_FILE, settings)
    return redirect(url_for("admin"))


@app.route("/chat", methods=["POST"])
def chat():
    datos = request.get_json(silent=True) or {}
    pregunta = datos.get("mensaje", "").strip()
    historial = datos.get("historial", [])
    conversation_id = datos.get("conversation_id", "sin-id")
    user_id = datos.get("user_id", "usuario-local")
    user_name = datos.get("user_name", "").strip()

    if not pregunta:
        return jsonify({"respuesta": "Escribe algo y con gusto te respondo."})

    memoria = leer_memoria_usuario(user_id)
    registrar_mensaje(conversation_id, "usuario", pregunta, user_id, user_name)
    respuesta_real = responder_con_ia_real(pregunta, historial, memoria, user_name)

    if respuesta_real:
        registrar_mensaje(conversation_id, "ia", respuesta_real, user_id, user_name)
        actualizar_memoria(user_id, user_name, pregunta)
        actualizar_stats("ia_real")
        return jsonify({"respuesta": respuesta_real, "modo": "ia_real"})

    respuesta_local = responder_local(pregunta, memoria, user_name)
    registrar_mensaje(conversation_id, "ia", respuesta_local, user_id, user_name)
    actualizar_memoria(user_id, user_name, pregunta)
    actualizar_stats("local")
    return jsonify({"respuesta": respuesta_local, "modo": "local"})


def responder_con_ia_real(pregunta, historial, memoria=None, user_name=""):
    global LAST_AI_ERROR
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        LAST_AI_ERROR = None
        return None

    modelo = os.getenv("JAIMAPHT_MODEL", DEFAULT_MODEL)
    settings = leer_settings()
    memoria = memoria or {}
    temas = ", ".join(memoria.get("topics", [])[-5:]) or "sin temas previos"
    nombre_usuario = user_name or memoria.get("name") or "el usuario"
    instrucciones = (
        f"Eres {settings['assistant_name']}, una asistente personal creada para ayudar al usuario. "
        "Responde en espanol claro, con tono amable, inteligente y practico. "
        "Ayuda a estudiar, programar, organizar ideas y construir proyectos. "
        f"Puedes llamar al usuario asi: {nombre_usuario}. "
        f"Memoria reciente de conversaciones anteriores: {temas}. "
        f"Tu modo actual es: {settings['mode']}. "
        f"Tu personalidad es: {settings['personality']}. "
        f"No digas que eres ChatGPT. Tu identidad es {settings['assistant_name']}. "
        "Si falta informacion, pide lo minimo necesario."
    )

    mensajes = [{"role": "system", "content": instrucciones}]

    for item in historial[-8:]:
        rol = item.get("rol")
        texto = item.get("texto", "").strip()

        if rol in ("user", "assistant") and texto:
            mensajes.append({"role": rol, "content": texto})

    mensajes.append({"role": "user", "content": pregunta})

    cuerpo = json.dumps({
        "model": modelo,
        "input": mensajes,
    }).encode("utf-8")

    solicitud = url_request.Request(
        OPENAI_API_URL,
        data=cuerpo,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with url_request.urlopen(solicitud, timeout=45) as respuesta:
            datos = json.loads(respuesta.read().decode("utf-8"))
            LAST_AI_ERROR = None
            return extraer_texto_respuesta(datos)
    except error.HTTPError as exc:
        detalle = exc.read().decode("utf-8", errors="replace")
        LAST_AI_ERROR = f"HTTP {exc.code}: {detalle[:500]}"
        return None
    except (error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        LAST_AI_ERROR = str(exc)
        return None


def extraer_texto_respuesta(datos):
    if datos.get("output_text"):
        return datos["output_text"].strip()

    partes = []

    for item in datos.get("output", []):
        for contenido in item.get("content", []):
            texto = contenido.get("text") or contenido.get("output_text")

            if texto:
                partes.append(texto)

    if partes:
        return "\n".join(partes).strip()

    return buscar_texto_en_json(datos)

def buscar_texto_en_json(valor):
    if isinstance(valor, dict):
        for clave in ("text", "output_text", "content"):
            candidato = valor.get(clave)

            if isinstance(candidato, str) and candidato.strip():
                return candidato.strip()

        for item in valor.values():
            encontrado = buscar_texto_en_json(item)

            if encontrado:
                return encontrado

    if isinstance(valor, list):
        for item in valor:
            encontrado = buscar_texto_en_json(item)

            if encontrado:
                return encontrado

    return None


def responder_local(pregunta, memoria=None, user_name=""):
    texto = normalizar_texto(pregunta)
    settings = leer_settings()
    assistant_name = settings["assistant_name"]
    memoria = memoria or {}
    nombre_usuario = user_name or memoria.get("name") or ""

    if contiene(texto, ["hola", "buenas", "hey"]):
        saludo = f"Hola, {nombre_usuario}." if nombre_usuario else "Hola."
        recuerdo = resumen_memoria(memoria, breve=True)
        return (
            f"{saludo} Estoy lista para ayudarte.\n\n"
            f"{recuerdo}\n\n"
            "Dime que tienes en mente y lo vemos paso a paso."
        )

    if texto.strip() in ("no se", "nose", "no se que hacer", "no entiendo"):
        return "Esta bien. No tienes que explicarlo perfecto. Cuéntame solo un poco de lo que pasa y voy contigo."

    if detectar_presentacion(texto):
        nombre = extraer_nombre(pregunta)

        if nombre:
            return f"Mucho gusto, {nombre}. Te puedo llamar asi. ¿Que quieres hacer hoy?"

        return "Mucho gusto. ¿Como te gustaria que te diga?"

    if contiene(texto, ["recuerdas", "recordas", "recuerda", "hablamos", "conversacion pasada"]):
        return resumen_memoria(memoria)

    if contiene(texto, ["resum", "resume", "resumen"]):
        return respuesta_resumen(pregunta)

    if contiene(texto, ["explica", "explicame", "que significa", "qué significa", "como funciona", "cómo funciona"]):
        return respuesta_explicacion(pregunta)

    if contiene(texto, ["estudi", "examen", "tarea", "aprender", "clase"]):
        return respuesta_estudio(pregunta)

    if contiene(texto, ["lista", "plan", "organizar", "pasos", "agenda"]):
        return respuesta_plan(pregunta)

    if contiene(texto, ["quien eres", "quien sos", "que eres", "identidad"]):
        return (
            f"Soy {assistant_name}, tu asistente personal en construccion.\n\n"
            "Mi objetivo es ayudarte a pensar mejor, ordenar ideas, aprender tecnologia y crear proyectos propios."
        )

    if contiene(texto, ["codigo", "program", "error", "python", "html", "css", "javascript"]):
        return respuesta_codigo(pregunta)

    if contiene(texto, ["diseno", "diseño", "interfaz", "bonito", "moderno"]):
        return (
            "Para que JAIMAPHT AI se vea mas profesional, conviene cuidar tres cosas:\n\n"
            "1. Una identidad visual propia: colores, logo y tono.\n"
            "2. Una experiencia limpia: mensajes claros, sugerencias y animacion de carga.\n"
            "3. Funciones utiles: explicar, resumir, planear, programar y guardar conversaciones.\n\n"
            "Ya empezamos con la nueva interfaz. El siguiente paso puede ser memoria o conexion a una IA real."
        )

    if contiene(texto, ["idea", "ideas", "mejorar", "funciones"]):
        return respuesta_ideas(pregunta)

    if contiene(texto, ["organizar", "plan", "paso", "pasos"]):
        return respuesta_plan(pregunta)

    intencion = detectar_intencion(pregunta)

    if intencion == "resumen":
        return respuesta_resumen(pregunta)

    if intencion == "codigo":
        return respuesta_codigo(pregunta)

    if intencion == "estudio":
        return respuesta_estudio(pregunta)

    if intencion == "plan":
        return respuesta_plan(pregunta)

    if intencion == "ideas":
        return respuesta_ideas(pregunta)

    if intencion == "explicacion":
        return respuesta_explicacion(pregunta)

    return (
        "Te leo. No quiero asumir de mas.\n\n"
        "¿Quieres que hablemos normal, que te ayude a ordenar una idea, o que revise algo concreto?"
    )


def contiene(texto, palabras):
    return any(palabra in texto for palabra in palabras)


def detectar_presentacion(texto):
    return bool(re.search(r"\b(me llamo|mi nombre es|soy)\b", texto))


def extraer_nombre(texto):
    resultado = re.search(r"(?:me llamo|mi nombre es|soy)\s+([a-zA-ZáéíóúñÁÉÍÓÚÑ ]{2,30})", texto, re.IGNORECASE)

    if not resultado:
        return ""

    return resultado.group(1).strip().split(".")[0].split(",")[0]


def normalizar_texto(texto):
    texto = texto.lower()
    texto = unicodedata.normalize("NFD", texto)
    return "".join(char for char in texto if unicodedata.category(char) != "Mn")


def detectar_intencion(pregunta):
    texto = normalizar_texto(pregunta)
    puntajes = {
        "codigo": puntuar(texto, [
            "codigo", "program", "error", "bug", "python", "html", "css", "javascript",
            "flask", "archivo", "terminal", "servidor", "funciona", "no abre", "no carga",
        ]),
        "plan": puntuar(texto, [
            "plan", "pasos", "organizar", "presentar", "proyecto", "hacer", "empezar",
            "terminar", "siguiente", "orden", "estructura", "entregar",
        ]),
        "estudio": puntuar(texto, [
            "estudi", "examen", "tarea", "clase", "aprender", "profesor", "escuela",
            "investigacion", "tema", "materia", "preguntas",
        ]),
        "resumen": puntuar(texto, [
            "resum", "resumen", "corto", "breve", "sintesis", "principal",
            "ideas principales", "largo", "reducir", "acortar", "demasiado texto",
        ]),
        "ideas": puntuar(texto, [
            "idea", "ideas", "creativ", "mejorar", "funciones", "opciones",
            "proponer", "innovar", "agregar", "nuevo",
        ]),
        "explicacion": puntuar(texto, [
            "explica", "explicame", "que es", "como funciona", "porque", "por que",
            "significa", "entiendo", "entender", "concepto",
        ]),
    }

    if texto.endswith("?"):
        puntajes["explicacion"] += 1

    if re.search(r"\b(no se|no entiendo|ayuda|ayudame|como hago|que hago)\b", texto):
        puntajes["plan"] += 2

    intencion, puntaje = max(puntajes.items(), key=lambda item: item[1])

    if puntaje <= 0:
        return "conversacion"

    return intencion


def puntuar(texto, palabras):
    return sum(1 for palabra in palabras if palabra in texto)


def resumen_memoria(memoria, breve=False):
    temas = memoria.get("topics", [])
    snippets = memoria.get("snippets", [])

    if not temas and not snippets:
        return "Todavia no tengo mucho contexto guardado, pero podemos empezar tranquilos."

    if breve:
        temas_utiles = [tema for tema in temas if tema != "conversacion general"]

        if temas_utiles:
            return "Recuerdo un poco de lo que venias trabajando: " + ", ".join(temas_utiles[-3:]) + "."

        if snippets:
            return "Tengo algo de contexto guardado de antes."

        return "Podemos empezar tranquilos."

    partes = ["Si, recuerdo esto:"]

    if temas:
        partes.append("Temas recientes: " + ", ".join(temas[-5:]) + ".")

    if snippets:
        partes.append("Lo ultimo que trabajamos fue algo como: \"" + snippets[-1] + "\".")

    return "\n".join(partes)


def nombre_intencion(intencion):
    nombres = {
        "codigo": "programacion",
        "plan": "organizacion",
        "estudio": "estudio",
        "resumen": "resumenes",
        "ideas": "ideas creativas",
        "explicacion": "explicaciones",
    }
    return nombres.get(intencion, "conversacion general")


def respuesta_explicacion(pregunta):
    tema = limpiar_tema(pregunta)
    return (
        f"Claro. Lo veo asi: {tema}.\n\n"
        "Primero conviene entender la idea principal, luego ver un ejemplo sencillo y despues sacar una conclusion corta.\n\n"
        "Si quieres, mandame el texto o el tema completo y te lo explico en palabras mas simples."
    )


def respuesta_estudio(pregunta):
    tema = limpiar_tema(pregunta)
    return (
        f"Va, estudiemos {tema} sin hacerlo pesado.\n\n"
        "Lee una parte pequena, dime que entendiste, y yo te ayudo a ordenarlo o convertirlo en preguntas de repaso.\n\n"
        "Podemos empezar con una pregunta simple: que parte te cuesta mas?"
    )


def respuesta_codigo(pregunta):
    return (
        "Dale, revisemoslo con calma.\n\n"
        "Lo primero es ubicar donde falla: si no abre, puede ser servidor; si abre pero no responde, puede ser JavaScript o la ruta del backend; si se ve raro, suele ser CSS.\n\n"
        "Mandame el error o dime que parte no funciona y lo vamos reduciendo."
    )


def respuesta_plan(pregunta):
    objetivo = limpiar_tema(pregunta)
    return (
        f"Podemos organizarlo sin correr: {objetivo}.\n\n"
        "Yo empezaria por separar lo urgente de lo bonito. Primero hacemos que funcione, despues que se vea mejor, y al final preparamos como explicarlo.\n\n"
        "Dime que quieres terminar primero y te doy el siguiente paso."
    )


def respuesta_ideas(pregunta):
    return (
        "Tengo algunas ideas, pero no te voy a tirar una lista enorme.\n\n"
        "Podemos empezar con tres caminos: hacerlo mas claro, hacerlo mas bonito, o hacerlo mas facil de usar.\n\n"
        "Dime cual de esos caminos te interesa y seguimos por ahi."
    )


def respuesta_resumen(pregunta):
    tema = limpiar_tema(pregunta)
    return (
        f"Si quieres resumir {tema}, lo podemos hacer simple.\n\n"
        "Pega el texto y te lo dejo en una version corta con la idea principal y los puntos importantes."
    )


def limpiar_tema(pregunta):
    texto = pregunta.strip()

    for prefijo in (
        "explicame",
        "explica",
        "hazme un plan",
        "haz un plan",
        "dame ideas",
        "resume",
        "resumen",
        "ayudame con",
        "ayúdame con",
    ):
        if texto.lower().startswith(prefijo):
            texto = texto[len(prefijo):].strip(" :.-")
            break

    return texto or "tu idea"


def custom_logo_url():
    for filename in ("logo.svg", "logo.png", "logo.jpg", "logo.jpeg"):
        if os.path.exists(os.path.join(PROJECT_DIR, "static", filename)):
            return url_for("static", filename=filename)

    return None


def publish_status():
    return {
        "openai_key": bool(os.getenv("OPENAI_API_KEY")),
        "admin_password": bool(os.getenv("ADMIN_PASSWORD")),
        "secret_key": bool(os.getenv("SECRET_KEY")),
        "production_mode": os.getenv("FLASK_DEBUG", "1") == "0",
        "logo": custom_logo_url() is not None,
    }


def ai_status():
    if not os.getenv("OPENAI_API_KEY"):
        return {
            "ready": False,
            "label": "Pendiente",
            "detail": "No hay clave configurada.",
        }

    if LAST_AI_ERROR:
        if "insufficient_quota" in LAST_AI_ERROR:
            return {
                "ready": False,
                "label": "Sin cuota",
                "detail": "La clave existe, pero la cuenta no tiene credito disponible.",
            }

        return {
            "ready": False,
            "label": "Error",
            "detail": "La clave existe, pero la conexion fallo.",
        }

    return {
        "ready": False,
        "label": "Configurada",
        "detail": "La clave esta guardada, pero la IA real solo queda lista cuando responde una prueba correctamente.",
    }


def asegurar_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def leer_json(ruta, valor_default):
    asegurar_data_dir()

    if not os.path.exists(ruta):
        return valor_default

    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            return json.load(archivo)
    except (json.JSONDecodeError, OSError):
        return valor_default


def escribir_json(ruta, datos):
    asegurar_data_dir()

    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2)


def leer_settings():
    settings = leer_json(SETTINGS_FILE, DEFAULT_SETTINGS.copy())
    return {**DEFAULT_SETTINGS, **settings}


def leer_memoria_usuario(user_id):
    memorias = leer_json(MEMORY_FILE, {})
    return memorias.get(user_id, {})


def actualizar_memoria(user_id, user_name, pregunta):
    memorias = leer_json(MEMORY_FILE, {})
    memoria = memorias.get(user_id, {
        "name": "",
        "topics": [],
        "snippets": [],
        "message_count": 0,
        "last_seen": None,
    })

    if user_name:
        memoria["name"] = user_name

    tema = nombre_intencion(detectar_intencion(pregunta))
    temas = memoria.get("topics", [])

    if tema in temas:
        temas.remove(tema)

    temas.append(tema)
    memoria["topics"] = temas[-8:]

    snippets = memoria.get("snippets", [])
    snippets.append(pregunta[:160])
    memoria["snippets"] = snippets[-6:]
    memoria["message_count"] = memoria.get("message_count", 0) + 1
    memoria["last_seen"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    memorias[user_id] = memoria
    escribir_json(MEMORY_FILE, memorias)


def leer_stats():
    return leer_json(STATS_FILE, {
        "total_messages": 0,
        "total_user_messages": 0,
        "total_ai_messages": 0,
        "local_responses": 0,
        "real_ai_responses": 0,
        "last_message_at": None,
    })


def registrar_mensaje(conversation_id, role, text, user_id="usuario-local", user_name=""):
    mensajes = leer_json(MESSAGES_FILE, [])
    mensajes.append({
        "conversation_id": conversation_id,
        "user_id": user_id,
        "user_name": user_name,
        "role": role,
        "text": text[:500],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    escribir_json(MESSAGES_FILE, mensajes[-100:])


def actualizar_stats(mode):
    stats = leer_stats()
    stats["total_messages"] += 2
    stats["total_user_messages"] += 1
    stats["total_ai_messages"] += 1
    stats["last_message_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if mode == "ia_real":
        stats["real_ai_responses"] += 1
    else:
        stats["local_responses"] += 1

    escribir_json(STATS_FILE, stats)


if __name__ == "__main__":
    puerto = int(os.getenv("PORT", "5001"))
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", debug=debug, use_reloader=False, port=puerto)
