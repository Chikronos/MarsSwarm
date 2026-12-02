# MarsSwarm — guion de sustentación (15 min + 5 min de preguntas)

Completar nombre y código en la portada de la presentación y en `paper.tex` antes de entregar. El PDF actual contiene campos editables en el fuente LaTeX; compilar dos veces con `pdflatex paper.tex` desde `docs/` para actualizarlo.

## Preparación previa

- Abrir el proyecto y activar `.venv`; instalar las dependencias; probar la ventana Pygame en la computadora que se usará para exponer.
- Ejecutar `python -m pytest -q` y `python main.py --headless --policy pomdp --seed 42`.
- Abrir la presentación y tener disponible `results/pomdp_seed42.json` como respaldo. La simulación gráfica no fue verificada visualmente en el entorno de generación: no depender de una instalación de último minuto.
- Usar la semilla 42 y la configuración por defecto; no cambiar semilla durante la demostración si se quieren reproducir los resultados de ejemplo.

## Exposición

| Tiempo | Diapositiva | Idea central |
|---|---|---|
| 0:00–1:00 | 1 | Problema de decisiones cooperativas bajo incertidumbre; modelo académico, no física marciana real. |
| 1:00–2:15 | 2 | Estado real vs información local; grilla, tormentas, energía y recursos. |
| 2:15–3:30 | 3 | Matriz de variables y justificación de tres enfoques; Bayes heurística como control adicional. |
| 3:30–4:45 | 4 | AEIO, cuatro roles, motor central de simulación y decisiones descentralizadas. |
| 4:45–6:15 | 5 | Ejemplo Bayes: 2.25% → 15.57% → 59.60% → 92.19%; 85% habilita contrato. |
| 6:15–7:45 | 6 | Bellman, horizonte 5, costo de escaneo, valor de información; MDP usa MAP; capa de seguridad. |
| 7:45–9:00 | 7 | Contract Net: convocatoria, propuesta, concesión, confirmación/liberación; balizas y reasignación. |
| 9:00–10:00 | 8 | 330 episodios, semillas 42–71, mismas condiciones de referencia, métricas y dispersión. |
| 10:00–11:30 | 9 | POMDP vs reactiva; Bayes heurística gana en productividad; MDP apenas extrae. |
| 11:30–12:45 | 10 | Sensibilidad al sensor, gamma, tormentas y coordinación; negociación evita duplicados pero tiene costos. |
| 12:45–14:15 | 11 | Demo guiada. |
| 14:15–15:00 | 12 | Conclusión fundamentada y limitaciones. |

Las notas del presentador del PPTX contienen indicaciones por diapositiva. Practicar con tus propias palabras en lugar de memorizar el texto.

## Demostración en vivo

1. Ejecutar `python main.py --policy pomdp --seed 42`. Presionar `+` varias veces para alcanzar 20 turnos/s, observar los robots, tormentas, balizas y entregas.
2. Pausar con Espacio. Seleccionar un explorador con 1–3. Presionar B para cambiar al mapa de creencias y hacer clic sobre una celda de color azul o amarillo. Mostrar probabilidades que suman 1 y entropía. Explicar que el modo real es solo para el observador.
3. Mostrar última utilidad local en la parte inferior del mapa, el factor gamma y las concesiones. El valor es del último cálculo, no necesariamente de la celda actualmente inspeccionada.
4. Continuar y observar procesado. Para el caso seed 42, el JSON de referencia informa 414 unidades procesadas (192 hielo, 222 mineral), 1 perforación vacía y 69% de avance.
5. Si hay tiempo, ejecutar `python main.py --dynamic-agents` y mostrar incorporación en turno 100 y retirada en 250. Si falla la ventana, ejecutar `python main.py --headless --policy pomdp --seed 42` y mostrar métricas; no presentar la salida de consola como una prueba de la interfaz gráfica.

## Preguntas técnicas probables

**¿Por qué POMDP y no MDP?** El estado geológico está oculto. Un MDP de referencia colapsa la información a la clase MAP; POMDP conserva la distribución y evalúa el beneficio de nuevas observaciones. La seguridad y rutas se manejan fuera del submodelo de decisión.

