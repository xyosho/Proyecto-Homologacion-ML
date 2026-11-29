"""SPRINT 6 — Formulario de ingreso de aspirantes conectado al modelo (servidor local).

Sirve formulario_ingreso.html y responde cada predicción con la misma función del script del Sprint 6
(src/prediccion.predecir): el modelo de matrícula del Sprint 3 y, para direcciones de Bogotá,
la placa de Catastro. Solo escucha en este computador (127.0.0.1) y no guarda datos: la lista de aspirantes vive en
el navegador. El nombre del aspirante no se envía al servidor (el modelo no lo usa).

Uso:  python sprints/sprint_6_integracion/formulario_ingreso/servidor.py        (abre http://127.0.0.1:8765)
"""
from __future__ import annotations

import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(AQUI.parent))

import caracteristicas as ca  # noqa: E402
import prediccion as pr  # noqa: E402
import reglas_negocio as rn  # noqa: E402

HOST, PUERTO = "127.0.0.1", 8765
ESTATICOS = {"/": ("formulario_ingreso.html", "text/html; charset=utf-8"),
             "/formulario_ingreso.html": ("formulario_ingreso.html", "text/html; charset=utf-8"),
             "/logo_unicervantes.png": ("logo_unicervantes.png", "image/png"),
             "/icono_unicervantes.png": ("icono_unicervantes.png", "image/png")}
PERIODOS = ["2027-1", "2027-2"]
MAX_CUERPO = 20_000          # bytes: una solicitud de predicción es pequeña


def opciones(cfg: dict) -> dict:
    """Lo que el formulario necesita para mostrar las reglas: tarifas, becas, ubicaciones y tipos de colegio."""
    u = pr.ubicaciones()
    b = cfg["becas"]
    return {
        "periodos": PERIODOS,
        "tarifas": {p: {str(a): int(v["valor"]) for a, v in t.items()} for p, t in cfg["tarifas"].items()},
        "becas": {"SABER_11": {"nombre": b["SABER_11"]["nombre"], "umbral_icfes": int(b["SABER_11"]["umbral_icfes"]),
                               "pct_primer": b["SABER_11"]["pct_primer_periodo"], "pct_siguientes": b["SABER_11"]["pct_siguientes"]},
                  "MI_VOCACION": {"nombre": b["MI_VOCACION"]["nombre"], "puntaje_minimo": 3,
                                  "pct_primer": b["MI_VOCACION"]["pct_primer_periodo"],
                                  "pct_siguientes": b["MI_VOCACION"]["pct_siguientes"]},
                  "promedio_minimo": b["SABER_11"]["promedio_minimo"]},
        "ubicaciones": {"Bogotá (localidades)": u.loc[u["tipo"] == "LOCALIDAD", "nombre"].tolist(),
                        "Sabana Centro (municipios)": u.loc[u["tipo"] == "MUNICIPIO", "nombre"].tolist()},
        "tipos_colegio": {"PUBLICO": "Público", "PRIVADO": "Privado", "TECNICO": "Técnico"},
        "umbral_clasificacion": cfg["modelado"]["umbral_clasificacion"],
        "segmentos_propension": cfg["modelado"]["segmentos_propension"],
    }


def elegir_beca(icfes: int, saber11: bool, mi_vocacion: bool, puntaje_vocacional: int | None, cfg: dict) -> str:
    """La beca que se aplica según lo que marcó el asesor y las reglas oficiales (si cumple las dos, la mayor)."""
    candidatas = []
    if saber11 and pr.beca_que_aplica(icfes, False, None, cfg) == "SABER_11":
        candidatas.append("SABER_11")
    if mi_vocacion and pr.beca_que_aplica(0, True, puntaje_vocacional, cfg) == "MI_VOCACION":
        candidatas.append("MI_VOCACION")
    if not candidatas:
        return "NINGUNA"
    b = cfg["becas"]
    return max(candidatas, key=lambda k: (b[k]["pct_siguientes"], b[k]["pct_primer_periodo"]))


def _entero(datos: dict, clave: str, minimo: int, maximo: int, nombre: str) -> int:
    try:
        v = int(datos[clave])
    except (KeyError, TypeError, ValueError):
        raise ValueError(f"Falta {nombre} o no es un número entero.") from None
    if not minimo <= v <= maximo:
        raise ValueError(f"{nombre.capitalize()} debe estar entre {minimo} y {maximo}.")
    return v


