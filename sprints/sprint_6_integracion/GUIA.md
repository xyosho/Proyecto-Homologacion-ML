# Guía del Sprint 6 — qué se hizo y cómo funciona

## 1. Resumen
El cierre tiene cuatro entregables:
1. El repositorio final.
2. Un script que reciba un aspirante hipotético y devuelva su probabilidad de matricularse (el pedido decía "o, en su
   defecto, de perder la beca"; el proyecto predice solo la matrícula).
3. Un informe ejecutivo en PDF.
4. La sustentación.

Lo que se entregó:
- **El script** (`predecir_aspirante.py`) reutiliza exactamente lo construido en los sprints 2, 3 y 4. Construye las
  mismas columnas del Sprint 2, aplica el modelo del Sprint 3 y explica con el SHAP del Sprint 4. Así, un aspirante
  nuevo se trata igual que uno de la base.
- **Su salida:**
  - la probabilidad de matrícula y su segmento;
  - el efecto de la beca;
  - el índice vocacional de la entrevista (0 a 100);
  - 3 razones en español;
  - una recomendación para el asesor.
- **El informe** (6 páginas) se genera solo a partir de los resultados de los sprints. Si cambian los datos, se vuelve
  a correr y las cifras se actualizan.
- **Para la sustentación:** el guion y el banco de preguntas.

## 2. Mapa de archivos
| Archivo | Qué hace |
|---|---|
| `sprints/sprint_6_integracion/predecir_aspirante.py` | Línea de comandos: lee los argumentos, carga los artefactos (`cargar_artefactos`) e imprime texto o JSON. `EJEMPLOS` tiene 3 aspirantes de muestra |
| `src/prediccion.py` | El motor: `DEFECTOS`, `CANALES`, `ubicaciones`, `rubrica`, `beca_que_aplica`, `completar`, `sin_beca`, `predecir`, `recomendacion`, `texto` |
| `sprints/sprint_6_integracion/construir_informe.py` | Lee las métricas de los sprints 3 a 5, dibuja 2 figuras, arma el .docx con python-docx y lo exporta a PDF con Word |
| `informe_ejecutivo.docx` / `.pdf` | El informe para directivas |
| `resultados/figuras/informe_*.png` | Figuras del informe (factores y quintiles) |
| `src/cuadernos/sprint6.py` | Celdas de los cuadernos; en Colab incluye el formulario `#@param` |
| `guion_sustentacion.md` · `banco_preguntas.md` | Apoyo para la defensa oral |

**Artefactos que carga el script** (deben existir antes de correrlo):
- `sprint_2_caracteristicas/resultados/referencias_caracteristicas.joblib`: estandarización y k-means.
- `sprint_3_modelado/modelos/modelo_matricula.joblib`.
- `sprint_4_explicabilidad/resultados/fondo_shap.joblib`: el "inscrito promedio" contra el que se explican las
  razones.

## 3. Cómo funciona, paso a paso
**`predecir(entrada, artefactos)`:**
1. **`completar`** convierte unos pocos datos en una fila completa de `dataset_matricula`.
   - **Obligatorios:** `punt_global` y `estrato`. El resto toma los valores de `DEFECTOS` (los más frecuentes:
     programa AD, 17 años, Suba, colegio público, promedio 4,0, sitio web, con entrevista y puntaje vocacional 3).
   - **La entrevista:** `rubrica` toma las 5 calificaciones de 1 a 5 (`rubrica_entrevista`, o `--entrevista N N N N N`
     en el script). Si solo se conoce el puntaje vocacional, las 5 secciones valen eso. El **puntaje de Mi Vocación** es
     el promedio redondeado (,5 hacia arriba). La salud mental nunca se pide: es un dato sensible.
   - **Validaciones:** ICFES entre 0 y 500, estrato entre 1 y 6, promedio entre 1,0 y 5,0, y ubicación conocida.
     Si falla, explica el error y muestra las opciones.
   - **La distancia** sale de la dirección (`ubicar_en_bogota`, con el servicio de Catastro), de una coordenada
     (`lat`, `lon`) o, si no hay ninguna, del centro de la localidad o municipio. `catalogos.distancias_campus` da la
     distancia en línea recta y por vías (S-44); el modelo usa la de vías, igual que en el entrenamiento.
   - **La ubicación** dice si el municipio tiene fondo FOES (Chía, Sopó, Tocancipá). Si se da una dirección de Bogotá,
     la localidad sale de la dirección.
   - Si "Calle 26" no aparece, se intenta como "Avenida Calle 26" (así la registra Catastro).
   - **`beca_que_aplica`** aplica la regla institucional: Saber 11 si el global es ≥ 310; si no, Mi Vocación si hubo
     entrevista con puntaje ≥ 3; si no, ninguna.
   - **Tarifa y descuento** según el YAML (tarifa 2027 del programa y 30% del primer semestre).
2. **`construir_caracteristicas`** (Sprint 2) agrega las 14 columnas nuevas con las referencias guardadas:
   segmento ICFES, índice vocacional = 25 × (promedio de la rúbrica − 1), segmento de mercado (k-means)…
3. **El modelo de matrícula** da la probabilidad, y los cortes del YAML dan el segmento: ALTA ≥ 0,60, BAJA < 0,35.
4. **Las razones:** las contribuciones SHAP frente a `fondo_matricula` se agrupan en conceptos y se toman las 3
   mayores, con el mismo texto del bloque 4.
5. **Si tiene beca:** `sin_beca` crea la misma persona sin descuento y se predice otra vez. La diferencia es el
   **efecto de la beca** (en el ejemplo 1: 68% frente a 48%, +20 puntos).
6. **`recomendacion`** aplica reglas simples:
   - por segmento: asegurar, priorizar o contacto ligero;
   - más de 20 km → pasajes de TransMilenio;
   - municipio con FOES → acompañar la solicitud;
   - sin entrevista → agendarla (es requisito de Mi Vocación).

**Los 3 ejemplos** (`--ejemplos`):

| Aspirante | Probabilidad | Beca | Índice vocacional | Recomendación |
|---|---|---|---|---|
| ICFES 335, estrato 3, Suba, colegio privado, referido | 68% ALTA | Saber 11 (+20 pts) | 50 (puntaje 3 por defecto) | Asegurar la matrícula |
| ICFES 270, estrato 2, Chía, Expo, rúbrica 4-4-3-4-5, con FOES | 64% ALTA | Mi Vocación (+19 pts) | 75 | Asegurar + FOES |
| ICFES 230, estrato 1, Ciudad Bolívar, redes, sin entrevista, 21 años | 13% BAJA | Ninguna | — | Contacto ligero + pasajes + agendar la entrevista |

Los ejemplos usan el centro de la localidad (no dan dirección) para que funcionen sin internet.

**El informe** (`construir_informe.py`):
- **`datos()`** lee:
  - `metricas_sprint3.json`, `metricas_sprint4.json` y `metricas_sprint5.json`;
  - los CSV de escenarios y quintiles;
  - los 3 ejemplos, calculados con `predecir` (no se escriben a mano).
- **`construir()`** arma las 9 secciones:
  1. Resumen en una página.
  2. El problema.
  3. Qué hace el modelo.
  4. Qué tan bien predice.
  5. Por qué decide así.
  6. Uso en la captación (antes, durante y después de la Expo).
  7. Impacto económico.
  8. Riesgos y límites.
  9. Recomendaciones.
- **El formato:** las tablas no se parten entre páginas (`cantSplit`) y repiten el encabezado. Los pesos se escriben al
  estilo colombiano ($1.234.567).
- **`exportar_pdf()`** abre Word en segundo plano (PowerShell + COM) y guarda el PDF. Sin Word, queda el .docx.

**Colab:** el cuaderno trae una celda con formulario:
- **Controles:** deslizador de ICFES, listas de estrato, ubicación, canal y las 5 secciones de la rúbrica de la
  entrevista, y casillas de entrevista y FOES.
- **Al ejecutar:** imprime la misma salida que el script.
- **Modelos:** como en Colab no están los `.joblib`, el cuaderno reentrena los modelos con los hiperparámetros finales
  (`flujo.modelos_finales`). Da exactamente los mismos modelos (diferencia 0,0 verificada).

## 4. Decisiones y por qué
| Decisión | Por qué | Alternativa descartada |
|---|---|---|
| El script reutiliza `construir_caracteristicas` y las referencias guardadas | Un aspirante nuevo se trata **igual** que uno de la base: sin "dos versiones" de la lógica | Reescribir los cálculos en el script |
| Solo 2 datos obligatorios | Un asesor en la Expo puede tener solo el ICFES y el estrato; los demás toman valores típicos | Exigir todos los campos |
| Mostrar el efecto de la beca | Responde la pregunta de negocio "¿cuánto cambia si le damos la beca?" | Solo la probabilidad |
| Recomendación con reglas simples | El asesor necesita una acción, no un número; las reglas vienen de los escenarios del Sprint 5 | Sin recomendación |
| Salida `--json` | Permite conectar el script a otro sistema (CRM, tablero) | Solo texto |
| Informe generado con código | Si cambian los datos, el informe se actualiza solo y no hay cifras desactualizadas | Escribir el informe a mano |
| 6 páginas | Las directivas leen el resumen; el detalle está en los sprints | 20 páginas técnicas |
| Recuadro de "datos de prueba" en la portada | Honestidad: las cifras son ilustrativas hasta tener los datos reales | Omitirlo |

## 5. Qué es esencial y qué es opcional
| Componente | ¿Es parte del entregable? | ¿Se puede quitar? | Qué se rompe si se quita | Recomendación |
|---|---|---|---|---|
| `predecir_aspirante.py` + `src/prediccion.py` | Sí | No | El entregable central | Conservar |
| Rúbrica de la entrevista (`--entrevista`) | No (es la conversión cualitativa → cuantitativa del Sprint 2) | Sí | El índice vuelve al puntaje único | Conservar |
| Efecto de la beca (`sin_beca`) | No | Sí | Nada | Conservar: es lo que más valoran las directivas |
| Razones SHAP en el script | No (fue pedido del S4) | Sí | Habría que quitar la carga de `fondo_shap.joblib` | Conservar |
| Recomendación | No | Sí | Nada | Conservar |
| Salida `--json` | No | Sí | Nada | Opcional |
| Formulario de Colab | No | Sí | Nada | Recomendado para la demostración en vivo |
| Informe PDF | Sí | No | El entregable | Conservar |
| `construir_informe.py` | No (basta el PDF) | Sí | Habría que editar el .docx a mano si cambian los datos | Conservar |
| Guion y banco de preguntas | No (son para usted) | Sí | Nada | Úselos para practicar y luego decida |

## 6. Cómo comprobar que funciona
```bash
python sprints/sprint_6_integracion/predecir_aspirante.py --ejemplos
python sprints/sprint_6_integracion/predecir_aspirante.py --icfes 600 --estrato 3
python -m pytest tests/test_sprint6_prediccion.py -q
```
- **El segundo comando debe fallar** con el mensaje "Valores fuera de rango".
- **Las pruebas verifican:**
  - Probabilidades entre 0 y 1.
  - Que dar la beca nunca baja la probabilidad (monotonía).
  - La regla de beca: 310 da Saber 11; 309 con entrevista 3 da Mi Vocación.
  - La rúbrica: [4, 4, 3, 4, 5] da índice 75; [3, 2, 3, 2, 3] (promedio 2,6) aún da Mi Vocación; una calificación fuera
    de 1 a 5 da error.
  - Que la ubicación desconocida da error.
  - Que la salida JSON se puede leer.

## 7. Glosario
- **Artefacto:** archivo que guarda algo aprendido (modelo, referencias, fondo SHAP) para reutilizarlo sin
  reentrenar.
- **joblib:** formato de Python para guardar objetos (modelos de scikit-learn).
- **CLI (interfaz de línea de comandos):** programa que se usa escribiendo comandos con argumentos (`--icfes 320`).
- **JSON:** formato de texto estándar para intercambiar datos entre sistemas.
- **Monotonía:** que al subir una entrada (el descuento) la salida (la probabilidad) nunca baje.
- **Contrafactual:** la misma persona con un dato cambiado (sin beca) para medir el efecto de ese dato.
