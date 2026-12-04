import math

from config import DENSIDAD_PERSONALIZADA_MIN, DENSIDAD_PERSONALIZADA_MAX


def limitar_valor(valor, minimo, maximo, valor_por_defecto):
    try:
        valor = float(valor)
    except (TypeError, ValueError):
        return valor_por_defecto
    if not math.isfinite(valor):
        return valor_por_defecto
    return max(minimo, min(maximo, valor))


def mezclar_colores(color_a, color_b, proporcion):
    proporcion = max(0.0, min(1.0, proporcion))
    canales = [int(a + (b - a) * proporcion) for a, b in zip(color_a, color_b)]
    return "#%02x%02x%02x" % tuple(canales)


def elegir_escala(valor, escalas):
    for escala in escalas:
        if escala >= valor:
            return escala
    return escalas[-1]


def formatear_presion(pascales):
    if abs(pascales) >= 1e6:
        return "%.2f MPa" % (pascales / 1e6)
    return "%.1f kPa" % (pascales / 1e3)


def formatear_fuerza(newtons):
    if abs(newtons) >= 1e9:
        return "%.2f GN" % (newtons / 1e9)
    if abs(newtons) >= 1e6:
        return "%.1f MN" % (newtons / 1e6)
    return "%.0f N" % newtons


def densidad_desde_posicion(posicion):
    proporcion = max(0.0, min(100.0, float(posicion))) / 100.0
    log_min = math.log10(DENSIDAD_PERSONALIZADA_MIN)
    log_max = math.log10(DENSIDAD_PERSONALIZADA_MAX)
    return 10 ** (log_min + proporcion * (log_max - log_min))


def posicion_desde_densidad(densidad):
    log_min = math.log10(DENSIDAD_PERSONALIZADA_MIN)
    log_max = math.log10(DENSIDAD_PERSONALIZADA_MAX)
    return 100.0 * (math.log10(densidad) - log_min) / (log_max - log_min)