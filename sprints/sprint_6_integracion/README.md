# Sprint 6 — Integración final y sustentación (Semana 6 · jueves 26-nov-2026)

## Entregable final
> - Repositorio final con todo el código organizado.
> - Un script de predicción funcional: se le dan los datos de un aspirante hipotético (ICFES, estrato, ubicación…) y
>   devuelve la probabilidad de que se matricule o, en su defecto, de que pierda la beca.
> - Un informe ejecutivo en PDF para las directivas.
> - Sustentación oral del proyecto.

Alcance: el proyecto predice **solo si el aspirante se matricula** (decisión del proyecto). La entrevista
de admisión entra con su **rúbrica de 1 a 5 por sección** y el índice vocacional de 0 a 100 (Sprint 2).

## Lo que se entrega
| Entregable | Archivo |
|---|---|
| Script de predicción (línea de comandos) | [`predecir_aspirante.py`](predecir_aspirante.py) (usa `src/prediccion.py`) |
| Formulario en Colab | `sprint6_integracion_colab.ipynb` (celda con `#@param`: deslizadores y listas) |
| Cuaderno local | `sprint6_integracion.ipynb` |
| Informe ejecutivo | [`informe_ejecutivo.pdf`](informe_ejecutivo.pdf) (6 páginas) · `informe_ejecutivo.docx` (editable) · generado por `construir_informe.py` |
| Guion de la sustentación | [`guion_sustentacion.md`](guion_sustentacion.md) (15-20 min) |
| Banco de preguntas | [`banco_preguntas.md`](banco_preguntas.md) (preguntas de control de los 6 sprints con ideas clave) |
| Guía y justificación | [`GUIA.md`](GUIA.md) · [`justificacion_conceptual.md`](justificacion_conceptual.md) |
| Mapa del repositorio | El [README de la raíz](../../README.md), con el cronograma y la rama de cada sprint |

## Cómo usar el script
```bash
python sprints/sprint_6_integracion/predecir_aspirante.py --ejemplos
```
```bash
python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 320 --estrato 3 --ubicacion Suba --promedio 4.3
```
```bash
python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 255 --estrato 2 --ubicacion Bosa --canal EXPOESTUDIANTES --json
```
```bash
python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 300 --estrato 3 --direccion "Calle 26 # 57-41"
```
```bash
python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 280 --estrato 3 --ubicacion Suba --entrevista 4 3 4 4 5
```
- **Con `--entrevista`:** las 5 calificaciones de la rúbrica (interés por el programa, historia de vida, interés por la
  universidad, conciencia social y expresión). El puntaje de Mi Vocación es su promedio redondeado (exige 3 o más).
  Sin rúbrica, las 5 secciones valen `--puntaje-vocacional` (3 por defecto); con `--sin-entrevista`, no hay índice.
- **Con `--direccion`** (Bogotá): la placa se ubica con el servicio abierto de Catastro y la localidad sale de la
  dirección. Requiere internet; si la placa no existe, el script lo dice.
- **Con `--lat` y `--lon`:** sirve para cualquier lugar.
- **Sin dirección ni coordenada:** se usa el centro de la localidad o municipio.
- En todos los casos la distancia es **por vías** (estimada, S-44), igual que en el entrenamiento.

Ejemplo de salida (aspirante con ICFES 335, estrato 3, de Suba, promedio 4,4, referido, colegio privado):
```
Probabilidad de matrícula: 68%  →  propensión ALTA
Segmento de mercado: S2: Buen puntaje ICFES, colegio privado · rendimiento ICFES ALTO
Beca a la que aplica: SABER_11
Entrevista: índice vocacional 50 de 100
Efecto de la beca: sin ella la probabilidad sería 48% (+20 puntos con la beca)
Razones principales:
  - Beca y precio (beca Saber 11, descuento 35%): aumenta la probabilidad de matricularse.
  - Canal de captación (llegó por referido): aumenta la probabilidad de matricularse.
  - Distancia al campus (vive a 7 km por vía): aumenta la probabilidad de matricularse.
Recomendación: Asegurar la matrícula: proceso ágil y recordatorio de las fechas de pago.
```

Para regenerar el informe (requiere Microsoft Word para el PDF):
```bash
python sprints/sprint_6_integracion/construir_informe.py
```

## Formulario de ingreso conectado al modelo
Página para registrar aspirantes (nombre, programa, ICFES, estrato, dirección y, si se tienen, promedio del colegio y
colegio) con la identidad Unicervantes. Muestra en vivo la beca que aplica (Mi Vocación siempre disponible; Saber 11
cuando el ICFES es 310 o más; si cumple las dos, la de mayor porcentaje) y el precio neto del 1er semestre. La Beca Saber 11
es del 35% y Mi Vocación del 30%, en toda la carrera (actualización de Admisiones del 17-nov-2026). Además se registra un
descuento institucional (familiar de estudiante 10%, egresado 10% o personal 5/10/15%), que se suma a la beca con un
tope del 50%, y si el aspirante pedirá el crédito ICETEX (Plan Talento STEM): la app dice si su Saber 11 alcanza el
mérito mínimo que ICETEX publica para el municipio del colegio. El
pronto pago no es un descuento de la Universidad: no se muestra ni lo usa el modelo. La entrevista se registra con la rúbrica de 1 a 5 por sección (la salud mental no se registra: es un dato sensible). Cada
aspirante registrado tiene un botón **Predecir matrícula** que consulta el modelo: probabilidad, «se matricularía» o
no (umbral 50%), propensión, razones, índice vocacional y efecto de la beca.
```bash
python sprints/sprint_6_integracion/formulario_ingreso/servidor.py
```
- Abre `http://127.0.0.1:8765`. El servidor solo escucha en este computador y usa `prediccion.predecir`, el mismo del
  script; en Bogotá ubica la dirección con Catastro (requiere internet; si no la encuentra, usa el centro de la
  localidad y lo avisa).
- El nombre no se envía al modelo. La lista de aspirantes queda solo en el navegador y se puede copiar o descargar como CSV.
- Es un prototipo académico: el resultado es una estimación de apoyo, no una decisión de admisión.

## App web en Vercel con Supabase
`app_web/` es la versión en línea (https://homologacion-ingreso-aspirantes.vercel.app): inicio de sesión del personal autorizado, menú con Resumen, Registrar aspirante y
Aspirantes, ficha con seguimiento y más datos opcionales (contacto, cómo conoció la Universidad, género, edad, régimen
de salud, FOES). Los aspirantes se guardan en Supabase (`sql/08_app_aspirantes.sql`, con RLS) y el modelo corre en el
navegador con `modelo.js`, que da lo mismo que Python en 400 casos de prueba (con rúbrica, solo con el puntaje y sin
entrevista). Detalles y despliegue: `app_web/README.md`.

## Preguntas de control para practicar
1. ¿Qué pasos sigue el script desde los datos del aspirante hasta la probabilidad?
2. ¿Por qué el script calcula también la probabilidad "sin beca"? ¿Qué le dice eso a la Universidad?
3. ¿Qué pasa si el aspirante vive en un municipio que no está en la lista?
4. ¿Qué le diría a una directiva que pregunta "¿puedo confiar en este 65%?"?
5. ¿Cómo se convierte la entrevista (respuestas abiertas) en un número que el modelo pueda usar? ¿Por qué la salud
   mental no entra?
6. ¿Qué tendría que cambiar para usar el modelo con los datos reales de Admisiones?
