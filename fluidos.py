from config import NOMBRE_PERSONALIZADO

VELOCIDADES_A320 = dict(vel_inicial=230.0, vel_min=55.0, vel_max=240.0, paso_vel=1, fmt_vel="{:.0f} m/s")

FLUIDOS = {
    "Aire": dict(densidad=1.225, fmt_dens="{:.3f} kg/m³",
                 presion_vapor=0.0, liquido=False, **VELOCIDADES_A320),
    "Helio": dict(densidad=0.166, fmt_dens="{:.3f} kg/m³",
                  presion_vapor=0.0, liquido=False, **VELOCIDADES_A320),
    "Dióxido de carbono": dict(densidad=1.84, fmt_dens="{:.2f} kg/m³",
                               presion_vapor=0.0, liquido=False, **VELOCIDADES_A320),
    "Agua": dict(densidad=1000.0, fmt_dens="{:.0f} kg/m³",
                 presion_vapor=2339.0, liquido=True, **VELOCIDADES_A320),
    "Agua de mar": dict(densidad=1025.0, fmt_dens="{:.0f} kg/m³",
                        presion_vapor=2339.0, liquido=True, **VELOCIDADES_A320),
    "Aceite de motor": dict(densidad=880.0, fmt_dens="{:.0f} kg/m³",
                            presion_vapor=0.0, liquido=True, **VELOCIDADES_A320),
    "Mercurio": dict(densidad=13534.0, fmt_dens="{:.0f} kg/m³",
                     presion_vapor=0.17, liquido=True, **VELOCIDADES_A320),
    "Glicerina": dict(densidad=1261.0, fmt_dens="{:.0f} kg/m³",
                      presion_vapor=0.0, liquido=True, **VELOCIDADES_A320),
}


def nombres_de_fluidos():
    return list(FLUIDOS.keys()) + [NOMBRE_PERSONALIZADO]


def formato_densidad(densidad):
    if densidad < 10:
        return "{:.2f} kg/m³"
    if densidad < 100:
        return "{:.1f} kg/m³"
    return "{:.0f} kg/m³"


def crear_fluido_personalizado(densidad):
    return dict(densidad=densidad, fmt_dens=formato_densidad(densidad), presion_vapor=0.0,
                liquido=densidad >= 500, **VELOCIDADES_A320)


def buscar_fluido(nombre, densidad_personalizada):
    if nombre == NOMBRE_PERSONALIZADO:
        return crear_fluido_personalizado(densidad_personalizada)
    return FLUIDOS[nombre]