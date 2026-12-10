# ROGII — Wellbore Geology Prediction

## 1. El problema

* **Qué se predice:** El valor de *True Vertical Thickness* (`tvt`) paso a paso (a lo largo del recorrido del pozo) en los puntos faltantes de pozos horizontales, identificadas en `sample_submission.csv` mediante el formato `<id_pozo>_<indice>` (por ejemplo, `000d7d20_1442`)
* **Con qué datos:** Por cada pozo se dispone de `<id>__horizontal_well.csv` (con variables de trayectoria y registro como `MD`, `X`, `Y`, `Z`, `GR` y `TVT_input`), `<id>__typewell.csv` (con `TVT`, `GR` y `Geology`) y una imagen `<id>.png`. En los archivos de prueba (`test`), las columnas disponibles en `horizontal_well` son `['MD', 'X', 'Y', 'Z', 'GR', 'TVT_input']`.
* **Métrica de evaluación:** **RMSE** (*Root Mean Squared Error*) calculado sobre `dTVT = manualTVT - predictedTVT` en todos los puntos a predecir.
* **Por qué tiene sentido la métrica:** `TVT` es una variable continua y suave a lo largo de la trayectoria del pozo. Penalizar errores cuadráticos castiga más fuerte los saltos o desviaciones grandes en la predicción de la profundidad/espesor vertical, que son justamente los errores que rompen la continuidad geológica y el guiado del pozo (*geosteering*).

## 2. Los datos

* **Estructura por grupos (pozos) y secuencia:** En `train` hay 773 pozos (con archivos `*.png`, `*__horizontal_well.csv` y `*__typewell.csv`) y en `test` aparecen los archivos de prueba correspondientes a los IDs de evaluación. Dentro de cada pozo horizontal, las filas siguen una secuencia ordenada en profundidad medida (`MD`).
* **Distribución y comportamiento de `TVT` y `TVT_input`:** En el pozo de ejemplo (`000d7d20`, 5,278 filas), `TVT_input` está presente en las primeras 1,442 filas y coincide exactamente con `TVT` (`|TVT - TVT_input| = 0.0`). A partir del índice `1442` (3,836 filas), `TVT_input` pasa a `NaN` y esos índices coinciden exactamente con los sufijos de `sample_submission.csv`. Visualmente, `TVT` sube durante la etapa de desviación y luego se estabiliza de forma suave en el tramo horizontal.
* **Valores faltantes y qué cambió en nuestro enfoque:**
  * **No eliminar filas con `TVT_input` nulo:** Borrar filas donde `TVT_input` es `NaN` eliminaría exactamente las observaciones que hay que predecir.
  * **Tratamiento selectivo de `GR` y `Geology`:** `GR` presenta tramos nulos tanto en `train` como en `test` (2,258 nulos en `000d7d20`), y `Geology` en `typewell` también tiene nulos (299 en el ejemplo). Esto nos llevó a planear imputación/interpolación o indicadores de faltante en lugar de descartar registros.
* **Diferencias entre `train` y `test`:** `hw_train` incluye 13 columnas (incluyendo la variable objetivo `TVT` y marcadores como `ANCC`, `ASTNU`, `ASTNL`, `EGFDU`, `EGFDL`, `BUDA`), mientras que `hw_test` solo expone 6 columnas (`MD`, `X`, `Y`, `Z`, `GR`, `TVT_input`). Por ello, cualquier modelo debe entrenarse usando únicamente variables disponibles en `test` y datos auxiliares (`typewell` / imagen) sin depender de columnas exclusivas de `train`.

## 3. La validación

* **Cómo separamos los datos:** La validación debe hacerse **por grupo (por pozo completo)**, nunca mezclando filas aleatorias del mismo pozo entre entrenamiento y validación, y evaluando el RMSE únicamente en las filas objetivo (`TVT_input.isna()`).
* **Por qué imita a la competencia:** En la competencia se evalúa sobre pozos/tramos ocultos donde `TVT` no está dado en las filas objetivo y solo contamos con las columnas de `test`. Validar por pozo evita fuga de información de la trayectoria del mismo pozo y refleja mejor cómo generaliza el modelo a pozos no vistos.
* **Comparación validación vs. *leaderboard* público:**

