# MarsSwarm v1.0 — Terraformación marciana multiagente

Trabajo de Topics in Computer Science. Simulador académico en Python, no modelo físico de Marte. La solución es híbrida: seguridad y navegación reactiva, planificación local MDP/POMDP, negociación distribuida y estigmergia.

## Inicio (Windows / PowerShell)

Python 3.10+ (recomendado 3.11). Abrir la carpeta que contiene `main.py` en VS Code.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Si PowerShell impide activar el entorno, usar `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` y `.\.venv\Scripts\python.exe main.py`.

| Tecla | Acción |
|---|---|
| Espacio / . | Pausa / avanzar un turno en pausa |
| + / - o flechas arriba/abajo | Velocidad |
| B | Mapa real / mapa de creencias del robot seleccionado |
| TAB / 1–7 | Seleccionar robot (TAB también permite nuevos agentes) |
| Clic | Inspeccionar probabilidades de una celda |
| H / T | Ocultar recursos / tormentas |
| R / N | Reiniciar misma semilla / nuevo escenario |
| ESC | Salir |

La vista real solo es para el observador. Gris = no escaneado; azul = hielo; amarillo = mineral; marrón = vacío probable. B = base procesadora; círculos verdes pequeños = balizas. El panel muestra energía, carga C, desgaste D, última lectura propia y actualización bayesiana. Los siete robots iniciales se distinguen por rol. La estación es autónoma con tasa fija de procesamiento.

## Ejecutar y experimentar

```powershell
python main.py --policy pomdp --seed 42
python main.py --headless --policy pomdp --seed 42 --turns 500
python main.py --headless --policy mdp --seed 42
python main.py --headless --policy reactive --seed 42
python main.py --headless --policy bayes --seed 42
python main.py --gamma 0.5 --accuracy 0.6 --storm-accuracy 0.4
python main.py --dynamic-agents
python main.py --headless --no-coordination
python -m experiments.run --episodes 30 --workers 4
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

`--dynamic-agents`: incorpora R-4 en turno 100 y retira el primer explorador activo en turno 250. `--no-coordination`: deshabilita Contract Net y balizas, conserva difusión de observaciones. `--horizon` acepta 2–6. El valor predeterminado es 5. Las políticas mantienen el mismo mundo, semilla y modelo de recompensa. El generador de tormentas es independiente; los eventos de movimiento y sensores pueden diferir por orden de acciones. Las comparaciones por gamma deben usar recompensa no descontada, pues cada gamma cambia la escala temporal.

`results/episodes.csv`: resultados individuales. `results/summary.json`: medias y desviaciones estándar muestrales. `results/experiment30.log`: progreso de experimentos. `results/pomdp_seed42.json`: ejemplo completo. `results/tests.txt`: pruebas. La latencia es orientativa (depende de hardware y concurrencia); no es idéntica entre ejecuciones. El campo de entropía es el promedio de los exploradores sobre celdas escaneadas en el episodio; certeza artificial reactiva no equivale a precisión.

## Arquitectura y decisión

- `environment/`: terreno, depósitos, clima y estado real. BFS garantiza conectividad; tormentas modifican movilidad y energía; radiación y temperatura afectan desgaste y costos.
- `agents/`: exploradores, extractores, drones y procesador. Cada móvil dispone de memoria local, batería, desgaste, carga, percepciones y función `decide()`. La capa de seguridad domina al planificador. BFS sobre el mapa conocido (celdas desconocidas transitables provisionalmente). No hay optimizador central.
- `decision/belief.py`: distribución categórica vacío/hielo/mineral. Actualización Bayes con likelihood diagonal q, fuera diagonal (1-q)/2. El agotamiento se confirma con evidencia determinista y los eventos se deduplican.
- `decision/planner.py`: `reactive` usa última lectura; `bayes` usa filtro y reglas; `mdp` aplica Value Iteration a un estado MAP (estimado a partir de Bayes), no accede al mapa verdadero; `pomdp` evalúa exactamente el árbol de observaciones de un subproblema de celda con horizonte finito (aproximación al problema global). El explorador hace un primer escaneo obligatorio, luego evalúa repetir o terminar el examen de la celda; reportar es una opción terminal ligada al umbral 85%. Se difunden lecturas incluso antes de alcanzar el umbral. En extracción, las políticas MDP/POMDP evalúan perforar o volver con carga mediante recursión de horizonte finito y una estimación de viaje; MDP emplea estado MAP. No son soluciones óptimas para el problema multiagente global. No se implementan POMCP, PBVI ni Monte Carlo: se usa enumeración exacta de tres observaciones en el submodelo, viable para horizonte 5.
- `coordination/contract.py`: Contract Net simplificado, cada robot mantiene su bandeja, propuestas y contratos. Un explorador se responsabiliza de cada celda según identificadores activos; CFP, bid, award, ack, release; plazo de oferta 3 turnos y concesión 60. Reasignación por vencimiento, agotamiento o desaparición del responsable/ganador. El bus difunde mensajes de forma confiable, sin costo de red. El registro de agentes activos es información pública del entorno. El dron activo más cercano a la celda recibe una lectura y la retransmite al resto en el siguiente turno; si no hay drones, difusión directa. No es una implementación FIPA ni una red física de radio.
- Estigmergia: balizas con gradiente Manhattan de radio 3, evaporación del 5% y eliminación al agotarse el depósito. La percepción local de balizas influye en la selección de objetivos y el costo de propuestas. La estación recibe y procesa hasta cuatro unidades de cada tipo por turno.
- `simulation/engine.py`: actualiza ambiente, recoge acciones y resuelve transiciones; registra recompensa común: +2 celda nueva, +15 descubrimiento correcto, -15 falso descubrimiento, +3 extracción, +5 entrega, +8 procesamiento, -0.5 por energía, -10 obstáculo, -15 perforación vacía, -100 batería insuficiente y -150 avería. No se premia el mero tráfico de mensajes. El planificador usa recompensas locales proxy, no la recompensa global exacta. La recompensa de evaluación no se usa para revelar depósitos a agentes.
- Terraformación: +0.02 °C por mineral, +0.002 kPa por hielo. Objetivo de 300 unidades de cada recurso, equivalente a -57 °C y 1.2 kPa a partir de -63 °C y 0.6 kPa. Índice promedio de los dos avances saturados, no una predicción científica. Metas configurables.

## Limitaciones y defensa

Co-ubicación permitida; resolución secuencial de acciones concurrentes; las creencias por celda no modelan correlaciones espaciales ni cantidades; aproximaciones de clima constante durante planificación y de recursos disponibles durante perforación. La entrega de mensajes es confiable y global; no hay radio, latencia física ni fallos de red. La incorporación dinámica se prueba para exploradores, no para todos los roles. Los resultados son descriptivos, no evidencia de superioridad universal. La interfaz se comprobó por sintaxis; Pygame no está disponible en el entorno de generación, ejecutar demo localmente antes de presentar. El informe incluye los límites y los cambios respecto de la propuesta inicial. Completar datos de autor en el informe antes de entregar.
