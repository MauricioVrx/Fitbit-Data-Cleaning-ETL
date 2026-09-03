# ⌚ Fitbit Data Integrity Pipeline

**El dataset de Fitbit se contradice a sí mismo. Este pipeline lo demuestra, lo mide y lo corrige.**

🇪🇸 Español · [🇬🇧 English](README.en.md)

> [!NOTE]
> Proyecto académico **sin afiliación** con Bellabeat, Fitbit ni Google. «Bellabeat» y «Fitbit» son
> marcas de sus respectivos titulares. El caso de negocio es un ejercicio del *Google Data Analytics
> Professional Certificate*.

---

## 1. Qué encontré

Durante las fases **Prepare** y **Process** validé los datos de origen en lugar de darlos por buenos.
Aparecieron dos inconsistencias que el archivo diario preagregado del curso arrastra sin avisar:

| Hallazgo en los datos de origen | Magnitud verificada |
| :--- | ---: |
| Minutos clasificados como intensidad **«Ligera»** (valor 1) con un valor **METs de «Moderada» o «Intensa»** (> 35) | **43.419** (rango 1) · **44.036** (rango 2) |
| Horas presentes en `hourlyCalories_merged.csv` **sin ningún minuto** en el archivo por minuto | **6 horas** = 666 kcal |
| Archivos agregados que directamente **no existen** para el rango 1 | `dailyCalories`, `dailyIntensities`, `dailySteps`, `sleepDay` |

La consecuencia práctica: cualquier análisis que parta del `dailyActivity.csv` original hereda una
clasificación de intensidad que el propio dataset desmiente en decenas de miles de minutos.

## 2. Qué hice

En vez de analizar sobre los archivos preagregados, **reconstruí las agregaciones por hora y por día
desde el nivel minuto**, que es el único nivel donde el dato es de origen. Sobre esa base, la intensidad
se reclasifica a partir de los METs con umbrales explícitos, no heredados del fabricante.

## 3. Cómo lo validé

Comparo cada tabla generada contra el archivo original equivalente. **Los dos criterios de éxito son
deliberadamente opuestos**, y eso es lo que hace útil la comprobación:

| Métrica | Diferencia esperada | Original | Generado | Diferencia | ¿Cumple? |
| :--- | :--- | ---: | ---: | ---: | :---: |
| **Calorías** (control: no se corrige) | ≈ 0 | 2.152.150 | 2.151.484 | −666 (−0,03 %) | ✅ |
| **Intensidad** (corregida a propósito) | Grande y positiva | 265.969 | 318.752 | +52.783 (+19,8 %) | ✅ |

> [!TIP]
> **Las 666 calorías no son un error de agregación.** Son exactamente las 6 horas que existen en el
> archivo por hora pero no tienen ni un minuto en el archivo por minuto (todas del 12/05/2016).
> **En las 22.093 horas que sí cruzan, la diferencia es 0.**
>
> Y el +19,8 % de intensidad **es el resultado correcto**: es la corrección aplicándose. Una diferencia
> de cero habría significado que la reclasificación no funcionó.

*(Cifras del rango 12/04–12/05/2016, reproducibles en la sección 5.4 del notebook.)*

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
| **Transform · agregación** | `transform_from_minutes` recibe la función de agregación como parámetro y genera hora y día por un único camino, reutilizado por las cinco familias de datos. |
| **Load** | Se exportan los CSV por minuto, hora y día, más `dailyActivity.csv`, la fusión diaria lista para la fase *Analyze*. |

### Umbrales de intensidad

Los METs se almacenan **multiplicados por 10** en este dataset (el valor de reposo es 10).

| Intensidad | Rango METs | Tipo de actividad |
| :---: | :--- | :--- |
| 0 | METs < 15 | Sedentaria / reposo |
| 1 | 15 ≤ METs < 35 | Ligera |
| 2 | 35 ≤ METs < 60 | Moderada |
| 3 | METs ≥ 60 | Intensa |

---

## 6. Estructura del repositorio

| Ruta | Descripción | ¿En el repo? |
| :--- | :--- | :---: |
| `fitbit_minute_data_generator.ipynb` | El pipeline ETL completo | ✅ Sí |
| `environment.yml` · `requirements.txt` | Entorno reproducible | ✅ Sí |
| `data/` | **Entrada.** Descárgala de Kaggle (ver §4) | ❌ No — `.gitignore` |
| `export_data/export_<rango>/` | **Salida.** CSV por minuto, hora y día | ❌ No — se genera |
| └ `dailyActivity.csv` | Fusión diaria final, lista para *Analyze* | ❌ No — se genera |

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
| **No hay detección de uso del dispositivo** | `SedentaryMinutes` mezcla «sedentaria» con «no llevaba el reloj». El dataset no permite distinguirlo |
| **Solo 23 de 34 y 24 de 33 usuarios registraron sueño** | Cualquier análisis de sueño va sobre un subconjunto, no sobre la muestra completa |
| **Estudio observacional, sin grupo de control** | Toda relación encontrada es correlación. No sostiene ninguna afirmación causal |
| ⚠️ **Del pipeline:** hora y día se redondean a entero por separado | La suma de las 24 horas de un día puede diferir del total diario en ±1 unidad |
| ⚠️ **Del pipeline:** los días sin registro de sueño se exportan hoy como `0` | «No llevaba el reloj» y «durmió 0 minutos» son indistinguibles en `TotalMinutesAsleep`. Filtra con `SleepsInstances > 0`. Pendiente de cambiar a nulo |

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
| Lenguaje | Python 3.11 | Manipulación de datos y automatización |
| Datos | pandas | `groupby.agg`, fusiones e índices temporales |
| Cálculo | NumPy | `np.select` y `np.where` vectorizados sobre ~1,3 M de filas |
| Archivos | `os` | Creación dinámica de los directorios de salida |

---

## 10. Autor y licencia

**Mauricio Villanueva**
[LinkedIn](https://linkedin.com/in/mauricio-villanueva-rivera) ·
[Tableau](https://public.tableau.com/app/profile/mauricio.villanueva) ·
[Kaggle](https://www.kaggle.com/mvr513)

Código bajo licencia **MIT**, ver [LICENSE.MD](LICENSE.MD).
Los datos originales son **CC0 1.0** (Möbius) y **no se redistribuyen** en este repositorio.
