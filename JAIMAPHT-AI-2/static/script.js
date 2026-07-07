const chat = document.getElementById("chat");
const pregunta = document.getElementById("pregunta");
const enviar = document.getElementById("enviar");
const nuevoChat = document.getElementById("nuevoChat");
const sugerencias = document.querySelectorAll(".suggestion");
const historial = [];
const STORAGE_KEY = "jaimapht_conversacion_actual_v2";
const PROFILE_KEY = "jaimapht_perfil_usuario";
localStorage.removeItem("jaimapht_conversacion_actual");
let mensajesVisibles = [];
let conversationId = crearConversationId();
let userProfile = cargarPerfil();

function crearConversationId() {
    return crypto.randomUUID ? crypto.randomUUID() : String(Date.now());
}

function cargarPerfil() {
    const guardado = localStorage.getItem(PROFILE_KEY);

    if (guardado) {
        try {
            const perfil = JSON.parse(guardado);

            if (perfil.userId) {
                return perfil;
            }
        } catch (error) {
            localStorage.removeItem(PROFILE_KEY);
        }
    }

    return {
        userId: crearConversationId(),
        name: ""
    };
}

function guardarPerfil() {
    localStorage.setItem(PROFILE_KEY, JSON.stringify(userProfile));
}

function detectarNombre(texto) {
    if (userProfile.name) {
        return;
    }

    const resultado = texto.match(/(?:me llamo|soy|mi nombre es)\s+([a-zA-ZáéíóúñÁÉÍÓÚÑ ]{2,30})/i);

    if (resultado) {
        userProfile.name = resultado[1].trim();
        guardarPerfil();
    }
}

function limpiarBienvenida() {
    const bienvenida = chat.querySelector(".welcome");

    if (bienvenida) {
        bienvenida.remove();
    }
}

function crearTextoSeguro(texto) {
    const fragmento = document.createDocumentFragment();
    const lineas = texto.split("\n");

    lineas.forEach((linea, index) => {
        if (index > 0) {
            fragmento.appendChild(document.createElement("br"));
        }

        fragmento.appendChild(document.createTextNode(linea));
    });

    return fragmento;
}

function agregarMensaje(tipo, nombre, texto) {
    limpiarBienvenida();

    const mensaje = document.createElement("div");
    mensaje.className = `mensaje ${tipo}`;

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = tipo === "usuario" ? "S" : "JA";

    const burbuja = document.createElement("div");
    burbuja.className = "bubble";

    const etiqueta = document.createElement("div");
    etiqueta.className = "nombre";
    etiqueta.textContent = nombre;

    const contenido = document.createElement("div");
    contenido.className = "texto";
    contenido.appendChild(crearTextoSeguro(texto));

    burbuja.appendChild(etiqueta);
    burbuja.appendChild(contenido);
    mensaje.appendChild(avatar);
    mensaje.appendChild(burbuja);
    chat.appendChild(mensaje);
    bajarAlFinal();

    return mensaje;
}

function bajarAlFinal() {
    requestAnimationFrame(() => {
        chat.scrollTop = chat.scrollHeight;
        window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
    });
}

function guardarConversacion() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
        conversationId,
        historial,
        mensajesVisibles
    }));
}

function cargarConversacion() {
    const guardado = localStorage.getItem(STORAGE_KEY);

    if (!guardado) {
        return;
    }

    try {
        const datos = JSON.parse(guardado);

        if (!Array.isArray(datos.mensajesVisibles) || datos.mensajesVisibles.length === 0) {
            return;
        }

        conversationId = datos.conversationId || crearConversationId();
        historial.splice(0, historial.length, ...(datos.historial || []));
        mensajesVisibles = datos.mensajesVisibles.filter((mensaje) => {
            return !mensaje.texto.includes("No pude conectarme con el servidor");
        });

        if (mensajesVisibles.length === 0) {
            localStorage.removeItem(STORAGE_KEY);
            return;
        }

        chat.innerHTML = "";

        mensajesVisibles.forEach((mensaje) => {
            agregarMensaje(mensaje.tipo, mensaje.nombre, mensaje.texto);
        });
    } catch (error) {
        localStorage.removeItem(STORAGE_KEY);
    }
}

