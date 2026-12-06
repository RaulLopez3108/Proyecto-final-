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

| Experimento / Envío | Score Validación (RMSE) | *Leaderboard* Público (RMSE) | Observaciones |
| :--- | :---: | :---: | :--- |
| `exp_001_ffill` (`ffill(TVT_input)`) | `15.9099` | `15.883` | Baseline inicial en los 773 pozos de `train` |
| `[por completar envíos]` | `[por completar]` | `[por completar]` | `[por completar]` |

* **Análisis de discrepancias (si aplica):** `[Por completar una vez que tengas envíos en el leaderboard público; si hubiera diferencia notable, revisar si los pozos de test tienen distinta longitud del tramo horizontal, mayor presencia de nulos en GR o cambios de pendiente más pronunciados que el promedio de train.]`