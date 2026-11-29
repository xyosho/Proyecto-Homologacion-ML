# Guion de la sustentación (15 a 20 minutos)

> ⚠️ **Borrador.** Ensáyelo en voz alta y cambie las frases por las suyas: en la sustentación se evalúa que usted entienda,
> no que recite. Los tiempos son una guía.

## Preparación (el día anterior)
- Abrir en pestañas:
  - el PDF del informe;
  - las figuras de los sprints 3, 4 y 5;
  - una terminal en la raíz del proyecto.
- Probar el script: `python sprints/sprint_6_integracion/predecir_aspirante.py --ejemplos`.
- Plan B si falla el computador: llevar el PDF y una captura de la salida del script.
- Si va a usar Colab: confirmar que los Secretos `SUPABASE_URL` y `SUPABASE_KEY` tengan el "Acceso del notebook"
  activo.

## Estructura
| # | Bloque | Tiempo | Qué mostrar |
|---|---|---|---|
| 1 | Apertura y problema | 2 min | Informe, sección 2 |
| 2 | Los datos (Sprint 1) | 3 min | Diagrama de bloques · tabla `dataset_matricula` en Supabase |
| 3 | Variables nuevas, entrevista y regresión logística (Sprint 2) | 2 min | `segmentos_perfil.png` (tabla de colores de los segmentos) · `indice_vocacional.png` · `logistica_error.png` |
| 4 | El modelo (Sprint 3) | 3 min | Tabla comparativa · curva ROC |
| 5 | Por qué decide así (Sprint 4) | 3 min | `shap_importancia_conceptos.png` · `shap_dependencias.png` |
| 6 | Datos nunca vistos e impacto (Sprint 5) | 3 min | Quintiles · escenarios · tornado |
| 7 | Demostración en vivo (Sprint 6) | 2 min | Terminal o formulario de Colab |
| 8 | Límites, próximos pasos y cierre | 2 min | Informe, secciones 8 y 9 |

## 1. Apertura y problema (2 min)
- "Unicervantes invierte en ferias como ExpoEstudiantes, en redes y en asesores, pero no sabe de antemano qué inscritos
  van a pagar la matrícula."
- "Mi proyecto construye un modelo que estima, para cada inscrito, la probabilidad de matricularse. Además dice por qué
  y qué hacer."
- "Trabajé con Scrum en 6 sprints, uno por semana, con lo que pidió cada entrega."

## 2. Los datos (3 min)
- "La Universidad aún no entrega su histórico, así que construí una base **sintética pero anclada a datos reales**."
  - Los puntajes Saber 11, el colegio, el estrato y el género son registros reales y anónimos del ICFES (datos
    abiertos).
  - Las tarifas y las becas son las oficiales.
  - Cada inscrito vive en una **dirección real** (placa de Catastro Bogotá en una manzana de su mismo estrato, o
    dirección del DANE en Sabana Centro), asignada al azar; la distancia al campus se calcula desde esa casa.
  - El resultado de matrícula y las notas del colegio son simulados, con supuestos documentados.
- "La base tiene dos capas":
  - **25 tablas normalizadas (OLTP)**, organizadas por los bloques del tablero de la Facultad.
  - **Una tabla plana (OLAP)**, `dataset_matricula`: una fila por inscrito, 48 columnas. Es la única que lee Python.
- "La conexión es segura":
  - La clave está en `.env` o en los Secretos de Colab, nunca en el código.
  - La base solo permite **leer**: RLS y una política `SELECT`.
  - Una prueba automática revisa que no haya claves en el repositorio.
- **Si hay tiempo:** "La validé en tres capas: 68 de 68 reglas de negocio, 100% de trazabilidad con el ICFES y con
  Catastro o el DANE, y 97% de los parámetros verdaderos recuperados."

## 3. Variables nuevas, entrevista y regresión logística (2 min)
- "Agregué 14 columnas que entiende Admisiones."
  - ¿Aplica a Beca Saber 11? ¿A Mi Vocación?
  - Segmento ICFES.
  - Ahorro de la beca en el 1er semestre.
  - Distancia agrupada.
  - Un **segmento de mercado con k-means** (5 perfiles).
- "La entrevista de admisión tiene preguntas abiertas. La convertí en números con una **rúbrica de 1 a 5 por
  sección** (interés por el programa, historia de vida, interés por la universidad, conciencia social y expresión) y
  un **índice vocacional de 0 a 100**. La salud mental no entra al modelo: es un dato sensible (Ley 1581)."
- "Todo lo que se aprende de los datos se ajusta **solo con el entrenamiento**, para no hacer trampa."
- "El modelo base es una **regresión logística** sin ajustar: se equivoca en el 36,7% de la prueba (AUC 0,674). Es el
  punto de comparación."

