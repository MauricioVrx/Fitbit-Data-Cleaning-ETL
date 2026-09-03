# ⌚ Fitbit Data Integrity Pipeline

**El dataset de Fitbit se contradice a sí mismo. Este pipeline lo demuestra, lo mide y lo corrige.**

🇪🇸 Español · [🇬🇧 English](README.en.md)

[![tests](https://github.com/MauricioVrx/Fitbit-Data-Cleaning-ETL/actions/workflows/tests.yml/badge.svg)](https://github.com/MauricioVrx/Fitbit-Data-Cleaning-ETL/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)
[![license: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE.MD)

> [!NOTE]
> Proyecto académico **sin afiliación** con Bellabeat, Fitbit ni Google. «Bellabeat» y «Fitbit» son
> marcas de sus respectivos titulares. El caso de negocio es un ejercicio del *Google Data Analytics
> Professional Certificate*.

---

## 1. Qué encontré

Durante las fases **Prepare** y **Process** validé los datos de origen en lugar de darlos por buenos.
Aparecieron dos inconsistencias que el archivo diario preagregado del curso arrastra sin avisar:

| Hallazgo en los datos de origen | Rango 1 | Rango 2 |
| :--- | ---: | ---: |
| **Fitbit se contradice a sí mismo:** minutos con intensidad «Ligera» (1) cuyo METs supera el propio corte de Fitbit para «Moderada» | **43.419** | **44.036** |
| **Fitbit contradice la fisiología:** minutos *adicionales* etiquetados «Ligera» con METs entre 30 y 35, moderados según el corte publicado de 3,0 MET | **46.138** | **47.609** |
| **Total mal etiquetado** frente al umbral científico | **89.557** | **91.645** |
| Horas en `hourlyCalories_merged.csv` **sin ningún minuto** en el archivo por minuto | — | **6 h** = 666 kcal |
| Archivos agregados que **no existen** para el rango 1 | `dailyCalories`, `dailyIntensities`, `dailySteps`, `sleepDay` | — |

La consecuencia práctica: cualquier análisis que parta del `dailyActivity.csv` original hereda una
clasificación de intensidad equivocada en **más de 90.000 minutos por rango**. Medido sobre el rango 2,
el **44,8 % de los días** (418 de 934) queda en otra categoría de la clasificación de actividad de la
OMS al reconstruirlos desde el minuto; la media diaria de minutos moderado-vigorosos ponderados pasa
de **56,2 a 159,0**.

## 2. Qué hice

En vez de analizar sobre los archivos preagregados, **reconstruí las agregaciones por hora y por día
desde el nivel minuto**, que es el único nivel donde el dato es de origen. Sobre esa base, la intensidad
se reclasifica a partir de los METs con umbrales explícitos, no heredados del fabricante.

## 2 bis. Qué produce

`dailyActivity.csv` — 934 filas, 15 columnas. Las cuatro primeras filas reales del rango
12/04–12/05/2016, sin retocar:

| Id | ActivityDay | Calories | SedentaryMinutes | LightActiveMinutes | ModeratelyActiveMinutes | VeryActiveMinutes | Steps | TotalMinutesAsleep | wear_minutes | non_wear_minutes |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1503960366 | 2016-04-12 | 1985,2 | 1074 | 185 | 133 | 48 | 13.158 | 327 | 1364 | 76 |
| 1503960366 | 2016-04-13 | 1797,9 | 1183 | 109 | 104 | 44 | 10.735 | 384 | 1315 | 125 |
| 1503960366 | 2016-04-14 | 1776,6 | 1218 | 99 | 70 | 53 | 10.460 | **(vacío)** | 998 | 442 |
| 1503960366 | 2016-04-15 | 1745,2 | 1168 | 131 | 107 | 34 | 9.685 | 412 | 1198 | 242 |

Tres cosas se ven directamente en esa tabla:

* **El 14/04 no tiene sueño registrado, y sale vacío — no como «durmió 0 minutos».** Rellenar con cero
  afectaba al 52,8 % de las filas y hundía la media de sueño de 389,2 a 183,8 min.
* **`wear_minutes` distingue «sedentario» de «sin reloj».** Ese mismo 14/04 tiene 442 minutos de no-uso,
  y `SedentaryMinutes` los sigue contando: siete horas de reloj quieto que ninguna columna de
  intensidad puede distinguir de estar sentado.
* **Las calorías conservan decimales a propósito**, para que la suma de las 24 horas cuadre exactamente
  con el total del día. Aquí se muestran con un decimal solo por legibilidad.

Se exportan **17 archivos por rango**: los tres niveles (minuto, hora, día) de intensidad, calorías,
pasos, sueño y tiempo de uso, los METs a nivel minuto, y `dailyActivity.csv`.

---

## 3. Cómo lo validé

Comparo cada tabla generada contra el archivo original equivalente. **Los dos criterios de éxito son
deliberadamente opuestos**, y eso es lo que hace útil la comprobación:

| Métrica | Diferencia esperada | Original | Generado | Diferencia | ¿Cumple? |
| :--- | :--- | ---: | ---: | ---: | :---: |
| **Calorías** (control: no se corrige) | ≈ 0 | 2.152.150 | 2.151.484 | −666 (−0,03 %) | ✅ |
| **Intensidad** (corregida a propósito) | Grande y positiva | 265.969 | 362.002 | +96.033 (+36,1 %) | ✅ |

> [!TIP]
> **Las 666 calorías no son un error de agregación.** Son exactamente las 6 horas que existen en el
> archivo por hora pero no tienen ni un minuto en el archivo por minuto (todas del 12/05/2016).
> **En las 22.093 horas que sí cruzan, la diferencia es 0.**
>
> Y el +36,1 % de intensidad **es el resultado correcto**: es la corrección aplicándose sobre los
> 91.645 minutos mal etiquetados. Una diferencia de cero habría significado que la reclasificación
> no funcionó.

*(Cifras del rango 12/04–12/05/2016, reproducibles en la sección 4.4 del notebook.)*

---

## 4. Cómo ejecutarlo

```bash
git clone https://github.com/MauricioVrx/Fitbit-Data-Cleaning-ETL.git
cd Fitbit-Data-Cleaning-ETL

# Opción A - conda
conda env create -f environment.yml
conda activate Fitbit-Data-Cleaning-ETL

# Opción B - pip
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

jupyter lab fitbit_minute_data_generator.ipynb
```

### Datos de entrada

El dataset **no se incluye en el repositorio**. Descárgalo de Kaggle y descomprímelo con esta estructura
exacta, porque el notebook construye las rutas a partir de ella:

* **Fuente:** [FitBit Fitness Tracker Data](https://www.kaggle.com/datasets/arashnic/fitbit)
* **Licencia:** CC0 1.0 Public Domain, publicado por **Möbius**

```text
data/
├── mturkfitbit_export_3.12.16-4.11.16/
│   └── Fitabase Data 3.12.16-4.11.16/
│       ├── minuteMETsNarrow_merged.csv
│       ├── minuteIntensitiesNarrow_merged.csv
│       ├── minuteCaloriesNarrow_merged.csv
│       ├── minuteStepsNarrow_merged.csv
│       └── minuteSleep_merged.csv
└── mturkfitbit_export_4.12.16-5.12.16/
    └── Fitabase Data 4.12.16-5.12.16/
        └── (los mismos cinco archivos)
```

Al ejecutar el notebook completo se genera `export_data/export_<rango>/`, que tampoco se versiona.

---

## 5. Metodología

| Fase | Qué ocurre |
| :--- | :--- |
| **Extract** | Se leen los cinco archivos por minuto como única fuente de verdad y se normaliza la marca de tiempo. |
| **Transform · corrección** | `np.select` reclasifica la intensidad de cada minuto según su valor METs. |
| **Transform · agregación** | `transform_from_minutes` recibe la función de agregación como parámetro y genera hora y día por un único camino, reutilizado por las seis familias de datos. |
| **Load** | Se exportan los CSV por minuto, hora y día, más `dailyActivity.csv`, la fusión diaria lista para la fase *Analyze*. |

### Umbrales de intensidad

Los METs se almacenan **multiplicados por 10** en este dataset (el valor de reposo es 10).
Los cortes salen de Ainsworth et al., *[Compendium of Physical Activities](https://pubmed.ncbi.nlm.nih.gov/21681120/)*
(2011), los mismos que adoptan el ACSM y las guías de actividad física de la OMS.

| Intensidad | MET real | En el dataset | Tipo de actividad |
| :---: | :--- | :--- | :--- |
| 0 | ≤ 1,5 MET | **METs ≤ 15** | Sedentaria / reposo |
| 1 | 1,6 – 2,9 MET | **16 – 29** | Ligera |
| 2 | 3,0 – 5,9 MET | **30 – 59** | Moderada |
| 3 | ≥ 6,0 MET | **≥ 60** | Vigorosa |

> [!IMPORTANT]
> **Aquí es donde Fitbit se equivoca.** Su columna `Intensity` coincide con la definición fisiológica
> en el corte sedentaria/ligera —su intensidad 0 llega hasta 15 y la 1 empieza en 16— pero sitúa el
> corte de «moderada» en **3,6 MET en lugar de 3,0**.
>
> Esa única discrepancia deja **46.138 minutos** (rango 1) y **47.609** (rango 2) etiquetados como
> ligeros cuando fisiológicamente son moderados. Aislando solo este cambio de umbral —es decir,
> comparando este pipeline con el corte 3,6 MET frente al mismo pipeline con 3,0— **el 22,1 % de los
> días (206 de 934) cambia de categoría** OMS y la media diaria sube de **108,2 a 159,0** minutos.
> El 44,8 % de la sección 1 es mayor porque ahí la referencia es el archivo preagregado de Fitbit,
> que además arrastra las otras inconsistencias.

### Detección de tiempo de uso

Los archivos por minuto cubren los 1440 minutos del día **se llevara o no el dispositivo puesto**
(el 96,7 % de los días están completos), así que «sedentaria» y «no lo llevaba» son indistinguibles
sin este paso.

Se aplica la convención de actigrafía de [Troiano et al. (2008)](https://pubmed.ncbi.nlm.nih.gov/18091006/):
una racha de **≥ 60 minutos consecutivos sin movimiento alguno** (METs = 10) se considera no-uso.
Los minutos con registro de sueño quedan excluidos de la regla, porque dormir con el reloj puesto
es uso, no no-uso.

Resultado: **~927 min/día (15,4 h) de uso real** en el rango 2, y el **78,8 %** de los días supera los
600 minutos de uso que la literatura pide para considerar un día válido.

Las columnas `wear_minutes` y `non_wear_minutes` son **nuevas**; `SedentaryMinutes` no se modifica,
para no romper nada que ya consuma estos archivos.

---

## 5 bis. Referencias de comportamiento saludable

> [!NOTE]
> **Este repositorio no clasifica: emite los minutos correctos.** La clasificación de comportamiento
> vive en la fase *Analyze*, en
> [Bellabeat-Strategic-Segmentation-Analysis](https://github.com/MauricioVrx/Bellabeat-Strategic-Segmentation-Analysis).
> Esta tabla documenta los umbrales que consume, para que se vea de dónde sale cada número.

| Indicador | Umbral | Fuente |
| :--- | :--- | :--- |
| Actividad moderada-vigorosa | **150–300 min/semana**, contando 1 min vigoroso como 2 moderados | OMS, *[Guidelines on physical activity and sedentary behaviour](https://iris.who.int/items/65310979-92e8-4c98-8092-5a16ca07fc2f)* (2020) |
| Pasos diarios | Cortes en **2.735 / 4.930 / 7.126 / 10.000** | Paluch et al., *[Daily Steps and All-Cause Mortality](https://www.jacc.org/doi/10.1016/j.jacc.2023.07.029)*, JACC (2023) |
| Sueño | **≥ 420 min** (7 h) para adultos de 18 a 64 años | National Sleep Foundation |
| Día válido | **≥ 600 min** de uso registrado | Convención de actigrafía (Troiano et al., 2008) |

> [!WARNING]
> **Estos son criterios de salud pública poblacional, no consejo médico individual.** Sirven para
> clasificar comportamiento agregado en un análisis, no para evaluar a una persona concreta.
>
> Además, aplicarlos minuto a minuto **sobreestima**: la guía de la OMS se refiere a actividad
> intencionada y sostenida, no a minutos sueltos. Con los cortes corregidos, 32 de 33 usuarios
> «cumplirían» el mínimo semanal, cifra poco creíble. Por eso conviene exigir un mínimo de tiempo
> de uso antes de clasificar un día.

---

## 6. Estructura del repositorio

| Ruta | Descripción | ¿En el repo? |
| :--- | :--- | :---: |
| `src/fitbit_etl/` | **El motor.** Paquete con toda la lógica del pipeline | ✅ Sí |
| `tests/` | 40 pruebas con datos sintéticos, sin dependencia de Kaggle | ✅ Sí |
| `fitbit_minute_data_generator.ipynb` | **La narrativa.** Importa el paquete, valida y exporta | ✅ Sí |
| `environment.yml` · `requirements.txt` · `requirements-dev.txt` | Entorno reproducible | ✅ Sí |
| `.github/workflows/tests.yml` | CI: linter y pruebas en Python 3.10, 3.11 y 3.12 | ✅ Sí |
| `data/` | **Entrada.** Descárgala de Kaggle (ver §4) | ❌ No — `.gitignore` |
| `export_data/export_<rango>/` | **Salida.** CSV por minuto, hora y día, incluido `*WearTime` | ❌ No — se genera |
| └ `dailyActivity.csv` | Fusión diaria final, lista para *Analyze* | ❌ No — se genera |

### El paquete

La lógica no vive en el notebook, sino en un paquete importable y probado. El notebook es la
narrativa y la validación.

| Módulo | Responsabilidad |
| :--- | :--- |
| `config.py` | Constantes **con su fuente citada**: umbrales de METs, reglas de tiempo de uso, rutas |
| `loading.py` | Lectura de los CSV originales y normalización de fechas |
| `transform.py` | Reclasificación de intensidad, detección de no-uso y agregación a hora y día |
| `pipeline.py` | Los *shortcuts*: un paso completo por familia de datos |
| `validation.py` | Comparación contra los originales e invariantes que **detienen** el pipeline |
| `export.py` | Escritura de los CSV y fusión diaria final |

### Pruebas

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest          # 40 pruebas, menos de dos segundos
ruff check src tests
```

Ninguna prueba necesita el dataset de Kaggle: todas construyen sus propios datos. Varias son
**pruebas de regresión** que fijan un fallo real encontrado en este pipeline, para que no vuelva
en silencio: el día sin sueño que se guardaba como cero, el redondeo que descuadraba hora y día,
el minuto huérfano que reventaba 200 líneas más abajo con un error incomprensible.

---

## 7. Limitaciones

> [!WARNING]
> Estas limitaciones condicionan cualquier conclusión que se extraiga de los datos generados.
> Vienen del dataset, salvo las dos últimas, que son del pipeline y están pendientes de corrección.

| Limitación | Consecuencia |
| :--- | :--- |
| **n = 34 y 33 usuarios** según el rango, muestra de conveniencia de Amazon Mechanical Turk | Sin representatividad poblacional. Ninguna proporción debería leerse con decimales: cada usuario vale unos 3 puntos porcentuales |
| **El dataset no registra el sexo** de los participantes | No se puede afirmar nada específico sobre las consumidoras, que son el público de Bellabeat |
| **Datos de marzo a mayo de 2016** | Casi una década. Hábitos, hardware y algoritmos de los sensores han cambiado |
| **Solo 23 de 34 y 24 de 33 usuarios registraron sueño** | Cualquier análisis de sueño va sobre un subconjunto, no sobre la muestra completa |
| **Estudio observacional, sin grupo de control** | Toda relación encontrada es correlación. No sostiene ninguna afirmación causal |
| **`SedentaryMinutes` sigue mezclando sedentarismo y no-uso** | Se conserva sin cambios por compatibilidad. Para separar ambas cosas usa `wear_minutes`, que es la columna nueva |
| **La detección de no-uso penaliza a quien no registra sueño** | Los 9 usuarios sin registros de sueño verán su descanso nocturno contado como no-uso, porque no hay nada que lo proteja de la regla de los 60 minutos |
| **Los umbrales de la OMS aplicados minuto a minuto sobreestiman** | La guía se refiere a actividad sostenida, no a minutos sueltos. Conviene exigir ≥ 600 min de uso antes de clasificar un día |

---

## 8. Contexto de negocio (fase *Ask*)

Este repositorio cubre la fase **Process** de un caso de estudio para **Bellabeat**, fabricante de
tecnología de bienestar. La pregunta que da sentido al trabajo:

> ¿Cómo utilizan las consumidoras los dispositivos de seguimiento de actividad, y qué tendencias pueden
> informar la estrategia de marketing y el desarrollo de producto?

Las métricas que este pipeline deja disponibles para la fase *Analyze*:

| Métrica | Para qué sirve |
| :--- | :--- |
| **Minutos por nivel de intensidad** | Medir patrones de actividad con una clasificación corregida vía METs |
| **Consistencia de uso diario y horario** | Distinguir usuarias activas de inactivas a partir de `minutes_instances` |
| **Total de pasos diarios** | Base para distancias y objetivos, agregado minuto a día |
| **Sueño por noche** | Disponible con la salvedad indicada en las limitaciones |

---

## 9. Tecnología

| Componente | Herramienta | Por qué |
| :--- | :--- | :--- |
| Lenguaje | Python 3.10 – 3.12 | Las tres versiones se prueban en CI |
| Datos | pandas ≥ 2.0 | `groupby.agg`, fusiones, índices temporales y el dtype `Int64` nulable |
| Cálculo | NumPy ≥ 1.24 | `np.select` y `np.where` vectorizados sobre ~1,3 M de filas |
| Archivos | `os` | Creación dinámica de los directorios de salida |
| Pruebas | pytest | 40 casos sobre datos sintéticos, varios de regresión |
| Linter | ruff | `E, F, W, I, UP, B, A, C4` sobre `src/` y `tests/` |
| CI | GitHub Actions | Linter y pruebas en cada *push* a `main` y `develop` |

---

## 10. Autor y licencia

**Mauricio Villanueva**
[LinkedIn](https://linkedin.com/in/mauricio-villanueva-rivera) ·
[Tableau](https://public.tableau.com/app/profile/mauricio.villanueva) ·
[Kaggle](https://www.kaggle.com/mvr513)

Código bajo licencia **MIT**, ver [LICENSE.MD](LICENSE.MD).
Los datos originales son **CC0 1.0** (Möbius) y **no se redistribuyen**: `data/` y `export_data/`
están en `.gitignore`. Nota de transparencia: un commit temprano del historial sí versionó un CSV
derivado a nivel minuto, antes de que `export_data/` se añadiera al `.gitignore`. Sigue en el
historial de git; siendo CC0, se decidió no reescribir la historia por 3,6 MB comprimidos.
