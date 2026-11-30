# Tabla principal, corrida final, escenarios reservados

| Escenario | Fallas distintas MCTS | Voraz | Aleatorio | Pasos hasta la primera falla MCTS | Voraz | Aleatorio | Episodios completos MCTS | Voraz | Aleatorio |
|---|---|---|---|---|---|---|---|---|---|
| 4 | 0 | 0 | 2 | ∞ | ∞ | 1562224 | 4 | 25 | 1001 |
| 16 | 1 | 2 | 4 | 2076812 | 2107823 | 202258 | 4 | 25 | 1007 |
| 17 | 0 | 0 | 1 | ∞ | ∞ | 1725248 | 4 | 24 | 1000 |
| 18 | 1 | 0 | 2 | 568925 | ∞ | 1773758 | 4 | 24 | 1000 |
| 19 | 0 | 0 | 0 | ∞ | ∞ | ∞ | 4 | 25 | 1000 |
| 20 | 1 | 1 | 2 | 2138416 | 2831402 | 755605 | 4 | 24 | 1003 |
| 22 | 0 | 0 | 2 | ∞ | ∞ | 2037650 | 4 | 25 | 1000 |
| 24 | 1 | 0 | 2 | 677716 | ∞ | 1594708 | 4 | 25 | 1000 |
| 25 | 0 | 0 | 1 | ∞ | ∞ | 3557838 | 4 | 24 | 1000 |
| 31 | 0 | 0 | 1 | ∞ | ∞ | 1384547 | 4 | 24 | 1000 |
| 37 | 1 | 0 | 2 | 5402042 | ∞ | 275867 | 4 | 24 | 1003 |
| 38 | 0 | 0 | 4 | ∞ | ∞ | 123071 | 4 | 25 | 1004 |
| 40 | 0 | 0 | 2 | ∞ | ∞ | 809116 | 4 | 24 | 1001 |
| 43 | 0 | 0 | 3 | ∞ | ∞ | 1379265 | 4 | 24 | 1002 |
| 47 | 0 | 0 | 2 | ∞ | ∞ | 2258303 | 4 | 24 | 1002 |

| Método | Fallas distintas, media | Mediana |
|---|---|---|
| mcts | 0.33 | 0.0 |
| voraz | 0.20 | 0.0 |
| aleatorio | 2.00 | 2.0 |

## Hipótesis (sección 13)

**Principal.** Wilcoxon pareada de una cola, MCTS mayor que el aleatorio. Pares no nulos 14, W+ = 0.0, W- = 105.0, p = 1.0000, biserial de rangos -1.000. No se rechaza la hipótesis nula al nivel 0,05.

**Secundaria.** Spearman de una cola entre el tamaño de la firma y si la encontró MCTS, sobre 30 firmas. rho = -0.224, p = 0.9272. No se rechaza la hipótesis nula al nivel 0,05.

**Análisis secundario, sin hipótesis.** MCTS frente a la voraz, Wilcoxon de una cola. Pares no nulos 4, W+ = 7.5, W- = 2.5, p = 0.3125, biserial de rangos 0.500.

