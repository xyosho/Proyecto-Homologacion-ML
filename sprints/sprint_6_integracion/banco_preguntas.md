# Banco de preguntas para la sustentación

> ⚠️ Las "ideas clave" **no son respuestas para memorizar**. Son los puntos que su respuesta debería tocar. Practique
> respondiendo con sus palabras y con un ejemplo del proyecto.

## Sprint 1 — Datos, base y conexión
**1. ¿Por qué datos sintéticos? ¿No le quita valor al proyecto?**
- La Universidad aún no entrega el histórico.
- La base está anclada a datos reales: los registros del ICFES (datos abiertos), las tarifas y becas oficiales, y las
  localidades y municipios reales.
- Lo simulado (matrícula, notas, costos) tiene sus supuestos escritos.
- **Ventaja:** se conocen las causas verdaderas, así que se puede comprobar si el modelo y SHAP las encuentran
  (Sprint 4).
- El código no cambia con los datos reales.

**2. ¿Qué diferencia hay entre OLTP y OLAP? ¿Por qué una tabla plana?**
- **OLTP:** 25 tablas normalizadas (3FN) que registran el proceso; evitan duplicados y son la fuente.
- **OLAP:** una tabla desnormalizada para analizar. Una fila por inscrito con todo lo que el modelo necesita, sin
  uniones en Python.

**3. ¿Cómo protegió las credenciales?**
- **Dónde viven:** en `.env` (excluido por `.gitignore`) o en los Secretos de Colab.
- **Qué clave se usa:** la publicable, nunca la secreta.
- **Qué puede hacer:** RLS con política de solo `SELECT`, así que con esa clave no se puede escribir.
- **Control:** una prueba automática busca claves en el repositorio y en las salidas de los cuadernos.

**4. ¿Cómo validó que los datos sintéticos son creíbles?**
- **Capa 1:** 66 de 66 reglas de negocio.
- **Capa 1:** 68 de 68 reglas de negocio.
- **Capa 2:** 100% de trazabilidad de los puntajes con el ICFES y de las direcciones con Catastro o el DANE.
- **Capa 3:** anclas institucionales (38% de becados, 46% de matrícula) y 97% de los parámetros verdaderos dentro de
  su IC 95%.

**5. ¿Qué es la fuga de datos (data leakage)? Dé un ejemplo de su base.**
- Es usar información que no existe en el momento de predecir.
- **Ejemplo:** el promedio del primer semestre para predecir la matrícula, o la fecha de pago.
- En el diccionario están marcadas las variables con riesgo.

## Sprint 2 — Características y modelo base
**6. ¿Por qué todo se ajusta solo con el entrenamiento?**
- Si las tasas, la regresión o el k-means "ven" la validación o la prueba, la información del futuro se filtra a las
  variables y el error medido es optimista.
- Se comprobó que las referencias no cambian si se alteran las filas de prueba.

**7. ¿Qué es el suavizado de Laplace?**
- Se suman casos ficticios: (aciertos + 1) / (total + 2).
- Así un grupo con pocos datos no da 0% o 100% extremos.

**8. ¿Cómo funciona k-means? ¿Cómo eligió k?**
- **Algoritmo de Lloyd:** asignar cada punto al centroide más cercano → recalcular los centroides → repetir hasta que
  no cambie.
- Se estandarizan las variables para que ninguna domine por su escala.
- **La silueta** mide qué tan bien separado está cada punto, entre −1 y 1.
- **Elección de k:** el menor k con silueta dentro de 0,01 de la mejor (parsimonia). Dio k = 5, con 5
  segmentos nombrables.

**9. ¿Para qué sirve un modelo base?**
- Es el punto de comparación: si el modelo de Machine Learning no le gana, no vale su complejidad.
- **Aquí:** la tasa histórica por beca y canal, con 42% de error en la prueba, frente a 44% de decir siempre "no".

**10. El R² del promedio estimado es 0,17. ¿Es malo?**
- Explica poco de la nota individual: el rendimiento depende de mucho más que el ICFES y el colegio.
- Aun así ordena el riesgo y es útil como variable del modelo de beca.

## Sprint 3 — Modelos
**11. Explique la regresión logística.**
- log(p/(1−p)) = β₀ + Σβx.
- Se ajusta por máxima verosimilitud.
- La regularización L2 (C) castiga coeficientes grandes.
- e^β es el factor que multiplica las odds.

**12. ¿Cómo funcionan Random Forest y XGBoost?**
- **Random Forest:** muchos árboles con bootstrap y variables al azar; se promedian sus votos. Reduce la **varianza**.
- **XGBoost:** árboles pequeños en secuencia, cada uno corrige el error del anterior (gradiente, tasa de aprendizaje).
  Reduce el **sesgo**.

**13. ¿Por qué ganó la logística?**
- El fenómeno es casi aditivo en log-odds, y con `icfes²` la logística capta la U invertida.
- Con 1.800 datos, los árboles pagan su flexibilidad con más varianza.
- **Regla de elección:** la menor log-loss en validación, con parsimonia.

**14. ¿Por qué partición temporal y no aleatoria?**
- Así se usará el modelo: con el pasado se predice la próxima campaña.
- Una partición aleatoria mezcla campañas y es optimista.