function mostrarPensando() {
    limpiarBienvenida();

    const mensaje = document.createElement("div");
    mensaje.className = "mensaje ia";
    mensaje.id = "pensando";

    mensaje.innerHTML = `
        <div class="avatar">JA</div>
        <div class="bubble">
            <div class="nombre">JAIMAPHT AI</div>
            <div class="texto">
                <div class="typing">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            </div>
        </div>
    `;

    chat.appendChild(mensaje);
    bajarAlFinal();
}

function quitarPensando() {
    const pensando = document.getElementById("pensando");

    if (pensando) {
        pensando.remove();
    }
}

async function enviarMensaje(textoForzado) {
    const texto = (textoForzado || pregunta.value).trim();

    if (!texto) {
        return;
    }

    detectarNombre(texto);
    agregarMensaje("usuario", "Tu", texto);
    historial.push({ rol: "user", texto });
    mensajesVisibles.push({ tipo: "usuario", nombre: "Tu", texto });
    guardarConversacion();
    pregunta.value = "";
    enviar.disabled = true;
    enviar.textContent = "Pensando";
    mostrarPensando();

    try {
        const respuesta = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                mensaje: texto,
                historial,
                conversation_id: conversationId,
                user_id: userProfile.userId,
                user_name: userProfile.name
            })
        });

        const datos = await respuesta.json();
        const respuestaTexto = datos.respuesta || "No pude generar una respuesta.";
        quitarPensando();
        agregarMensaje("ia", "JAIMAPHT AI", respuestaTexto);
        historial.push({ rol: "assistant", texto: respuestaTexto });
        mensajesVisibles.push({ tipo: "ia", nombre: "JAIMAPHT AI", texto: respuestaTexto });
        guardarConversacion();
    } catch (error) {
        quitarPensando();
        const errorTexto = "No pude responder en este momento. Intenta de nuevo en unos segundos.";
        agregarMensaje("ia", "JAIMAPHT AI", errorTexto);
    } finally {
        enviar.disabled = false;
        enviar.textContent = "Enviar";
        pregunta.focus();
    }
}

function restaurarInicio() {
    historial.length = 0;
    mensajesVisibles = [];
    conversationId = crearConversationId();
    localStorage.removeItem(STORAGE_KEY);

    chat.innerHTML = `
        <div class="welcome">
            <div class="welcome-mark"><span>JA</span></div>
            <h2>&iquest;En qu&eacute; trabajamos hoy?</h2>
            <p>Escribe cuando quieras. Podemos hablar, ordenar ideas o resolver algo paso a paso.</p>

            <div class="suggestions">
                <button class="suggestion" data-prompt="Ayudame a organizar mis ideas y crear un plan claro.">
                    Organizar ideas
                </button>
                <button class="suggestion" data-prompt="Explicame este tema paso a paso como si estuviera aprendiendo.">
                    Modo estudio
                </button>
                <button class="suggestion" data-prompt="Ayudame con codigo y revisa que debo verificar si algo no funciona.">
                    Modo codigo
                </button>
            </div>
        </div>
    `;

    chat.querySelectorAll(".suggestion").forEach((boton) => {
        boton.addEventListener("click", () => enviarMensaje(boton.dataset.prompt));
    });

    pregunta.value = "";
    pregunta.focus();
}

enviar.addEventListener("click", () => enviarMensaje());

pregunta.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        enviarMensaje();
    }
});

nuevoChat.addEventListener("click", restaurarInicio);

sugerencias.forEach((boton) => {
    boton.addEventListener("click", () => enviarMensaje(boton.dataset.prompt));
});

cargarConversacion();

if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
        navigator.serviceWorker.register("/static/service-worker.js").catch(() => {});
    });
}