**¿Cuál es el espacio de estados del planificador?** Tres clases geológicas de la celda actual más terminal. Estado global real incluye todas las celdas, energía, carga y agentes, pero no se resuelve globalmente. El horizonte local es 5; se enumera el árbol de observaciones con caché.

**¿Cómo funciona Bayes?** Multiplica cada prior por la verosimilitud y normaliza. Ejemplo: una lectura hielo da peso 0.8 a hielo y 0.1 a las otras clases; la evidencia consecutiva cambia las probabilidades. Cada observación tiene ID para evitar duplicar su contribución al recibir mensajes.

**¿Cuál es el rol de gamma?** Pondera recompensas futuras. Un valor mayor no garantiza mayor productividad porque el modelo local y el flujo de transporte son aproximados. Las medias procesadas fueron 371.03, 361.17 y 352.50 para 0.5, 0.9 y 0.99, respectivamente.

**¿Qué es la entropía?** Incertidumbre de una distribución, H(b)=-Σ b(s)log2 b(s). En tres clases el máximo es log2(3). Un valor cero puede ser certeza falsa, como en el agente reactivo, y no demuestra precisión.

**¿Por qué el MDP casi no produce?** Con prior bajo, MAP suele ser vacío después de una lectura incluso positiva. El modelo plenamente observable no asigna valor al escaneo repetido. El umbral de contratación bloquea extracción sin evidencia suficiente. No es una afirmación sobre todos los MDP posibles.

**¿Por qué Bayes heurística es más productiva que POMDP?** Las reglas de repetición resultaron competitivas con el horizonte 5 y la recompensa proxy. El modelo local no optimiza todo el flujo logístico. No se demostró significancia estadística. La ventaja de POMDP es representar explícitamente decisión secuencial bajo incertidumbre, no garantizar mejores resultados en cualquier configuración.

**¿Es descentralizado si hay un motor central?** Sí en decisiones y contratos: cada agente posee su memoria y máquina de estados. El motor representa el ambiente, aplica las acciones y entrega mensajes; no calcula una asignación global. El registro de membresía y bus de comunicación son abstracciones públicas.

**¿Cómo funciona Contract Net?** Un explorador responsable por celda publica CFP, extractores elegibles calculan su costo, se adjudica al menor costo y el ganador confirma. La concesión expira tras 60 turnos; si el responsable cambia o el depósito se agota se libera. No se implementa un protocolo FIPA completo.

**¿Qué aporta la estigmergia?** Un descubrimiento deposita una señal ambiental con gradiente local. Evapora 5% por turno, influye en la exploración y costo de ofertas. Se retira al agotarse el depósito. No revela directamente el estado verdadero.

**¿Qué demuestra la coordinación?** CNP y balizas eliminan perforaciones simultáneas duplicadas en esta muestra (18.30 frente a 0), pero reducen productividad media frente a la variante sin estos mecanismos. El bus de lecturas se conserva en ambas. No hay garantía universal ni se aísla el efecto individual de cada mecanismo.

**¿Es física real?** No. Cada unidad de mineral cambia temperatura sintética +0.02 °C y hielo presión +0.002 kPa. Se define objetivo de 300 unidades de cada tipo. El índice solo representa progreso computacional.

**¿Qué se mejoraría?** Modelar cantidades de recursos, ruido correlacionado, clima futuro, colisiones, redes con pérdidas, contratos que consideren congestión, horizonte y recompensas; comparar intervalos de confianza pareados. No confundir el POMDP local con un Dec-POMDP global óptimo.

## Mapa de archivos para defensa

- Bayes: `decision/belief.py`, funciones `update`, `likelihood`, `entropy`.
- Bellman y MDP: `decision/planner.py`, `pomdp_values`, `value_iteration`, `extraction_values`.
- Selección de acciones: `agents/explorer.py`, `agents/extractor.py`, `agents/drone.py`.
- Protocolo distribuido: `coordination/contract.py`, `ContractNet.tick`.
- Física, mensajes, balizas y métricas: `simulation/engine.py`.
- Reproducibilidad: `experiments/run.py`, `results/episodes.csv`, `results/summary.json`.
