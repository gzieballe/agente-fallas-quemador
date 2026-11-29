# Medición de la sección 8 (especificacion_estimacion.md v1.1)

Generado por `scripts/medicion_estimacion.py`. Python 3.14.3, numpy 2.4.3. Escenarios de desarrollo 0, 1, 2, 3, 5, episodios 0 a 9 de cada uno, con la excitación fija de la sección 8 y la creencia conservada entre episodios. Un parámetro está concentrado cuando el punto más probable de su marginal tiene al menos 0,9 de probabilidad.

## Tiempo de cómputo por actualización

Mediana 5,87 ms, percentil 95 7,59 ms, en 3000 actualizaciones de 100 pasos (30 + 30 + 1000 puntos de grilla).

## Episodios hasta concentrarse

| Escenario | $\hat\tau_F$ | $\hat\tau_A$ | $\hat\tau_H$ | $\hat\theta$ | $\hat\tau_M$ |
|---|---|---|---|---|---|
| 0 | 1 | 1 | 1 | 1 | 1 |
| 1 | 2 | 1 | 1 | 1 | 1 |
| 2 | 1 | 1 | 2 | 1 | 1 |
| 3 | 1 | 1 | 5 | 1 | 3 |
| 5 | 1 | 1 | 1 | 1 | 1 |

No concentrarse individualmente en $\hat\tau_H$ y $\hat\tau_M$ no se considera falla (decisión 3).

## Error relativo de cada mediana por episodio

Error relativo (mediana − verdadero)/verdadero, con $\theta_{\mathrm{ef}}$ como verdadero de $\theta$. Entre paréntesis, la probabilidad del punto más probable de la marginal.

### Escenario 0

Valores verdaderos: $\tau_F$ = 0,4 s, $\tau_A$ = 6,95 s, $\tau_H$ = 1,07 s, $\theta$ = 18,8 s, $\tau_M$ = 4,07 s.

| Episodio | $\hat\tau_F$ | $\hat\tau_A$ | $\hat\tau_H$ | $\hat\theta$ | $\hat\tau_M$ | $\hat\tau_H + \hat\tau_M$ |
|---|---|---|---|---|---|---|
| 1 | +4 % (1,00) | -1 % (1,00) | -44 % (1,00) | +3 % (1,00) | -2 % (1,00) | -11 % |
| 2 | +4 % (1,00) | -1 % (1,00) | -44 % (1,00) | +3 % (1,00) | -2 % (1,00) | -11 % |
| 3 | +4 % (1,00) | -1 % (1,00) | -44 % (1,00) | +3 % (1,00) | -2 % (1,00) | -11 % |
| 4 | +4 % (1,00) | -1 % (1,00) | -44 % (1,00) | +3 % (1,00) | -2 % (1,00) | -11 % |
| 5 | +4 % (1,00) | -1 % (1,00) | -44 % (1,00) | +3 % (1,00) | -2 % (1,00) | -11 % |
| 6 | +4 % (1,00) | -1 % (1,00) | -44 % (1,00) | +3 % (1,00) | -2 % (1,00) | -11 % |
| 7 | +4 % (1,00) | -1 % (1,00) | -44 % (1,00) | +3 % (1,00) | -2 % (1,00) | -11 % |
| 8 | +4 % (1,00) | -1 % (1,00) | -44 % (1,00) | +3 % (1,00) | -2 % (1,00) | -11 % |
| 9 | +4 % (1,00) | -1 % (1,00) | -44 % (1,00) | +3 % (1,00) | -2 % (1,00) | -11 % |
| 10 | +4 % (1,00) | -1 % (1,00) | -44 % (1,00) | +3 % (1,00) | -2 % (1,00) | -11 % |

### Escenario 1

Valores verdaderos: $\tau_F$ = 1,45 s, $\tau_A$ = 6,28 s, $\tau_H$ = 0,932 s, $\theta$ = 11,4 s, $\tau_M$ = 4,2 s.

