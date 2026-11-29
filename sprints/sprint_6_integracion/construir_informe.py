"""SPRINT 6 — Informe ejecutivo para las directivas (Word + PDF).

Lee las métricas que producen los sprints 3, 4 y 5 (así las cifras del informe siempre coinciden con el código),
dibuja gráficos sencillos para un público no técnico y arma el documento con python-docx. El PDF se exporta con
Microsoft Word (Windows); si Word no está disponible, queda el .docx.

Uso:  python sprints/sprint_6_integracion/construir_informe.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import caracteristicas as pr_ca  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

SPR = RAIZ / "sprints"
FIG = AQUI / "resultados" / "figuras"
DOCX, PDF = AQUI / "informe_ejecutivo.docx", AQUI / "informe_ejecutivo.pdf"
AZUL, AZUL2, NARANJA, GRIS = "1B365D", "2E5B88", "E07B39", "9AA5B1"


# ----------------------------------------------------------------------------- formato de números en español
def pct(v: float, dec: int = 0) -> str:
    return f"{100 * v:.{dec}f}%".replace(".", ",")


def cop(v: float) -> str:
    return ("-" if v < 0 else "") + "$" + f"{abs(v):,.0f}".replace(",", ".")


def millones(v: float) -> str:
    return f"${v / 1e6:,.1f} millones".replace(",", "X").replace(".", ",").replace("X", ".")


def num(v: float, dec: int = 1) -> str:
    return f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ----------------------------------------------------------------------------- datos de los sprints
def leer(ruta: str) -> dict:
    return json.loads((SPR / ruta).read_text(encoding="utf-8"))


def datos() -> dict:
    m3 = leer("sprint_3_modelado/resultados/metricas_sprint3.json")
    m4 = leer("sprint_4_explicabilidad/resultados/metricas_sprint4.json")
    m5 = leer("sprint_5_validacion_impacto/resultados/metricas_sprint5.json")
    quint = pd.read_csv(SPR / "sprint_5_validacion_impacto/resultados/prueba_campana_por_quintil.csv", index_col=0)
    acciones = pd.read_csv(SPR / "sprint_5_validacion_impacto/resultados/acciones_por_segmento.csv", index_col=0)
    e1 = pd.DataFrame(m5["escenario1"])
    e2 = pd.DataFrame(m5["escenario2"])
    # Ejemplos calculados con el mismo script del Sprint 6 (no se escriben a mano)
    sys.path.insert(0, str(AQUI))
    import predecir_aspirante as pa
    import prediccion as pr
    art = pa.cargar_artefactos()
    ejemplos = [(e, pr.predecir(e, art)) for e in pa.EJEMPLOS]
    return {"m3": m3, "m4": m4, "m5": m5, "quint": quint, "acciones": acciones, "e1": e1, "e2": e2, "ejemplos": ejemplos}


def describir(e: dict) -> str:
    partes = [f"ICFES {e['punt_global']}", f"estrato {e['estrato']}", e.get("ubicacion", "Suba")]
    if e.get("tipo_colegio"):
        partes.append(f"colegio {pr_ca.NOMBRE_TIPO_COLEGIO.get(pr_ca.tipo_colegio_codigo(e['tipo_colegio']))}")
    if e.get("apoyo_foes"):
        partes.append("con FOES")
    if e.get("entrevista") is False:
        partes.append("sin entrevista")
    partes.append("llegó por " + e.get("canal", "SITIO_WEB").replace("_", " ").lower())
    return ", ".join(partes)


# ----------------------------------------------------------------------------- gráficos para directivas
def graficos(D: dict) -> dict[str, Path]:
    FIG.mkdir(parents=True, exist_ok=True)
    rutas = {}
    q = D["quint"]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    barras = ax.bar(q.index, 100 * q["tasa_real"], color=["#" + GRIS] * 4 + ["#" + AZUL])
    for b, v in zip(barras, q["tasa_real"]):
        ax.text(b.get_x() + b.get_width() / 2, 100 * v + 1, pct(v), ha="center", fontsize=10)
    ax.set(ylabel="% que se matriculó", title="Campaña 2027-1: matrícula real según el grupo que el modelo predijo")
    ax.set_ylim(0, 80)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    plt.tight_layout()
    rutas["quintiles"] = FIG / "informe_quintiles.png"
    fig.savefig(rutas["quintiles"], dpi=150)
    plt.close(fig)

    imp = pd.Series(D["m4"]["importancia_conceptos"])
    imp = (imp / imp.sum()).sort_values(ascending=False).head(7)[::-1]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.barh(imp.index, 100 * imp.values, color="#" + AZUL)
    for i, v in enumerate(imp.values):
        ax.text(100 * v + 0.5, i, pct(v), va="center", fontsize=9)
    ax.set(xlabel="% del peso en las decisiones del modelo", title="¿Qué pesa más en la probabilidad de matrícula?")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    plt.tight_layout()
    rutas["factores"] = FIG / "informe_factores.png"
    fig.savefig(rutas["factores"], dpi=150)
    plt.close(fig)

    return rutas


# ----------------------------------------------------------------------------- utilidades de Word
def sombra(celda, color: str) -> None:
    tcpr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcpr.append(shd)


def texto(par, t: str, negrita=False, color: str | None = None, tam: float | None = None, cursiva=False):
    r = par.add_run(t)
    r.bold, r.italic = negrita, cursiva
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    if tam:
        r.font.size = Pt(tam)
    return r


class Informe:
    def __init__(self) -> None:
        self.doc = Document()
        st = self.doc.styles["Normal"]
        st.font.name, st.font.size = "Arial", Pt(10.5)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.15
        for s in self.doc.sections:
            s.left_margin = s.right_margin = Cm(2.3)
            s.top_margin = s.bottom_margin = Cm(2.2)
            pie = s.footer.paragraphs[0]
            pie.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            texto(pie, "Unicervantes · Informe ejecutivo · Propensión a la matrícula  |  ", color="808080", tam=8)
            self._campo_pagina(pie)
        self.n_fig = self.n_tab = 0

    def _campo_pagina(self, par) -> None:
        r = par.add_run()
        for tipo, valor in [("begin", None), (None, "PAGE"), ("end", None)]:
            if tipo:
                f = OxmlElement("w:fldChar")
                f.set(qn("w:fldCharType"), tipo)
                r._r.append(f)
            else:
                i = OxmlElement("w:instrText")
                i.set(qn("xml:space"), "preserve")
                i.text = valor
                r._r.append(i)
        r.font.size, r.font.color.rgb = Pt(8), RGBColor.from_string("808080")

    def titulo(self, t: str) -> None:
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(14), Pt(6)
        p.paragraph_format.keep_with_next = True
        texto(p, t, negrita=True, color=AZUL, tam=15)

    def subtitulo(self, t: str) -> None:
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.keep_with_next = True
        texto(p, t, negrita=True, color=AZUL2, tam=12)

    def parrafo(self, *partes) -> None:
        """partes: textos; ('b', texto) para negrita."""
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for x in partes:
            texto(p, x[1], negrita=True) if isinstance(x, tuple) else texto(p, x)

    def vineta(self, etiqueta: str, t: str = "") -> None:
        p = self.doc.add_paragraph(style="List Bullet")
        texto(p, etiqueta, negrita=True)
        texto(p, t)

    def caja(self, titulo: str, t: str, color: str = "EAF0F7") -> None:
        tab = self.doc.add_table(rows=1, cols=1)
        c = tab.cell(0, 0)
        sombra(c, color)
        p = c.paragraphs[0]
        texto(p, titulo, negrita=True, color=AZUL)
        p2 = c.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        texto(p2, t, tam=10)
        self.doc.add_paragraph()

    def tabla(self, titulo: str, encabezados: list[str], filas: list[list[str]], anchos: list[float], nota: str = "") -> None:
        self.n_tab += 1
        p = self.doc.add_paragraph()
        p.paragraph_format.keep_with_next = True
        texto(p, f"Tabla {self.n_tab}. ", negrita=True)
        texto(p, titulo, cursiva=True)
        tab = self.doc.add_table(rows=1 + len(filas), cols=len(encabezados))
        tab.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, fila in enumerate([encabezados] + filas):
            trpr = tab.rows[i]._tr.get_or_add_trPr()
            trpr.append(OxmlElement("w:cantSplit"))          # la fila no se parte entre páginas
            if i == 0:
                trpr.append(OxmlElement("w:tblHeader"))      # el encabezado se repite si la tabla sigue en otra página
            for j, v in enumerate(fila):
                c = tab.cell(i, j)
                c.width = Cm(anchos[j])
                c.paragraphs[0].text = ""
                r = texto(c.paragraphs[0], str(v), negrita=(i == 0), color="FFFFFF" if i == 0 else None, tam=9)
                sombra(c, AZUL if i == 0 else ("F4F6F9" if i % 2 else "FFFFFF"))
                del r
        if nota:
            q = self.doc.add_paragraph()
            texto(q, "Nota. ", negrita=True, tam=8.5)
            texto(q, nota, tam=8.5, cursiva=True)

    def figura(self, titulo: str, ruta: Path, nota: str = "", ancho: float = 15.5) -> None:
        self.n_fig += 1
        p = self.doc.add_paragraph()
        p.paragraph_format.keep_with_next = True
        texto(p, f"Figura {self.n_fig}. ", negrita=True)
        texto(p, titulo, cursiva=True)
        img = self.doc.add_paragraph()
        img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        img.add_run().add_picture(str(ruta), width=Cm(ancho))
        if nota:
            q = self.doc.add_paragraph()
            texto(q, "Nota. ", negrita=True, tam=8.5)
            texto(q, nota, tam=8.5, cursiva=True)

    def salto(self) -> None:
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------------------- contenido
def construir(D: dict, figs: dict) -> Informe:
    m3, m5 = D["m3"], D["m5"]
    base3, mod3 = m3["matricula"]["prueba_2026_2"]["logistica_sprint2"], m3["matricula"]["prueba_2026_2"][m3["matricula"]["elegido"]]
    camp = m5["prueba_campana_2027_1"]["Regresión logística con NLP (elegida)"]
    camp_base = m5["prueba_campana_2027_1"]["Regresión logística (Sprint 2)"]
    q = D["quint"]
    e1, e2 = D["e1"], D["e2"]
    imp = pd.Series(D["m4"]["importancia_conceptos"])
    imp = imp / imp.sum()
    ult = e2.iloc[-1]

    I = Informe()
    # Portada
    p = I.doc.add_paragraph()
    texto(p, "Fundación Universitaria Cervantes San Agustín · Facultad de Ingeniería", color="808080", tam=9)
    for _ in range(5):
        I.doc.add_paragraph()
    p = I.doc.add_paragraph()
    texto(p, "Informe Ejecutivo", negrita=True, color=AZUL2, tam=16)
    p = I.doc.add_paragraph()
    texto(p, "Modelo de Propensión a la Matrícula", negrita=True, color=AZUL, tam=22)
    p = I.doc.add_paragraph()
    texto(p, "Ingeniería en Analítica de Datos e Ingeniería en Sistemas de Software e Inteligencia Artificial", color="404040", tam=12)
    I.doc.add_paragraph()
    p = I.doc.add_paragraph()
    for et, val in [("Dirigido a: ", "Rectoría, Vicerrectoría Académica, Admisiones y Mercadeo"),
                    ("Elaborado por: ", "Frank Sebastian Higuera Perez · Proyecto de homologación de Data Mining y Machine Learning"),
                    ("Fecha: ", f"{date.today().strftime('%d/%m/%Y')} · Bogotá D.C.")]:
        texto(p, et, negrita=True)
        texto(p, val)
        p.add_run().add_break()
    I.doc.add_paragraph()
    I.caja("Importante: datos de prueba",
           "Este informe usa una base sintética construida mientras Admisiones entrega el histórico real. Los puntajes Saber 11 "
           "provienen de registros reales del ICFES; el resultado de matrícula y las notas son simulados con supuestos "
           "documentados. Las cifras muestran cómo funcionaría el modelo y deben recalcularse con los datos reales antes de "
           "tomar decisiones. No se incluyen costos porque no hay datos de ellos.", "FDF1E7")
    I.salto()

    # 1. Resumen
    I.titulo("1. Resumen en una página")
    I.parrafo("Cada campaña llegan a Unicervantes cientos de inscritos a las dos ingenierías, pero solo cerca de la mitad paga "
              "la matrícula. El modelo responde una pregunta para cada aspirante: ",
              ("b", "¿qué tan probable es que se matricule?"), " Con esa respuesta, los asesores saben a quién llamar primero.")
    I.vineta("Ordena bien a los inscritos. ",
             f"En la campaña 2027-1, que el modelo nunca vio, se matriculó el {pct(q['tasa_real'].iloc[-1])} del 20% con mayor "
             f"probabilidad y solo el {pct(q['tasa_real'].iloc[0])} del 20% con menor probabilidad.")
    I.vineta("Usa la entrevista de admisión. ",
             "Cada sección de la entrevista se califica de 1 a 5 y se resume en un índice vocacional de 0 a 100; es el segundo "
             f"factor que más pesa ({pct(imp['Entrevista vocacional'])} de las decisiones). La salud mental no se usa: es un dato "
             "sensible.")
    articulo = {"Entrevista vocacional": "la entrevista vocacional", "Puntaje Saber 11": "el puntaje Saber 11",
                "Distancia al campus": "la distancia al campus", "Canal de captación": "el canal de captación"}
    nombres = [articulo.get(c, c.lower()) for c in imp.sort_values(ascending=False).index[1:4]]
    siguientes = f"{', '.join(nombres[:-1])} y {nombres[-1]}"
    I.vineta("Es coherente con las reglas de la Universidad. ",
             f"Lo que más pesa es la beca y el precio ({pct(imp['Beca y precio'])} de las decisiones); le siguen {siguientes}. "
             "El género casi no influye.")
    I.vineta("Ayuda a gastar mejor el esfuerzo comercial. ",
             "Llamar primero a los indecisos que señala el modelo produce más matrículas e ingresos que llamar al azar y mucho "
             f"más que llamar a los que ya iban a matricularse. En la Expo Estudiantes de {ult['campana']}, se esperarían "
             f"{num(ult['matriculas_adicionales_con_modelo'])} matrículas más.")
    I.vineta("Límite principal. ",
             f"Acierta en {num(10 - camp['error_pct'] / 10, 0)} de cada 10 casos individuales: la decisión de una persona depende "
             "de factores que no están en los datos. Su valor está en ordenar y priorizar, no en adivinar a cada aspirante.")

    # 2. Problema
    I.titulo("2. El problema que resuelve")
    I.parrafo("Admisiones y Mercadeo invierten en ferias como ExpoEstudiantes, en redes y en llamadas, pero el tiempo de los "
              "asesores es limitado: no se puede hacer seguimiento intensivo a todos los inscritos. Hoy se decide a quién llamar "
              "sin una medida de cuán probable es que cada uno se matricule.")
    I.parrafo("Las becas Saber 11 (puntaje ≥ 310, 35% el primer semestre y 30% después) y Mi Vocación (por entrevista, 30% "
              "el primer semestre y 20% después) bajan el precio del primer semestre, que es lo que más pesa en la decisión. "
              "Saber a qué beca aplica cada inscrito y cuánto le cambia la probabilidad ayuda a orientar la conversación del asesor.")

    # 3. Qué hace
    I.titulo("3. Qué hace el modelo")
    I.parrafo("El modelo usa solo información disponible cuando el aspirante se inscribe: puntaje Saber 11, programa, estrato, "
              "lugar de residencia (y su distancia al campus), tipo de colegio, canal por el que llegó, la entrevista de "
              "admisión (puntaje vocacional de 1 a 5 y puntaje NLP de sus respuestas), beca a la que aplica y apoyo del fondo "
              "municipal (FOES). No usa nombres ni documentos.")
    I.tabla("Ejemplo de uso con tres aspirantes hipotéticos",
            ["Aspirante", "Probabilidad de matrícula", "Puntaje vocacional", "Recomendación"],
            [[describir(e), f"{pct(r['probabilidad_matricula'])} ({r['segmento_propension'].lower()})",
              str(r["puntaje_vocacional"]) if r["puntaje_vocacional"] is not None else "Sin entrevista",
              r["recomendacion"].split(":")[0]] for e, r in D["ejemplos"]],
            [6.2, 3.2, 3.0, 4.4],
            "Probabilidades calculadas con el modelo final. Cada resultado incluye las tres razones principales en español.")

    # 4. Qué tan bien predice
    I.titulo("4. ¿Qué tan bien predice?")
    I.parrafo("Se comparó el modelo final con el modelo base del proyecto, la regresión logística del Sprint 2 (sin ajustar). La prueba final se hizo con la campaña 2027-1, cuyo resultado se guardó sellado desde el "
              "inicio del proyecto y se abrió solo al final.")
    I.tabla("Porcentaje de inscritos mal clasificados",
            ["Método", "Prueba 2026-2", "Campaña 2027-1 (nunca vista)"],
            [["Regresión logística del Sprint 2 (modelo base)", pct(base3["error_pct"] / 100, 1), pct(camp_base["error_pct"] / 100, 1)],
             ["Modelo final (regresión logística con NLP)", pct(mod3["error_pct"] / 100, 1), pct(camp["error_pct"] / 100, 1)]],
            [7.5, 4.0, 5.3],
            "Las dos regresiones logísticas rinden igual: la diferencia cabe en el margen del azar. También se probaron Random "
            "Forest y XGBoost: ninguno superó a la regresión logística, que además es más fácil de explicar.")
    I.figura("El modelo separa a los inscritos con alta y baja probabilidad", figs["quintiles"],
             f"Cada barra es un 20% de los {int(camp['n'])} inscritos de 2027-1, ordenados por la probabilidad que dio el modelo.")

    # 5. Por qué decide así
    I.titulo("5. ¿Por qué el modelo toma sus decisiones?")
    I.parrafo("Con la técnica SHAP se mide cuánto suma o resta cada factor a la probabilidad de cada aspirante. El resultado es "
              "coherente con lo que conoce la Universidad:")
    I.figura("Peso de cada factor en las decisiones del modelo", figs["factores"])
    I.vineta("Beca y precio: ", "con beca y mayor descuento, la probabilidad de matrícula sube.")
    I.vineta("Entrevista vocacional: ", "quien la presenta, y con mejor índice vocacional, se matricula más: muestra un interés claro.")
    I.vineta("Puntaje Saber 11: ", "sube hasta cerca de 280 puntos y después baja: los puntajes muy altos tienen más opciones en otras universidades.")
    I.vineta("Distancia al campus: ", "se mide desde la dirección de cada aspirante y por vías; quienes viven más lejos se matriculan menos.")
    I.vineta("Canal: ", "la inmersión y los referidos convierten más que ExpoEstudiantes y las redes sociales.")
    I.vineta("Equidad: ", f"el modelo le da {num(D['m4']['saber11_vs_edad_veces'], 1)} veces más peso al Saber 11 que a la edad, y el "
             "género ocupa uno de los últimos lugares; además, no crea diferencias entre hombres y mujeres que no estén en los datos.")

    # 6. Captación
    I.titulo("6. Cómo usarlo en la estrategia de captación")
    I.subtitulo("Antes, durante y después de ExpoEstudiantes")
    I.vineta("Antes de la feria: ", "priorizar los segmentos de mercado con mayor valor esperado (Tabla 3) y preparar el mensaje: "
             "becas para los que aplican, transporte para los que viven lejos y FOES para los residentes de Chía, Sopó y Tocancipá.")
    I.vineta("Durante la feria: ", "registrar los datos básicos del aspirante; el script entrega en segundos su probabilidad y las razones.")
    I.vineta("Después de la feria: ", "asignar el seguimiento intensivo a los inscritos indecisos (probabilidad entre 35% y 60%), donde "
             f"una llamada pesa más. En la Expo de {ult['campana']}, esto sumaría {num(ult['matriculas_adicionales_con_modelo'])} "
             "matrículas esperadas.")
    filas = [[seg, str(int(r.inscritos)), pct(r.propension_media), r.accion_sugerida] for seg, r in D["acciones"].iterrows()]
    I.tabla("Segmentos de mercado de la campaña 2027-1 y acción sugerida", ["Segmento", "Inscritos", "Propensión", "Acción sugerida"],
            filas, [4.8, 1.8, 2.0, 8.2], "Segmentos obtenidos con k-means a partir del perfil del aspirante (Sprint 2).")

    # 7. Impacto económico
    I.titulo("7. Impacto estimado en matrículas e ingreso")
    azar, mod = e1.iloc[0], e1.iloc[2]
    extra = ult["matriculas_adicionales_con_modelo"]
    I.tabla("Escenarios de impacto (una campaña)", ["Escenario", "Sin modelo", "Con el modelo", "Diferencia"],
            [["1. Seguimiento al 30% de los inscritos de 2027-1: matrículas adicionales", num(azar["matriculas_adicionales"]),
              num(mod["matriculas_adicionales"]), "+" + num(mod["matriculas_adicionales"] - azar["matriculas_adicionales"])],
             ["1. Seguimiento al 30% de los inscritos de 2027-1: ingreso del 1er semestre", cop(azar["ingreso_primer_semestre_cop"]),
              cop(mod["ingreso_primer_semestre_cop"]), cop(mod["ingreso_primer_semestre_cop"] - azar["ingreso_primer_semestre_cop"])],
             [f"2. Expo Estudiantes {ult['campana']}: matrículas", str(int(ult["matriculados_reales"])),
              num(ult["matriculados_reales"] + extra), "+" + num(extra)]],
            [7.6, 3.0, 3.0, 3.2],
            "Valores esperados con dos supuestos: efecto de la llamada de 10 puntos en los indecisos y capacidad del 30%. El "
            "ingreso usa las tarifas oficiales menos la beca de cada inscrito. No se incluyen costos porque no hay datos de "
            "ellos. El análisis de sensibilidad del Sprint 5 mueve cada supuesto ±50% y muestra cuánto cambian estas cifras.")

    # 8. Riesgos
    I.titulo("8. Riesgos y límites")
    I.vineta("Datos de prueba: ", "las cifras deben recalcularse con el histórico real de Admisiones; el código está listo para hacerlo.")
    I.vineta("No es una relación causal: ", "el modelo muestra asociaciones. El efecto real de una llamada se debe "
             "medir con un piloto que compare un grupo con intervención y otro sin ella.")
    I.vineta("Uso responsable: ", "la probabilidad sirve para apoyar a los aspirantes (más información, becas, transporte), nunca "
             "para negar la admisión. Se vigila que el género no influya.")
    I.vineta("Privacidad: ", "el modelo no usa nombres, documentos ni contactos (Ley 1581 de 2012), ni la sección de salud "
             "mental de la entrevista, que es un dato sensible; la base en Supabase solo permite leer los datos anonimizados.")

    # 9. Recomendaciones
    I.titulo("9. Recomendaciones y próximos pasos")
    for et, t in [("1. Datos reales: ", "solicitar a Admisiones el histórico anonimizado de los dos últimos años y volver a entrenar el modelo."),
                  ("2. Piloto en ExpoEstudiantes: ", "usar el seguimiento priorizado en la próxima feria, con un grupo de control para medir el efecto real."),
                  ("3. Entrevista: ", "aplicar la rúbrica de 1 a 5 en todas las entrevistas de admisión, para tener el índice vocacional real de cada aspirante."),
                  ("4. Tablero: ", "las predicciones y sus explicaciones ya están en Supabase (bloques 3 y 4 del tablero) para que Mercadeo las consulte."),
                  ("5. Actualización: ", "reentrenar el modelo cada semestre con la campaña cerrada y revisar los supuestos económicos con Mercadeo.")]:
        I.vineta(et, t)
    return I


def exportar_pdf() -> bool:
    """Convierte el .docx a PDF con Microsoft Word (solo Windows)."""
    script = (f"$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
              f"try {{ $d = $w.Documents.Open('{DOCX}', $false, $true); $d.ExportAsFixedFormat('{PDF}', 17); $d.Close($false) }} "
              f"finally {{ $w.Quit() }}")
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, capture_output=True, timeout=180)
        return PDF.exists()
    except (OSError, subprocess.SubprocessError):
        return False


def main() -> None:
    D = datos()
    figs = graficos(D)
    construir(D, figs).doc.save(DOCX)
    print(f"Informe: {DOCX.relative_to(RAIZ)}")
    print(f"PDF: {PDF.relative_to(RAIZ)}" if exportar_pdf() else "PDF no generado (requiere Microsoft Word); use el .docx.")


if __name__ == "__main__":
    main()
