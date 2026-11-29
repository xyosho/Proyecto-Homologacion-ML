# Justificación conceptual — Sprint 6 (BORRADOR)

> ⚠️ **Borrador de apoyo.** Reescríbalo con sus propias palabras. La pregunta típica de la sustentación es: "¿cómo
> llevaría esto a producción en la Universidad?".

## 1. Del cuaderno al producto: reproducibilidad
- **Un modelo útil es más que un archivo con coeficientes.** Es la cadena completa:
  1. Los datos de entrada.
  2. Las mismas transformaciones que se usaron al entrenar.
  3. El modelo.
  4. La explicación.
  5. La acción sugerida.
- **Si en producción se calculan las variables de otra forma**, el modelo recibe datos distintos de los que aprendió
  (**training-serving skew**) y se equivoca sin avisar.
- **Por eso el script no reescribe ningún cálculo.** Usa `construir_caracteristicas` (Sprint 2) con las referencias
  ajustadas en entrenamiento, el *pipeline* guardado (Sprint 3) y el mismo fondo SHAP (Sprint 4).
- **Los artefactos** (`.joblib`) congelan lo aprendido: el mismo aspirante da siempre la misma respuesta.

## 2. Contrafactual: el efecto de la beca
- El script predice dos veces al mismo aspirante: con su beca y sin ella. La diferencia (+19 puntos en el ejemplo) es
  un **contrafactual del modelo**: "¿qué predice el modelo si solo cambia la beca?".
- **No es un efecto causal demostrado.** Es lo que el modelo aprendió de los datos. En los datos sintéticos coincide con
  la causa (el generador tiene β = 3,0 del descuento); con datos reales habría que validarlo con un experimento.

## 3. Ciclo de vida del modelo en la Universidad
1. **Entrenar** con las campañas cerradas, como en los sprints 2 y 3.
2. **Usar** durante la campaña: el script o el tablero puntúan a cada inscrito.
3. **Monitorear:**
   - **Deriva de datos:** ¿cambió el perfil de los inscritos? Por ejemplo, otra distribución del ICFES o un canal
     nuevo.
   - **Deriva del concepto:** ¿cambió la relación entre las variables y la matrícula? Por ejemplo, una nueva política
     de becas.
4. **Reentrenar** cada campaña, con la nueva campaña como prueba. Es el mismo esquema temporal de este proyecto.

## 4. Ética, equidad y datos personales
- **Ley 1581 de 2012 (Habeas Data):** los datos de aspirantes son personales. Un uso real exige:
  - autorización para el tratamiento;
  - finalidad clara (orientar la captación, no excluir);
  - minimización (las tablas analíticas no tienen nombres ni documentos).
- **Uso del modelo:** debe **ayudar**, no **excluir**. Una probabilidad baja significa "ofrezca información sobre
  becas y FOES", no "no lo atienda". Las recomendaciones del script siguen esa idea.
- **Equidad:**
  - El género no domina y no se amplifican brechas (Sprint 4).
  - El estrato y la distancia sí pesan. Usarlos para **ofrecer apoyos** (transporte, FOES) es una decisión
    institucional positiva; usarlos para descartar no lo sería.
- **Transparencia:** cada predicción trae sus 3 razones, y el informe declara que los datos son de prueba.

## 5. Comunicar a directivas
- **Primero la decisión y después el método:** "¿a quién llamar?, ¿cuánto se gana?, ¿qué riesgo hay?".
- **Cifras con su incertidumbre:** intervalos de confianza, sensibilidad y supuestos con nombre.
- **Límites dichos sin rodeos:** datos sintéticos, efecto de la llamada supuesto y una sola campaña de prueba.

## Preguntas de control
1. ¿Qué es el training-serving skew y cómo lo evita el script?
2. ¿Qué es un contrafactual? ¿Por qué el "+19 puntos con la beca" no prueba que la beca cause la matrícula?
3. ¿Qué es la deriva de datos? Dé un ejemplo en la Universidad.
4. ¿Cada cuánto reentrenaría el modelo y cómo lo evaluaría?
5. ¿Qué exige la Ley 1581 de 2012 para usar este modelo con datos reales?
6. ¿Cómo evitaría que el modelo se use para excluir aspirantes de estrato bajo?