| Experimento | Modelo | Target | Features | OOF RMSE | 5-Fold RMSE (Media ± Std) | Notas / Estado |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| exp_001 | ffill_bfill_baseline | TVT | 0 | 13.7147 | 13.7004 ± 0.7600 | Línea base inicial sin features ni entrenamiento |
| exp_002 | HistGradientBoostingRegressor | TVT - last_tvt_input | 34 | 13.4758 | 13.4640 ± 0.6986 | max_iter=150, lr=0.06, max_depth=8, min_samples_leaf=100; features causales + roll25 + estadísticos del typewell |
| exp_003 | HistGradientBoostingRegressor | TVT - last_tvt_input | 49 | 13.1599 | 13.1516 ± 0.5886 | 49 features v2 válidas para test: match de TVT por GR en typewell, resumen de Geology/cuantiles, pendientes d/dMD y deltas desde last_tvt_input |
| exp_004 | HistGradientBoostingRegressor | TVT - last_tvt_input | 77 | 5.3518 | 5.3134 ± 0.6554 | Descartado para test: 77 features v3 incluyen horizontes (ANCC..BUDA) y Geology en typewell ausentes en datos/test |
| exp_005 | HistGradientBoostingRegressor | TVT - last_tvt_input | 41 | 13.1412 | 13.1257 ± 0.7774 | Modelo seleccionado (max_iter=350, lr=0.03, max_depth=12, min_samples_leaf=400, l2=1.0); válido para test |
| exp_006 | HistGradientBoostingRegressor | TVT - last_tvt_input | 71 | 13.2749 | 13.2660 ± 0.6247 | Descartado frente a exp_005 (ventanas 10/25/100, distancia MD/Z desde TVT_input, progreso del pozo y estadísticos ampliados del typewell TVT/GR) |

## 4. La línea base y la ruta de mejora

* **Línea base (`exp_001`):** Propagación causal (`ffill`/`bfill`) de `TVT_input` sin modelo de *machine learning*, modelando el residuo `TVT - last_tvt_input`. Obtuvo un **OOF RMSE de `13.7147`** (`5-fold: 13.7004 ± 0.7600`) bajo validación `5-GroupKFold` agrupada por `well_id`.
* **Ruta de mejora en validación (`5-GroupKFold`):**
  * **`exp_002` (`HistGradientBoostingRegressor` v1, 34 features):** Bajó a **OOF RMSE `13.4758`** (`5-fold: 13.4640 ± 0.6986`) al incorporar dinámicas locales de trayectoria y registros.
  * **`exp_003` (`HistGradientBoostingRegressor` v2, 49 features válidas para `test`):** Bajó a **OOF RMSE `13.1599`** (`5-fold: 13.1516 ± 0.5886`) restringiendo el origen de datos a columnas disponibles en prueba (`['MD', 'X', 'Y', 'Z', 'GR', 'TVT_input']` en *horizontal well* y `['TVT', 'GR']` en *typewell*).
  * **`exp_005c` (41 features válidas para `test`):** Mejoró el desempeño sobre las variables seguras para `test` hasta **OOF RMSE `13.1412`** (`5-fold: 13.1257 ± 0.7774`), consolidándose como el modelo final transferible a `test` y llevado a Kaggle (`13.681` y `14.774`).
* **Lo que no funcionó (y por qué se descartó):**
  * **`exp_004` (77 features incluyendo horizontes `ANCC`–`BUDA` y `Geology`):** Aunque logró `5.3518` de OOF RMSE (`5-fold: 5.3134 ± 0.6554`), dependía de columnas ausentes en `test`, por lo que se descartó para inferencia real.
  * **`exp_006` (71 features con ventanas móviles multiescala 10/25/100, distancias físicas `MD`/`Z` desde `TVT_input`, progreso en el pozo y estadísticos ampliados del *typewell*):** Subió el error a **OOF RMSE `13.2749`** (`5-fold: 13.2660 ± 0.6247`) frente a `13.1412` de `exp_005c`, por lo que se descartó y se conservó `exp_005c`.