| Episodio | $\hat\tau_F$ | $\hat\tau_A$ | $\hat\tau_H$ | $\hat\theta$ | $\hat\tau_M$ | $\hat\tau_H + \hat\tau_M$ |
|---|---|---|---|---|---|---|
| 1 | +2 % (0,78) | +2 % (1,00) | +29 % (0,99) | -4 % (1,00) | +2 % (0,98) | +7 % |
| 2 | +2 % (0,99) | +2 % (1,00) | +29 % (1,00) | -4 % (1,00) | +2 % (1,00) | +7 % |
| 3 | +2 % (0,97) | +2 % (1,00) | +29 % (1,00) | -4 % (1,00) | +2 % (1,00) | +7 % |
| 4 | -2 % (1,00) | +2 % (1,00) | +29 % (1,00) | -4 % (1,00) | +2 % (1,00) | +7 % |
| 5 | -2 % (0,94) | +2 % (1,00) | +29 % (1,00) | -4 % (1,00) | +2 % (1,00) | +7 % |
| 6 | -2 % (0,92) | +2 % (1,00) | +29 % (1,00) | -4 % (1,00) | +2 % (1,00) | +7 % |
| 7 | -2 % (0,90) | +2 % (1,00) | +29 % (1,00) | -4 % (1,00) | +2 % (1,00) | +7 % |
| 8 | +2 % (0,76) | +2 % (1,00) | +29 % (1,00) | -4 % (1,00) | +2 % (1,00) | +7 % |
| 9 | +2 % (1,00) | +2 % (1,00) | +29 % (1,00) | -4 % (1,00) | +2 % (1,00) | +7 % |
| 10 | +2 % (1,00) | +2 % (1,00) | +29 % (1,00) | -4 % (1,00) | +2 % (1,00) | +7 % |

### Escenario 2

Valores verdaderos: $\tau_F$ = 0,794 s, $\tau_A$ = 7,57 s, $\tau_H$ = 0,809 s, $\theta$ = 27,5 s, $\tau_M$ = 3,9 s.

| Episodio | $\hat\tau_F$ | $\hat\tau_A$ | $\hat\tau_H$ | $\hat\theta$ | $\hat\tau_M$ | $\hat\tau_H + \hat\tau_M$ |
|---|---|---|---|---|---|---|
| 1 | +4 % (0,99) | +0 % (1,00) | +48 % (0,79) | -1 % (1,00) | -5 % (0,99) | +4 % |
| 2 | +4 % (0,95) | +0 % (1,00) | +48 % (1,00) | -1 % (1,00) | -5 % (1,00) | +4 % |
| 3 | +4 % (1,00) | +0 % (1,00) | +48 % (1,00) | -1 % (1,00) | -5 % (1,00) | +4 % |
| 4 | +4 % (1,00) | +0 % (1,00) | +48 % (1,00) | -1 % (1,00) | -5 % (1,00) | +4 % |
| 5 | -3 % (0,97) | +0 % (1,00) | +48 % (1,00) | -1 % (1,00) | -5 % (1,00) | +4 % |
| 6 | -3 % (1,00) | +0 % (1,00) | +48 % (1,00) | -1 % (1,00) | -5 % (1,00) | +4 % |
| 7 | -3 % (1,00) | +0 % (1,00) | +48 % (1,00) | -1 % (1,00) | -5 % (1,00) | +4 % |
| 8 | -3 % (1,00) | +0 % (1,00) | +48 % (1,00) | -1 % (1,00) | -5 % (1,00) | +4 % |
| 9 | -3 % (1,00) | +0 % (1,00) | +48 % (1,00) | -1 % (1,00) | -5 % (1,00) | +4 % |
| 10 | -3 % (1,00) | +0 % (1,00) | +48 % (1,00) | -1 % (1,00) | -5 % (1,00) | +4 % |

### Escenario 3

Valores verdaderos: $\tau_F$ = 1,79 s, $\tau_A$ = 4,85 s, $\tau_H$ = 0,729 s, $\theta$ = 5,5 s, $\tau_M$ = 2,86 s.

| Episodio | $\hat\tau_F$ | $\hat\tau_A$ | $\hat\tau_H$ | $\hat\theta$ | $\hat\tau_M$ | $\hat\tau_H + \hat\tau_M$ |
|---|---|---|---|---|---|---|
| 1 | -2 % (0,96) | +2 % (1,00) | -18 % (0,69) | +2 % (1,00) | -2 % (0,57) | -5 % |
| 2 | -2 % (1,00) | +2 % (1,00) | -18 % (0,61) | +2 % (1,00) | -2 % (0,50) | -5 % |
| 3 | -2 % (1,00) | +2 % (1,00) | -18 % (0,51) | +2 % (1,00) | -2 % (0,92) | -5 % |
| 4 | -2 % (1,00) | +2 % (1,00) | +3 % (0,62) | +2 % (1,00) | -2 % (0,74) | -1 % |
| 5 | -2 % (1,00) | +2 % (1,00) | +3 % (0,91) | +2 % (1,00) | -2 % (0,91) | -1 % |
| 6 | -2 % (1,00) | +2 % (1,00) | +3 % (1,00) | +2 % (1,00) | -2 % (1,00) | -1 % |
| 7 | -2 % (1,00) | +2 % (1,00) | +3 % (1,00) | +2 % (1,00) | -2 % (1,00) | -1 % |
| 8 | -2 % (1,00) | +2 % (1,00) | +3 % (1,00) | +2 % (1,00) | -2 % (1,00) | -1 % |
| 9 | -2 % (1,00) | +2 % (1,00) | +3 % (1,00) | +2 % (1,00) | -2 % (1,00) | -1 % |
| 10 | -2 % (1,00) | +2 % (1,00) | +3 % (1,00) | +2 % (1,00) | -2 % (1,00) | -1 % |