def predecir_json(datos: dict, artefactos: dict, cfg: dict) -> dict:
    """Convierte lo que envía el formulario en la entrada del modelo, predice y explica el resultado."""
    icfes = _entero(datos, "icfes", 0, 500, "el puntaje ICFES")
    estrato = _entero(datos, "estrato", 1, 6, "el estrato")
    programa = str(datos.get("programa", "AD"))
    periodo = str(datos.get("periodo", PERIODOS[0]))
    if programa not in cfg["tarifas"] or periodo not in PERIODOS:
        raise ValueError("Programa o periodo no válido.")
    mi_vocacion = bool(datos.get("mi_vocacion", True))
    # Prototipo local: la entrevista llega como el puntaje vocacional de 1 a 5 que da la psicóloga (o como las 5
    # calificaciones del formato anterior, que valen su promedio redondeado). Sin respuestas en texto, el modelo usa ese
    # puntaje como puntaje NLP (prediccion.puntaje_nlp).
    rubrica = datos.get("rubrica_entrevista") if mi_vocacion else None
    if rubrica is not None:
        try:
            cal = [int(x) for x in rubrica]
        except (TypeError, ValueError):
            raise ValueError("La entrevista son 5 calificaciones de 1 a 5.") from None
        if len(cal) != 5 or not all(1 <= c <= 5 for c in cal):
            raise ValueError("La entrevista son 5 calificaciones de 1 a 5.")
        puntaje = rn.puntaje_de_rubrica(cal)                  # su promedio redondeado
    else:
        puntaje = _entero(datos, "puntaje_vocacional", 1, 5, "el puntaje vocacional") if mi_vocacion else None
    beca = elegir_beca(icfes, bool(datos.get("saber11", False)), mi_vocacion, puntaje, cfg)
    entrada = {"punt_global": icfes, "estrato": estrato, "programa": programa, "periodo": periodo,
               "ubicacion": str(datos.get("ubicacion") or ""), "entrevista": mi_vocacion, "beca": beca}
    if puntaje is not None:
        entrada["puntaje_vocacional"] = puntaje
    if datos.get("tipo_colegio"):
        entrada["tipo_colegio"] = str(datos["tipo_colegio"])

    avisos = []
    u = pr.ubicaciones()
    es_bogota = entrada["ubicacion"] in set(u.loc[u["tipo"] == "LOCALIDAD", "nombre"])
    direccion = str(datos.get("direccion") or "").strip()
    r = None
    if direccion and es_bogota:
        try:
            r = pr.predecir(entrada | {"direccion": direccion}, artefactos, cfg)
        except Exception as error:                     # placa inexistente o sin internet: se usa la localidad
            avisos.append(f"No se pudo ubicar la dirección en Catastro ({error}). La distancia se calculó desde el "
                          f"centro de {entrada['ubicacion']}.")
    elif direccion:
        avisos.append("Catastro solo cubre Bogotá: en Sabana Centro la distancia se calcula desde el centro del municipio.")
    if r is None:
        r = pr.predecir(entrada, artefactos, cfg)
    if r["ubicacion"] != entrada["ubicacion"]:
        avisos.append(f"Según la dirección, el aspirante vive en {r['ubicacion']} (se usó esa localidad).")

    bruto = int(cfg["tarifas"][programa][int(periodo[:4])]["valor"])
    pct = float(cfg["becas"][r["beca_que_aplica"]]["pct_primer_periodo"])
    umbral = float(cfg["modelado"]["umbral_clasificacion"])
    salida = {k: (float(v) if hasattr(v, "dtype") and v.dtype.kind == "f" else v) for k, v in r.items()}
    return salida | {"se_matricularia": bool(r["probabilidad_matricula"] >= umbral), "umbral": umbral,
                     "valor_semestre_bruto": bruto, "valor_neto_primer_semestre": round(bruto * (1 - pct)),
                     "pct_descuento": pct, "avisos": avisos}


class Manejador(BaseHTTPRequestHandler):
    artefactos: dict = {}
    cfg: dict = {}
    candado = threading.Lock()

    def _responder(self, codigo: int, cuerpo: bytes, tipo: str) -> None:
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _json(self, codigo: int, datos: dict) -> None:
        self._responder(codigo, json.dumps(datos, ensure_ascii=False, default=str).encode("utf-8"),
                        "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        ruta = self.path.split("?")[0]
        if ruta == "/api/opciones":
            return self._json(200, opciones(self.cfg) | {"modelo": "Regresión logística (Sprint 3)"})
        if ruta in ESTATICOS:
            archivo, tipo = ESTATICOS[ruta]
            return self._responder(200, (AQUI / archivo).read_bytes(), tipo)
        self._json(404, {"error": "No existe esa ruta."})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/predecir":
            return self._json(404, {"error": "No existe esa ruta."})
        largo = int(self.headers.get("Content-Length") or 0)
        if not 0 < largo <= MAX_CUERPO:
            return self._json(413, {"error": "Solicitud vacía o demasiado grande."})
        try:
            datos = json.loads(self.rfile.read(largo).decode("utf-8"))
            with self.candado:
                respuesta = predecir_json(datos, self.artefactos, self.cfg)
            self._json(200, respuesta)
        except ValueError as error:
            self._json(400, {"error": str(error)})
        except Exception as error:  # noqa: BLE001  (se informa al formulario sin traza)
            self._json(500, {"error": f"No se pudo predecir: {type(error).__name__}."})

    def log_message(self, formato: str, *args) -> None:
        sys.stderr.write(f"  {self.command} {self.path.split('?')[0]} → {args[1] if len(args) > 1 else ''}\n")


def main() -> None:
    import predecir_aspirante as pa
    print("Cargando el modelo del Sprint 3…", flush=True)
    Manejador.artefactos, Manejador.cfg = pa.cargar_artefactos(), ca.configuracion()
    for puerto in range(PUERTO, PUERTO + 10):
        try:
            servidor = ThreadingHTTPServer((HOST, puerto), Manejador)
            break
        except OSError:
            continue
    else:
        sys.exit(f"Los puertos {PUERTO} a {PUERTO + 9} están ocupados.")
    url = f"http://{HOST}:{puerto}/"
    print(f"Formulario de ingreso listo en {url}  (Ctrl+C para detener)", flush=True)
    if "--sin-navegador" not in sys.argv:
        threading.Timer(0.8, webbrowser.open, [url]).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")


if __name__ == "__main__":
    main()
