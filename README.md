# 🔔 Bellabeat - Data Integrity Pipeline (Procesamiento y Normalización de Datos FitBit)

## 🏆 Proyecto de Portafolio: Aseguramiento de Calidad de Datos (DQA)

Este repositorio contiene la fase de **Procesamiento de Datos (Process)** para el caso de estudio de marketing de **Bellabeat** (Google Data Analytics Professional Certificate).

El objetivo de este *pipeline* fue resolver problemas críticos de **integridad y consistencia de datos** en el conjunto de datos de seguimiento de actividad de **FitBit**, garantizando que el análisis posterior (fase **Analyze**) se realice sobre una base de datos unificada y libre de errores de conversión.

---

## 📈 1. Contexto de Negocio (Fase Ask)
El análisis forma parte de una iniciativa para la empresa Bellabeat, un fabricante de tecnología de bienestar para mujeres, con el objetivo de identificar **oportunidades de crecimiento** y desarrollar **estrategias de marketing** basadas en datos de uso de dispositivos inteligentes.

El código aquí contenido asegura que la pregunta de negocio central pueda ser respondida con datos confiables:

> **Pregunta Clave:** ¿Cómo utilizan las consumidoras los dispositivos de seguimiento de actividad, y qué tendencias pueden informar la estrategia de marketing y el desarrollo de productos de Bellabeat?

## 📊 2. Métricas Clave Habilitadas (Bridge to Analyze)

La limpieza y normalización de este código permite el cálculo riguroso de las siguientes Métricas Clave de Rendimiento (KPIs) a nivel diario y horario:

| Métrica | Propósito | Habilidad Demostrada |
| :--- | :--- | :--- |
| **Tiempo por Intensidad (Minutos)** | Medir el compromiso y los patrones de actividad de la usuaria (Sedentaria, Ligera, Moderada, Intensa). | *Recalculado vía METs* |
| **Consistencia de Uso Semanal** | Identificar la frecuencia de uso del dispositivo (usuarios activos vs. inactivos). | *Consistencia Diaria/Horaria* |
| **Correlación Sueño-Actividad** | Entender cómo los minutos de sueño afectan la actividad y gasto calórico. | *Datos de sueño y actividad fusionados* |
| **Total de Pasos Diarios Consistentes** | Base para el cálculo de distancias y objetivos de *fitness*. | *Agregado Minuto-a-Día* |

---

## ⚙️ 3. Metodología: Pipeline ETL

El script implementa un **Pipeline ETL (Extract, Transform, Load)** enfocado en la **normalización** de los datos.

### 3.1. Problemas de Integridad Resueltos
* **Inconsistencia de Conversión:** Discrepancia entre la suma de minutos y los totales preagregados por hora.
* **Falla en la Calidad de Datos (DQA):** La columna `Intensity` original no se alineaba con los umbrales fisiológicos de los `METs` (Equivalente Metabólico).

### 3.2. Proceso de Transformación (El Corazón del Código)
1.  **Extracción (Extract):** Se leen los archivos por minuto como base de la verdad.
2.  **Transformación (Transform - Corrección):**
    * **Corrección de Intensidad:** Se aplica `np.select` para reclasificar la intensidad con base en el valor `METs` (Ej: METs > 60 es Intensidad 3).
    * **Agregación Temporal:** Se utiliza la función modular `transform_from_minutes` para generar DataFrames consistentes por hora y por día, asegurando la trazabilidad.
3.  **Carga (Load):** Se exportan los archivos limpios y el archivo diario fusionado (`dailyActivity.csv`).

## 💻 4. Tecnología y Herramientas (Tech Stack)

| Componente | Herramienta/Lenguaje | Razón de Uso |
| :--- | :--- | :--- |
| **Lenguaje Principal** | Python 3.x | Automatización y manipulación de datos. |
| **Manipulación de Datos** | Pandas | Manejo de DataFrames, agrupación eficiente (`groupby`), vectorización. |
| **Computación Numérica** | NumPy | Operaciones condicionales rápidas (`np.where`, `np.select`). |
| **Gestión de Archivos** | `os` | Creación de directorios dinámicos para la salida de archivos (`export_data`). |
| **Control de Versiones** | Git / GitHub | Documentación y trazabilidad del código. |

## 📁 5. Estructura del Repositorio

| Carpeta/Archivo | Descripción |
| :--- | :--- |
| `data/` | Carpeta de entrada (debe contener los archivos CSV originales de Kaggle). |
| `export_data/` | **SALIDA.** Contiene los archivos `.csv` finales y limpios, separados por rango de fecha y nivel de agregación (`minute`, `hourly`, `daily`). |
| `dailyActivity.csv` | Archivo CSV final fusionado y limpio, listo para el análisis exploratorio (Fase **Analyze**). |
| `fitbit_minute_data_generator.ipynb` | El script central que ejecuta el pipeline ETL. |

## 🚀 6. Requisitos

### Origen de Datos
El dataset fue obtenido de Kaggle:
* **Título:** FitBit Fitness Tracker Data
* **URL:** [https://www.kaggle.com/datasets/arashnic/fitbit](https://www.kaggle.com/datasets/arashnic/fitbit)


## 🧑‍💻 7. Autor y Licencia
* **Autor:** Mauricio Villanueva
* **LinkedIn:** https://linkedin.com/in/mauricio-villanueva-rivera 
* **Tableau:** https://public.tableau.com/app/profile/mauricio.villanueva
* **Kaggle:** https://www.kaggle.com/mvr513 

### Licencia
Este proyecto está bajo la Licencia MIT.