**15. ¿Qué significan el AUC de 0,657 y el error de 38%?**
- **AUC:** la probabilidad de ordenar bien un par (matriculado, no matriculado). 0,5 es azar y 1 es perfecto.
- **Error:** con umbral 0,5, falla 38 de cada 100.
- **Utilidad:** está en el orden, no en acertar uno por uno.

**16. ¿Por qué log-loss para elegir?**
- Evalúa la probabilidad completa y castiga la confianza equivocada.
- El error % depende de un umbral arbitrario.

**17. ¿Por qué validación cruzada en el modelo de beca?**
- Solo hay 398 becados de entrenamiento.
- Con 5 pliegues estratificados cada uno se usa para medir, y cada pliegue conserva la proporción de pérdidas.

## Sprint 4 — Explicabilidad
**18. ¿Qué es un valor SHAP?**
- Es el aporte de cada variable a la predicción frente al promedio, repartido como en un juego cooperativo (Shapley).
- Valor base + suma de los aportes = predicción.

**19. ¿Por qué puede sumar variables en "conceptos"?**
- SHAP es aditivo, así que se pueden sumar las contribuciones de beca, descuento y valor neto.
- Además evita repartir de forma arbitraria el peso entre variables correlacionadas.

**20. ¿SHAP y LIME dan lo mismo?**
- Coinciden en el descuento y la distancia.
- LIME destaca "no tiene FOES" porque mide el **efecto de cambiar** la variable. SHAP mide **cuánto aleja del
  promedio**, y como casi nadie tiene FOES, no tenerlo no aleja.

**21. ¿Por qué la U invertida del ICFES tiene sentido?**
- Los puntajes muy altos tienen más opciones (universidades públicas, becas nacionales), así que se matriculan menos.
- Los muy bajos no acceden a beca.

**22. ¿El modelo discrimina por género?**
- El género ocupa el puesto 14 de 15 en importancia.
- **Paridad:** la brecha predicha (0,007) casi igual a la real (0,006): no la amplifica.

**23. ¿SHAP muestra las causas?**
- No: muestra lo que el modelo aprendió.
- **Ejemplo:** la edad pesa en el modelo, pero no tiene efecto en el generador; es una asociación.
- Por eso se comparó con el generador: 9 de 11 efectos coinciden.

## Sprint 5 — Validación e impacto
**24. ¿Qué son los "datos nunca vistos"?**
- La campaña 2027-1, sellada desde la Semana 1 y abierta solo en el Sprint 5.
- **Error:** 37,5%, parecido a la prueba (38,2%), así que no hubo sobreajuste.

**25. ¿De dónde salen los millones?**
- Del valor esperado: Σ (efecto en la probabilidad × precio neto del 1er semestre) − costos.
- Los supuestos tienen nombre (S-37 a S-43) y se movieron ±50%.

**26. ¿Por qué no llamar primero a los de mayor probabilidad?**
- Ya se iban a matricular: el seguimiento cambia la decisión del indeciso.
- **Supuesto:** el efecto de la llamada es 4p(1−p).

**27. ¿Qué supuesto es el más débil?**
- **Escenario 3:** la eficacia de la tutoría. Con la mitad de la eficacia, el beneficio es negativo → piloto.
- **Escenario 1:** el efecto de la llamada.

**28. Si XGBoost tuvo menos error en 2027-1, ¿por qué no lo cambió?**
- La diferencia está dentro del IC y la logística tiene mayor AUC.
- Cambiar después de ver la prueba la contamina: se elige antes y se mide después.

## Sprint 6 — Integración
**29. ¿Cómo garantiza que el script calcula igual que el entrenamiento?**
- Reutiliza las mismas funciones (`construir_caracteristicas`) y los artefactos guardados (referencias, *pipeline*,
  fondo SHAP).
- No hay una segunda versión de la lógica.

**30. ¿Cómo lo pondría en producción?**
1. Puntuar a los inscritos cada día.
2. Mostrarlo en el tablero (tablas `prediccion` y `explicacion_prediccion`).
3. Monitorear la deriva de datos.
4. Reentrenar cada campaña.

**31. ¿Qué exige la ley para usar datos reales?**
- **Ley 1581 de 2012:** autorización, finalidad, minimización y seguridad.
- El modelo se usa para orientar y apoyar, no para excluir.

## Preguntas "trampa" frecuentes
- **"¿Si el modelo falla 39%, para qué sirve?"** → Ordena: en el quintil superior se matricula el 66%; en el inferior,
  el 26%.
- **"¿Y el modelo de beca?"** → Con estos datos es débil (AUC 0,60; 64% frente a 58% en el grupo de mayor riesgo). Lo
  reporto como límite y recomiendo un piloto antes de invertir en tutorías.
- **"¿De dónde salen las direcciones?"** → Son placas reales de Catastro Bogotá (en una manzana del mismo estrato del
  aspirante) y direcciones del DANE en Sabana Centro, asignadas al azar a personas ficticias; la distancia por vías se
  estima como tramo norte-sur + oriente-occidente porque no hay un factor de rodeo colombiano publicado.
- **"¿Por qué no usó deep learning?"** → Con 2.500 casos tabulares, una red neuronal no supera a los modelos probados y
  es menos explicable. Se elige por evidencia.
- **"¿Qué haría distinto?"** → Pedir antes los datos reales a Admisiones, diseñar un experimento para medir el efecto
  de la llamada y agregar más campañas de prueba.
