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

## Estilo de los textos

Los textos para el informe y la documentación se escriben en español. Se evitan los dos puntos, salvo cuando son estrictamente necesarios.

## Trabajo con git

Commits pequeños, uno por paso, con las pruebas corriendo en cada uno. Al terminar una tarea, subir los cambios a GitHub.