---

## 5. El modelo final

* **Modelo:** Ensamble de 5 modelos `HistGradientBoostingRegressor` (uno por *fold* de `5-GroupKFold`, promediando predicciones en inferencia) entrenados para predecir `target_diff = TVT - last_tvt_input` sobre **41 features** válidas para `test` (y reconstruyendo `TVT` sumando `last_tvt_input`).
* **Hiperparámetros:** `max_iter=350`, `learning_rate=0.03`, `max_depth=12`, `min_samples_leaf=400`, `l2_regularization=1.0` (con `random_state=42 + fold`).
* **Cómo se eligió:** A partir de las *features* válidas para `test` (`exp_003`), se depuró el conjunto a 41 variables y se ajustó la configuración del `HistGradientBoostingRegressor` en `exp_005`, obteniendo el mejor OOF RMSE (`13.1412`) en validación por pozos sin depender de columnas faltantes en `test` y superando la ampliación posterior de `exp_006` (`13.2749`).
* **Tiempo de entrenamiento:** 13 minutos.
<img width="1456" height="397" alt="image" src="https://github.com/user-attachments/assets/7cbf01e2-712e-472f-8811-cda7f16ef2c3" />

---

## 6. El resultado

* **Puntuación del envío final (`exp_005` en Kaggle):** `13.681` y `14.774` (RMSE; menor es mejor).
*
---

## 7. Qué harían con más tiempo

* Realizar selección fina de *features* partiendo de las 41 variables de `exp_005c` y probando incorporaciones puntuales aisladas (en lugar de bloques grandes de 71 variables como en `exp_006`) para verificar si alguna variable concreta reduce el OOF RMSE por debajo de `13.1412`.
* Explorar diversidad de modelos y *blending* (combinando `HistGradientBoostingRegressor` con otro modelo de regresión no lineal o regularizado sobre las mismas *features* válidas para `test`) y analizar el error por pozo (`well_id`) para entender en qué trayectorias ocurre el mayor residuo entre `13.1412` (OOF) y `13.681` / `14.774` en `test`
* Revisar estrategias de posprocesamiento validados en `5-GroupKFold` (por ejemplo, acotamiento de saltos extremos o suavizado ligero por pozo) cuidando no introducir fuga ni degradar la generalización.

---

## 8. Equipo y uso de IA

* **Integrantes y responsabilidades:**
  * **Raul Lopez:** `exploración en 01-exploracion.ipynb, validación 5-GroupKFold y baseline, ingeniería de features y experimentos exp_001–exp_006 en 03-modelos.ipynb, ejecución en Kaggle y documentación en README.md`.
* **Uso de asistentes de IA:** Se utilizó asistencia de IA como apoyo técnico para estructurar código de ingeniería de *features* y evaluación en `5-GroupKFold`, adaptar el pipeline autocontenido al entorno de Kaggle (`/kaggle/input` y `/kaggle/working/submission.csv`), registrar experimentos en `experimentos.csv` y redactar/organizar la documentación de las libretas y este `README.md`. Toda ejecución, validación de métricas (`OOF RMSE` y puntajes de Kaggle) y decisión de conservar o descartar experimentos fue verificada y controlada en el proyecto.

---

## 9. Cómo reproducirlo

Comandos en orden desde un repositorio recién clonado hasta obtener `submission.csv` (en entorno local y en Kaggle):

```bash
# 1. Clonar el repositorio y entrar a la carpeta del proyecto
git clone <URL_DEL_REPOSITORIO>
cd <CARPETA_DEL_PROYECTO>

# 2. Crear/sincronizar el entorno virtual con uv
uv sync

# 3. Ejecutar las libretas en orden para generar partición, experimentos y predicciones locales
uv run jupyter nbconvert --to notebook --execute notebooks/01-exploracion.ipynb --inplace
uv run jupyter nbconvert --to notebook --execute notebooks/02-validacion-y-baseline.ipynb --inplace
uv run jupyter nbconvert --to notebook --execute notebooks/03-modelos.ipynb --inplace
uv run jupyter nbconvert --to notebook --execute notebooks/04-envio-final.ipynb --inplace
