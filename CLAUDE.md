# Instrucciones permanentes para este repositorio

Proyecto semestral 2026 de Guillermo Zieballe Jarpa, agente de búsqueda de fallas en un controlador de quemador. Estas reglas valen para toda sesión de trabajo en este repositorio.

## Especificaciones

1. Cada etapa se implementa a partir de una especificación aprobada. Las especificaciones están en `docs/`. La de la planta es `docs/especificacion_planta.md` y la del controlador, con la extensión de la planta para el lazo cerrado, es `docs/especificacion_controlador.md`.
2. Las especificaciones no se modifican sin autorización explícita de Guillermo. Si algo las contradice o falta, se reporta y se espera una decisión.
3. Antes de escribir código de una etapa nueva, se presenta un plan y se espera aprobación.

## Notación

1. `docs/notacion.md` es la referencia única de notación. Documentos, README y figuras usan sus símbolos; el código usa los nombres de su última columna.
2. Todo símbolo nuevo se agrega a `docs/notacion.md` antes de usarse.

## Registro de uso de IA

1. Al terminar cada tarea pedida por Guillermo, agregar una fila al final de la tabla de `docs/registro_ia.md`, con la fecha, la herramienta (Claude Code y el modelo usado), la etapa, qué se pidió en palabras de Guillermo y qué se hizo, incluyendo archivos o commits afectados y las decisiones que tomó Guillermo.
2. No modificar las filas existentes, en especial las escritas por Guillermo.

## Cambios respecto al avance

Si una decisión cambia o precisa algo declarado en el avance del 19 de octubre de 2026, agregar una entrada a `docs/cambios_respecto_al_avance.md`, indicando qué decía el avance, qué se hace ahora y por qué. Si resuelve un pendiente de ese archivo, actualizar también su tabla de pendientes.

## Validez de la evaluación

Estas reglas evitan que el diseño del experimento favorezca al agente, en respuesta a la observación 3 de la profesora. Valen desde la etapa de perturbaciones en adelante.

1. Los rangos y velocidades de cambio de las perturbaciones se fijan solo a partir de su fuente física (normas, fichas técnicas, literatura), y cada valor lleva su fuente. Nunca se eligen ni se ajustan según lo que haga más fácil o más difícil encontrar fallas, ni según el desempeño de alguna búsqueda.
2. Los escenarios se dividen en un 70 % de desarrollo y un 30 % reservado. Todo ajuste de MCTS, de la búsqueda voraz y de la heurística se hace solo con los escenarios de desarrollo, con el mismo esfuerzo de ajuste para MCTS y para la búsqueda voraz. Los escenarios reservados se usan una sola vez, en la evaluación final, y no se inspeccionan antes.
3. Antes de la primera corrida de cualquier búsqueda sobre los escenarios, se congelan el menú de perturbaciones, sus rangos, los escenarios, la división de desarrollo y reservados, la definición de falla distinta y las semillas, con una etiqueta de git que Guillermo autoriza. Todo cambio posterior a esos elementos requiere autorización de Guillermo y se registra en `docs/cambios_respecto_al_avance.md`, indicando qué cambió, por qué y si ocurrió antes o después de ver resultados.
4. Si una de estas reglas entra en conflicto con una instrucción, se reporta y se espera una decisión.

## Estilo de los textos

Los textos para el informe y la documentación se escriben en español. Se evitan los dos puntos, salvo cuando son estrictamente necesarios.

## Trabajo con git

Commits pequeños, uno por paso, con las pruebas corriendo en cada uno. Al terminar una tarea, subir los cambios a GitHub.
