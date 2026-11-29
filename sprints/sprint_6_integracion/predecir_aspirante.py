"""SPRINT 6 — Modelo predictivo funcional: probabilidad de matrícula de un aspirante hipotético.

Ejemplos:
  python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 320 --estrato 3 --ubicacion Suba --promedio 4.3
  python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 255 --estrato 2 --ubicacion Bosa --canal EXPOESTUDIANTES
  python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 280 --estrato 3 --ubicacion Suba --entrevista 4 3 4 4 5
      (rúbrica de la entrevista: interés por el programa, historia de vida, interés por la universidad, conciencia
       social y expresión, cada una de 1 a 5)
  python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 300 --estrato 3 --direccion "Calle 26 # 57-41"
      (Bogotá: la distancia se calcula desde esa placa de Catastro; requiere internet)
  python sprints/sprint_6_integracion/predecir_aspirante.py --ejemplos        (tres aspirantes de muestra)
  python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 300 --estrato 4 --json   (salida para otro sistema)

Requiere haber ejecutado los sprints 2, 3 y 4 (usa sus referencias, modelos y muestra de SHAP).
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "src"))
warnings.filterwarnings("ignore")

import joblib  # noqa: E402

import prediccion as pr  # noqa: E402

SPR = RAIZ / "sprints"
EJEMPLOS = [
    {"punt_global": 335, "estrato": 3, "ubicacion": "Suba", "canal": "REFERIDO", "tipo_colegio": "PRIVADO"},
    {"punt_global": 270, "estrato": 2, "ubicacion": "Chía", "canal": "EXPOESTUDIANTES",
     "entrevista": True, "puntaje_vocacional": 4, "apoyo_foes": True},
    {"punt_global": 230, "estrato": 1, "ubicacion": "Ciudad Bolívar", "canal": "REDES_SOCIALES",
     "entrevista": False, "edad": 21, "anios_desde_saber11": 3},
]


def cargar_artefactos() -> dict:
    s2 = joblib.load(SPR / "sprint_2_caracteristicas" / "resultados" / "referencias_caracteristicas.joblib")
    s4 = joblib.load(SPR / "sprint_4_explicabilidad" / "resultados" / "fondo_shap.joblib")
    return {"referencias": s2["referencias"],
            "modelo_matricula": joblib.load(SPR / "sprint_3_modelado" / "modelos" / "modelo_matricula.joblib")["modelo"],
            "fondo_matricula": s4["fondo_matricula"]}


def main() -> None:
    a = argparse.ArgumentParser(description="Probabilidad de matrícula de un aspirante hipotético (Unicervantes)")
    a.add_argument("--icfes", type=int, help="puntaje global Saber 11 (0-500)")
    a.add_argument("--estrato", type=int, help="estrato 1-6")
    a.add_argument("--programa", choices=["AD", "SSIA"])
    a.add_argument("--ubicacion", help="localidad de Bogotá o municipio de Sabana Centro (p. ej. Suba, Chía)")
    a.add_argument("--direccion", help="dirección en Bogotá (p. ej. 'Calle 26 # 57-41'): se ubica con Catastro")
    a.add_argument("--lat", type=float, help="latitud de la vivienda (con --lon; para cualquier lugar)")
    a.add_argument("--lon", type=float, help="longitud de la vivienda")
    a.add_argument("--tipo-colegio", choices=["PUBLICO", "PRIVADO", "TECNICO", "OFICIAL"],
                   help="PUBLICO (el ICFES lo llama OFICIAL), PRIVADO o TECNICO")
    a.add_argument("--canal", choices=pr.CANALES)
    a.add_argument("--genero", choices=["F", "M"])
    a.add_argument("--edad", type=int)
    a.add_argument("--sin-entrevista", action="store_true", help="no presentó la entrevista con psicología")
    a.add_argument("--puntaje-vocacional", type=int, choices=[1, 2, 3, 4, 5],
                   help="puntaje vocacional de 1 a 5 que dio la psicóloga en la entrevista")
    a.add_argument("--beca", choices=["auto", "SABER_11", "MI_VOCACION", "NINGUNA"], help="auto = la que aplica por reglas")
    a.add_argument("--apoyo-foes", action="store_true", help="obtuvo el apoyo del fondo municipal (Chía, Sopó, Tocancipá)")
    a.add_argument("--ejemplos", action="store_true", help="predice tres aspirantes de muestra")
    a.add_argument("--json", action="store_true", help="imprime el resultado en JSON")
    args = a.parse_args()
    if args.ejemplos:
        entradas = EJEMPLOS
    elif args.icfes is None or args.estrato is None:
        a.error("indique --icfes y --estrato (o use --ejemplos)")
    else:
        entradas = [{"punt_global": args.icfes, "estrato": args.estrato, "programa": args.programa, "ubicacion": args.ubicacion,
                     "tipo_colegio": args.tipo_colegio, "canal": args.canal,
                     "genero": args.genero, "edad": args.edad, "entrevista": False if args.sin_entrevista else None,
                     "puntaje_vocacional": args.puntaje_vocacional, "beca": args.beca,
                     "apoyo_foes": True if args.apoyo_foes else None, "direccion": args.direccion, "lat": args.lat,
                     "lon": args.lon}]
    art = cargar_artefactos()
    for entrada in entradas:
        entrada = {k: v for k, v in entrada.items() if v is not None}
        try:
            r = pr.predecir(entrada, art)
        except ValueError as error:      # dato fuera de rango o ubicación desconocida: mensaje claro, sin traza
            a.error(str(error))
        print(json.dumps(r, ensure_ascii=False, indent=2) if args.json else pr.texto(entrada, r) + "\n")


if __name__ == "__main__":
    main()
