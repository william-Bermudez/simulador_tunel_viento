import math

from config import PRESION_ATMOSFERICA, AREA_A320, ENVERGADURA_A320


def calcular_coeficiente_sustentacion(angulo):
    if angulo <= 14.0:
        return 0.1 * (angulo + 2.0)
    return 1.6 - 0.06 * (angulo - 14.0)


def calcular_factores_velocidad(angulo):
    cl = calcular_coeficiente_sustentacion(angulo)
    factor_superior = math.sqrt(max(0.05, 1.0 + 0.65 * cl))
    factor_inferior = math.sqrt(max(0.05, 1.0 - 0.35 * cl))
    return factor_superior, factor_inferior


def calcular_velocidad_superior(velocidad, angulo):
    return velocidad * calcular_factores_velocidad(angulo)[0]


def calcular_velocidad_inferior(velocidad, angulo):
    return velocidad * calcular_factores_velocidad(angulo)[1]


def calcular_presion(velocidad_libre, velocidad_local, densidad):
    return PRESION_ATMOSFERICA + 0.5 * densidad * (velocidad_libre ** 2 - velocidad_local ** 2)


def calcular_presion_superior(velocidad, angulo, densidad):
    return calcular_presion(velocidad, calcular_velocidad_superior(velocidad, angulo), densidad)


def calcular_presion_inferior(velocidad, angulo, densidad):
    return calcular_presion(velocidad, calcular_velocidad_inferior(velocidad, angulo), densidad)


def calcular_diferencia_presion(presion_inferior, presion_superior):
    return presion_inferior - presion_superior


def calcular_sustentacion(densidad, velocidad, area, angulo):
    return 0.5 * densidad * velocidad ** 2 * area * calcular_coeficiente_sustentacion(angulo)


def calcular_alargamiento_a320():
    return ENVERGADURA_A320 ** 2 / AREA_A320


def calcular_envergadura(area):
    return math.sqrt(calcular_alargamiento_a320() * area)


def calcular_cuerda_media(area):
    return math.sqrt(area / calcular_alargamiento_a320())
