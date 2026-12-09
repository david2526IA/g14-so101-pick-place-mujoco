"use strict";

const $ = (id) => document.getElementById(id);
const nombres = {
  nominal: "Nominal", desplazamiento: "Desplazamiento temprano", desplazamiento_tardio: "Desplazamiento tardío",
  gemelos: "Piezas gemelas", luz_baja: "Luz baja", cubo_27: "Cubo de 27 mm", cubo_33: "Cubo de 33 mm",
  rectangular: "Pieza rectangular", perdida_visual: "Pérdida de cámara",
};
const formato = new Intl.NumberFormat("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const metodos = ["una_imagen", "dos_revisiones", "aprendida"];
let ultimaUrl;
let ultimaImagen;
let ultimoResultado;
let enviando = false;

async function peticion(url, opciones) {
  const respuesta = await fetch(url, opciones);
  if (!respuesta.ok) {
    const error = await respuesta.json().catch(() => ({}));
    throw new Error(typeof error.detail === "string" ? error.detail : `HTTP ${respuesta.status}`);
  }
  return respuesta.json();
}

function textoResultado(r) {
  if (r.exito) return `Depósito verificado · Error ${formato.format(r.error_deposito_mm)} mm`;
  if (r.abstencion) return `Abstención · ${r.motivo.replaceAll("_", " ")}`;
  return r.motivo === "cancelado" ? "Ciclo detenido" : `Fin · ${r.motivo.replaceAll("_", " ")}`;
}

function pintar(s) {
  $("iniciar").disabled = s.activa || enviando;
  $("parar").disabled = !s.activa;
  $("fase").textContent = s.fase;
  $("tiempo").textContent = `${formato.format(s.tiempo)} s`;
  $("espera").hidden = Boolean(s.imagen);
  $("imagen").hidden = !s.imagen;
  if (s.imagen && ultimaImagen !== s.imagen) {
    $("imagen").src = s.imagen;
    ultimaImagen = s.imagen;
  }
  if (!enviando) $("mensaje").textContent = s.aviso || (s.resultado ? textoResultado(s.resultado) : (s.activa ? "Ciclo activo." : "Listo para iniciar."));
  $("descarga").hidden = !s.resultado;
  if (s.resultado && ultimoResultado !== s.id) {
    if (ultimaUrl) URL.revokeObjectURL(ultimaUrl);
    const registro = new Blob([JSON.stringify(s.resultado, null, 2)], { type: "application/json" });
    ultimaUrl = URL.createObjectURL(registro);
    $("descarga").href = ultimaUrl;
    ultimoResultado = s.id;
  }
  $("vacio").hidden = s.historial.length > 0;
  $("historial").replaceChildren(...s.historial.map(({ resultado }) => {
    const li = document.createElement("li");
    li.textContent = `${nombres[resultado.condicion]} · ${resultado.clase} · ${textoResultado(resultado)}`;
    return li;
  }));
}

async function refrescar() {
  try {
    pintar(await peticion("/api/estado"));
  } catch (error) {
    $("mensaje").textContent = `No se pudo leer el estado. ${error.message}`;
  }
  setTimeout(refrescar, 200);
}

$("orden").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (enviando || $("iniciar").disabled) return;
  enviando = true;
  $("iniciar").disabled = true;
  $("mensaje").textContent = "Enviando orden…";
  const datos = Object.fromEntries(new FormData(e.target));
  datos.rapidez = Number(datos.rapidez);
  try {
    await peticion("/api/iniciar", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(datos),
    });
  } catch (error) {
    $("mensaje").textContent = error.message;
  } finally {
    enviando = false;
  }
});
$("parar").addEventListener("click", async () => {
  try {
    await peticion("/api/detener", { method: "POST" });
  } catch (error) {
    $("mensaje").textContent = error.message;
  }
});

async function leerBanco() {
  try {
    const banco = await peticion("/api/banco");
    $("descripcion-banco").textContent = `${banco.ciclos} intentos · Cada celda indica depósitos y, cuando se produjeron, abstenciones.`;
    for (const [escenario, resultados] of Object.entries(banco.resultados)) {
      const fila = document.createElement("tr");
      const etiqueta = document.createElement("th");
      etiqueta.scope = "row";
      etiqueta.textContent = nombres[escenario];
      fila.append(etiqueta);
      for (const metodo of metodos) {
        const dato = document.createElement("td");
        const r = resultados[metodo];
        dato.textContent = `${r.depositos}/${r.ensayos}` + (r.abstenciones ? ` · ${r.abstenciones} abst.` : "");
        fila.append(dato);
      }
      $("resultados").append(fila);
    }
  } catch (error) {
    $("descripcion-banco").textContent = `Evidencia no disponible. ${error.message}`;
  }
}
refrescar();
leerBanco();
