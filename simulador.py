import math
import random
import sys
import time
import traceback
import tkinter as tk

from config import (DENSIDAD_PERSONALIZADA_INICIAL, ESCALA_VISUAL, FUENTE, ANGULO_INICIAL, AREA_INICIAL,
                    LIMITES_ANGULO, LIMITES_AREA)
from dibujo import DibujoMixin
from fisica import (calcular_diferencia_presion, calcular_factores_velocidad, calcular_presion_inferior,
                    calcular_presion_superior, calcular_sustentacion, calcular_velocidad_inferior,
                    calcular_velocidad_superior)
from fluidos import buscar_fluido
from geometria import GeometriaMixin
from interfaz import InterfazMixin
from temas import TEMAS
from utilidades import elegir_escala


class Simulador(InterfazMixin, GeometriaMixin, DibujoMixin):

    def __init__(self, raiz):
        self.raiz = raiz
        raiz.title("Túnel de viento virtual · Bernoulli")
        raiz.geometry("1280x780")
        raiz.minsize(560, 520)

        self.nombre_fluido = "Aire"
        self.densidad_personalizada = DENSIDAD_PERSONALIZADA_INICIAL
        self.ignorar_densidad = False
        self.configurar_fluido()
        self.valores = dict(self.iniciales)
        self.valores["densidad"] = self.fluido["densidad"]

        self.tema = TEMAS["oscuro"]
        self.animando = True
        self.ancho = self.alto = 0
        self.cuerda = self.cuerda_base = 100.0
        self.particulas = []
        self.rafagas = []
        self.fase_superior = self.fase_inferior = 0.0
        self.tiempo_anterior = time.perf_counter()
        self.widgets = []
        self.resultados = {}
        self.mostrados = {}
        self.rejilla_superior = self.rejilla_inferior = []
        self.contorno_superior = self.contorno_inferior = []
        self.contorno_referencia = []

        self.construir_barra()
        self.lienzo = tk.Canvas(raiz, highlightthickness=0, bd=0, width=900, height=500)
        self.lienzo.pack(fill="both", expand=True)
        self.lienzo.bind("<Configure>", lambda evento: self.calcular_diseno(evento.width, evento.height))
        self.recalcular()
        self.aplicar_tema()
        self.raiz.after(30, self.bucle)

    def configurar_fluido(self):
        fluido = buscar_fluido(self.nombre_fluido, self.densidad_personalizada)
        self.fluido = fluido
        self.limites = {"velocidad": (fluido["vel_min"], fluido["vel_max"]),
                        "angulo": LIMITES_ANGULO,
                        "area": LIMITES_AREA}
        self.iniciales = {"velocidad": fluido["vel_inicial"],
                          "angulo": ANGULO_INICIAL,
                          "area": AREA_INICIAL}
        self.formatos = {"velocidad": fluido["fmt_vel"],
                         "angulo": "{:.0f}°",
                         "area": "{:.1f} m²"}
        self.factor_animacion = 150.0 / fluido["vel_max"]
        presion_dinamica_maxima = 0.5 * fluido["densidad"] * fluido["vel_max"] ** 2
        self.rango_presion = elegir_escala(1.05 * presion_dinamica_maxima,
                                           [3e4, 5e4, 1e5, 2e5, 5e5, 1e6, 2e6, 5e6, 1e7, 2e7, 5e7, 1e8, 2e8, 5e8])
        self.rango_velocidad = elegir_escala(1.5 * fluido["vel_max"], [5, 10, 25, 50, 100, 250, 400, 500])

    def velocidad_visual(self):
        return self.valores["velocidad"] * self.factor_animacion

    def recalcular(self):
        velocidad = self.valores["velocidad"]
        angulo = self.valores["angulo"]
        densidad = self.valores["densidad"]
        area = self.valores["area"]
        factor_sup, factor_inf = calcular_factores_velocidad(angulo)
        presion_sup = calcular_presion_superior(velocidad, angulo, densidad)
        presion_inf = calcular_presion_inferior(velocidad, angulo, densidad)

        nuevos = dict(
            vel_sup=calcular_velocidad_superior(velocidad, angulo),
            vel_inf=calcular_velocidad_inferior(velocidad, angulo),
            pres_sup=presion_sup,
            pres_inf=presion_inf,
            dif_pres=calcular_diferencia_presion(presion_inf, presion_sup),
            sustentacion=calcular_sustentacion(densidad, velocidad, area, angulo),
            factor_sup=factor_sup,
            factor_inf=factor_inf,
        )
        if all(math.isfinite(numero) for numero in nuevos.values()):
            self.resultados = nuevos
            if not self.mostrados:
                self.mostrados = dict(nuevos)

    def actualizar_flujo(self, dt):
        velocidad = self.velocidad_visual()
        for particula in self.particulas:
            x, distancia, lado = particula
            particula[0] += velocidad * ESCALA_VISUAL * self.factor_local(x, distancia, lado) * dt
            if particula[0] > self.x_fin:
                particula[:] = self.nueva_particula(lado, en_cualquier_lugar=False)

        for rafaga in self.rafagas:
            x, y, largo, rapidez = rafaga
            rafaga[0] += velocidad * ESCALA_VISUAL * 0.9 * rapidez * dt
            if rafaga[0] - largo > self.x_fin:
                rafaga[0] = self.x_inicio - random.uniform(0, 80)
                rafaga[1] = random.uniform(18, max(30, self.alto_simulacion - 10))

        self.fase_superior += velocidad * ESCALA_VISUAL * self.resultados["factor_sup"] * dt
        self.fase_inferior += velocidad * ESCALA_VISUAL * self.resultados["factor_inf"] * dt

    def suavizar_medidores(self, dt):
        suavidad = min(1.0, dt * 7.0)
        for clave, objetivo in self.resultados.items():
            actual = self.mostrados.get(clave, objetivo)
            self.mostrados[clave] = actual + (objetivo - actual) * suavidad

    def bucle(self):
        try:
            ahora = time.perf_counter()
            dt = min(0.05, ahora - self.tiempo_anterior)
            self.tiempo_anterior = ahora
            if self.ancho < 50:
                self.calcular_diseno(self.lienzo.winfo_width(), self.lienzo.winfo_height())
            if self.ancho > 50 and self.resultados:
                if self.animando:
                    self.actualizar_flujo(dt)
                self.suavizar_medidores(dt)
                self.dibujar(ahora)
        except Exception:
            self.mostrar_error(traceback.format_exc())
        self.raiz.after(16, self.bucle)

    def mostrar_error(self, texto_error):
        print(texto_error, file=sys.stderr)
        try:
            self.lienzo.delete("all")
            self.lienzo.create_text(20, 20, anchor="nw", fill="red", font=(FUENTE, 10),
                                    text="Error en la simulación:\n" + texto_error[-600:])
        except Exception:
            pass