### Escenario 5

Valores verdaderos: $\tau_F$ = 1,82 s, $\tau_A$ = 9,46 s, $\tau_H$ = 1 s, $\theta$ = 37 s, $\tau_M$ = 3,82 s.

| Episodio | $\hat\tau_F$ | $\hat\tau_A$ | $\hat\tau_H$ | $\hat\theta$ | $\hat\tau_M$ | $\hat\tau_H + \hat\tau_M$ |
|---|---|---|---|---|---|---|
| 1 | +0 % (1,00) | +1 % (1,00) | -40 % (1,00) | +3 % (1,00) | -19 % (1,00) | -23 % |
| 2 | +0 % (1,00) | +1 % (1,00) | -40 % (1,00) | +3 % (1,00) | -19 % (1,00) | -23 % |
| 3 | +0 % (1,00) | +1 % (1,00) | -40 % (1,00) | +3 % (1,00) | -19 % (1,00) | -23 % |
| 4 | +0 % (1,00) | +1 % (1,00) | -40 % (1,00) | +3 % (1,00) | -19 % (1,00) | -23 % |
| 5 | +0 % (1,00) | +1 % (1,00) | -40 % (1,00) | +3 % (1,00) | -19 % (1,00) | -23 % |
| 6 | +0 % (1,00) | +1 % (1,00) | -40 % (1,00) | +3 % (1,00) | -19 % (1,00) | -23 % |
| 7 | +0 % (1,00) | +1 % (1,00) | -40 % (1,00) | +3 % (1,00) | -19 % (1,00) | -23 % |
| 8 | +0 % (1,00) | +1 % (1,00) | -40 % (1,00) | +3 % (1,00) | -19 % (1,00) | -23 % |
| 9 | +0 % (1,00) | +1 % (1,00) | -40 % (1,00) | +3 % (1,00) | -19 % (1,00) | -23 % |
| 10 | +0 % (1,00) | +1 % (1,00) | -40 % (1,00) | +3 % (1,00) | -19 % (1,00) | -23 % |

## Efecto de que tau_F aprenda poco sobre la estimación de theta

Episodio 0 de cada escenario. La entrada de la cadena del oxígeno se calcula con los caudales de las medianas de $\tau_F$ y $\tau_A$ (el estimador) o con los caudales simulados con sus valores verdaderos (referencia que el agente no tiene). Sin excitación significa sin acciones del agente y con $\eta = 0$, con ruido. Entre paréntesis, la probabilidad del punto más probable; *dentro* indica si $\theta_{\mathrm{ef}}$ cae en el intervalo central de 90 %.

| Escenario | Condición | $\hat\tau_F$, error | $\hat\theta$ con medianas | $\hat\theta$ con verdaderos |
|---|---|---|---|---|
| 0 | con excitación | +4 % (1,00) | +3 % (1,00), dentro | +3 % (1,00), dentro |
| 0 | sin excitación | +34 % (0,13) | -8 % (0,42), dentro | -8 % (0,37), dentro |
| 1 | con excitación | +2 % (0,78) | -4 % (1,00), dentro | -4 % (1,00), dentro |
| 1 | sin excitación | -2 % (0,05) | -31 % (0,13), dentro | -13 % (0,19), dentro |
| 2 | con excitación | +4 % (0,99) | -1 % (1,00), dentro | -1 % (1,00), dentro |
| 2 | sin excitación | +63 % (0,04) | -1 % (0,77), dentro | -1 % (0,72), dentro |
| 3 | con excitación | -2 % (0,96) | +2 % (1,00), dentro | +2 % (1,00), dentro |
| 3 | sin excitación | -24 % (0,05) | +15 % (0,17), dentro | +15 % (0,17), dentro |
| 5 | con excitación | +0 % (1,00) | +3 % (1,00), dentro | +3 % (1,00), dentro |
| 5 | sin excitación | -16 % (0,06) | +3 % (0,87), dentro | +3 % (0,75), dentro |

## Figura

`figuras/estimacion_theta.png` muestra la marginal de $\theta$ al final de cada episodio en los cinco escenarios.
