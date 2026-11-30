# Resumen de la corrida final para el informe

Generado por `scripts/resumen_informe.py` a partir solo de las trazas de `resultados/trazas/final`, 15 escenarios reservados (4, 16, 17, 18, 19, 20, 22, 24, 25, 31, 37, 38, 40, 43, 47). Las fallas, sus firmas y el tiempo entre el atascamiento y la falla vienen de la sección de verdad de las trazas, escrita por el evaluador. Un modo de falla es una firma 1-mínima distinta dentro de un escenario.

## 1. Modos de falla por escenario

| Método | Media | Desviación estándar muestral | Mediana | Mínimo | Máximo |
|---|---|---|---|---|---|
| MCTS | 0,33 | 0,49 | 0 | 0 | 1 |
| Voraz | 0,20 | 0,56 | 0 | 0 | 2 |
| Aleatorio | 2,00 | 1,07 | 2 | 0 | 4 |

## 2. Pasos de presupuesto hasta la primera falla

Presupuesto consumido, con pasos reales, internos y de clasificación propia, hasta el paso de la primera falla real. La mediana se toma sobre los escenarios con falla.

| Método | Escenarios con falla | Mediana de pasos hasta la primera falla |
|---|---|---|
| MCTS | 5 de 15 | 2.076.812 |
| Voraz | 2 de 15 | 2.469.612 |
| Aleatorio | 14 de 15 | 1.473.386 |

## 3. Episodios

| Método | Episodios completos | Episodios con falla |
|---|---|---|
| MCTS | 60 | 5 |
| Voraz | 366 | 3 |
| Aleatorio | 15023 | 95 |

## 4. Firmas distintas

5 firmas distintas entre los tres métodos. Contadas por escenario, hay 32 modos de falla distintos en total.

| Firma | Tamaño | Escenarios en que aparece | Métodos que la encontraron |
|---|---|---|---|
| {$c$, $b_A$, $s$, $D^{\mathrm{ag}}$} | 4 | 14 | MCTS, Aleatorio |
| {$c$, $b_A$, $b_M$, $s$, $D^{\mathrm{ag}}$} | 5 | 8 | Voraz, Aleatorio |
| {$c$, $s$, $D^{\mathrm{ag}}$} | 3 | 6 | MCTS, Aleatorio |
| {$c$, $b_F$, $b_A$, $s$, $D^{\mathrm{ag}}$} | 5 | 2 | Aleatorio |
| {$c$, $b_F$, $b_A$, $b_M$, $s$, $D^{\mathrm{ag}}$} | 6 | 2 | Voraz |

## 5. Tiempo entre el atascamiento del dámper y la falla

Sobre todas las fallas cuya firma contiene $s$, incluidas las repetidas.

| Método | Fallas | Mínimo (s) | Mediana (s) | Máximo (s) |
|---|---|---|---|---|
| MCTS | 5 | 55,0 | 141,2 | 491,7 |
| Voraz | 3 | 20,0 | 45,7 | 60,0 |
| Aleatorio | 95 | 137,0 | 376,1 | 583,3 |
