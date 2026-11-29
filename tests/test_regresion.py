"""Prueba 1 de especificacion_perturbaciones.md, regresión bit a bit del lazo cerrado.

Con ruido, fluctuación y perturbaciones neutras, las trayectorias de `simular_lazo` coinciden
bit a bit con las del código anterior a la introducción del ruido (casos_regresion.py).
"""

from casos_regresion import huellas, leer_referencia

from caldera.controlador import cargar_parametros_controlador


def test_01_regresion_bit_a_bit(params):
    pc = cargar_parametros_controlador(planta_nominal=params)
    assert huellas(params, pc) == leer_referencia()