## 4. El modelo (3 min)
- "Probé regresión logística, Poisson, binomial negativa, Random Forest y XGBoost. Partí los datos **en el tiempo**:
  - entrenar con 2024-1 a 2025-2;
  - elegir con 2026-1;
  - medir una vez con 2026-2."
- **La frase pedida:** "La regresión logística de la Semana 2 tenía un error del **37,2%**; el modelo de la Semana 3
  (la logística ajustada) tiene un error del **37,8%**. La diferencia está dentro del margen del azar: rinden igual."
- "La logística le ganó a Random Forest y a XGBoost en la validación. No es un fracaso de los modelos avanzados: los
  comparé con evidencia, y cuando el simple rinde igual, elijo el simple. Es más fácil de explicar y mantener."
- "Además, la matrícula de estos datos se simuló con un modelo logístico, así que la logística tiene ventaja por
  construcción. Lo reporto tal cual; con datos reales la comparación se repite."

## 5. Por qué decide así (3 min)
- "Con SHAP medí cuánto aporta cada factor a cada predicción."
  - **Lo que más pesa:** beca y precio (30%), entrevista (13%), puntaje Saber 11 (12%), canal (11%) y distancia (10%).
  - **Saber 11 frente a edad:** el Saber 11 pesa **6,7 veces más que la edad**.
- "Tiene sentido para la Universidad":
  - El descuento ayuda.
  - La distancia resta.
  - Los puntajes muy altos se matriculan menos porque tienen más opciones: es la U invertida.
  - El género no domina las decisiones.
- **El punto diferencial:** "Como los datos son sintéticos, sé cuáles son las causas verdaderas. La explicación recupera
  9 de 11. Falla en el orden del estrato (pocos casos) y le da peso al promedio del colegio, que en el generador no
  causa la matrícula. Lección: SHAP explica el modelo, no demuestra causas."

## 6. Datos nunca vistos e impacto (3 min)
- "Desde la Semana 1 guardé **sellado** el resultado de la campaña 2027-1. Lo abrí solo en el Sprint 5: el error fue
  37,7%, parecido al 37,8% de la prueba. El modelo no estaba sobreajustado."
- "Lo útil es el orden: en el 20% con mayor probabilidad se matriculó el 66%; en el 20% con menor probabilidad, el 27%."
- "Lo traduje a matrículas, con dos supuestos declarados (no uso costos porque no tengo esos datos)":
  - **Seguimiento:** llamar primero a los indecisos da 12,3 matrículas adicionales frente a 10,1 al azar: +2,2 matrículas
    y +$11,5 M de ingreso del 1er semestre.
  - **Expo Estudiantes:** con seguimiento priorizado a 22 de los 74 inscritos de la feria, se esperan 2,2 matrículas más.
- "El tornado muestra qué supuesto hay que medir primero: el efecto real de la llamada. Por eso recomiendo un piloto."

## 7. Demostración (2 min)
```bash
python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 335 --estrato 3 --ubicacion Suba --promedio 4.4 --canal REFERIDO --tipo-colegio PRIVADO
```
- Leer en voz alta:
  - **Probabilidad:** 68%, propensión alta.
  - **Efecto de la beca:** sin ella sería 48%.
  - **Las 3 razones.**
  - **La recomendación.**
- Agregar la rúbrica de la entrevista (`--entrevista 4 3 4 4 5`) o quitarla (`--sin-entrevista`) y mostrar cómo cambia
  el índice vocacional y la probabilidad.
- Cambiar un dato en vivo (por ejemplo `--ubicacion "Ciudad Bolívar"` o `--icfes 250`) y mostrar cómo cambia.
- Si hay internet, mostrar una dirección: `--direccion "Calle 26 # 57-41"` (la ubica con Catastro y calcula la
  distancia por vías desde esa placa).

## 8. Límites, próximos pasos y cierre (2 min)
- **Límites (dígalos usted antes de que se los pregunten):**
  - Los resultados de matrícula y las notas son sintéticos.
  - Los costos y el efecto de la llamada son supuestos.
  - Hay una sola campaña de prueba.
- **Próximos pasos:**
  1. Cargar el histórico real de Admisiones y reentrenar. El código no cambia.
  2. Hacer un piloto de seguimiento para medir el efecto real de la llamada.
  3. Calificar las entrevistas reales con la rúbrica para validar el índice vocacional.
  4. Conectar las tablas `prediccion` y `explicacion_prediccion` al tablero.
- **Cierre:** "El modelo no reemplaza al asesor. Le dice a quién llamar primero, por qué, y qué ofrecerle."

## Si sobra o falta tiempo
- **Si falta:** acortar el bloque 2 (solo las dos capas y la seguridad) y el bloque 3.
- **Si sobra:** mostrar LIME frente a SHAP (Sprint 4) o la tabla de acciones por segmento (Sprint 5).
- **Para las preguntas:** ver [`banco_preguntas.md`](banco_preguntas.md).
