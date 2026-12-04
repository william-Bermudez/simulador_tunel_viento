import math
import random

from config import PASO_REJILLA, LIMITES_AREA, AREA_A320, EXPONENTE_TAMANO


class GeometriaMixin:

    def calcular_diseno(self, ancho, alto):
        if ancho < 50 or alto < 50:
            return
        self.ancho, self.alto = ancho, alto
        self.alto_medidores = min(210, max(150, int(alto * 0.30)))
        self.alto_simulacion = alto - self.alto_medidores - 38
        self.centro_x = ancho / 2
        self.centro_y = self.alto_simulacion / 2 + 8
        self.cuerda_base = max(80, min(ancho * 0.42, (self.alto_simulacion - 110) / 1.25, 520))
        self.x_inicio = -ancho / 2 - 20
        self.x_fin = ancho / 2 + 20
        self.num_puntos = int((self.x_fin - self.x_inicio) / PASO_REJILLA) + 2
        self.actualizar_ala()
        self.crear_particulas()

    def cuerda_para_area(self, area):
        proporcion = area / LIMITES_AREA[1]
        return max(20.0, self.cuerda_base * proporcion ** EXPONENTE_TAMANO)

    def calcular_contorno(self, cuerda):
        angulo = math.radians(self.valores["angulo"])
        coseno, seno = math.cos(angulo), math.sin(angulo)
        espesor, curvatura, pos_curvatura, num_puntos = 0.13, 0.02, 0.4, 60

        superior, inferior = [], []
        for i in range(num_puntos + 1):
            x = (1 - math.cos(math.pi * i / num_puntos)) / 2
            mitad_espesor = 5 * espesor * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2
                                           + 0.2843 * x ** 3 - 0.1015 * x ** 4)
            if x < pos_curvatura:
                linea_media = curvatura / pos_curvatura ** 2 * (2 * pos_curvatura * x - x * x)
            else:
                linea_media = curvatura / (1 - pos_curvatura) ** 2 * ((1 - 2 * pos_curvatura)
                                                                     + 2 * pos_curvatura * x - x * x)
            for lista, signo in ((superior, 1), (inferior, -1)):
                px = (x - 0.3) * cuerda
                py = (linea_media + signo * mitad_espesor) * cuerda
                lista.append((px * coseno + py * seno, -px * seno + py * coseno))
        return superior, inferior

    def actualizar_ala(self):
        self.cuerda = self.cuerda_para_area(self.valores["area"])
        self.contorno_superior, self.contorno_inferior = self.calcular_contorno(self.cuerda)

        referencia_sup, referencia_inf = self.calcular_contorno(self.cuerda_para_area(AREA_A320))
        self.contorno_referencia = referencia_sup + referencia_inf[::-1]

        self.rejilla_superior = self.crear_rejilla(self.contorno_superior, max)
        self.rejilla_inferior = self.crear_rejilla(self.contorno_inferior, min)

    def crear_rejilla(self, contorno, elegir_extremo):
        rejilla = [None] * self.num_puntos
        for (xa, ya), (xb, yb) in zip(contorno, contorno[1:]):
            if xa == xb:
                continue
            primero = max(0, math.ceil((min(xa, xb) - self.x_inicio) / PASO_REJILLA))
            ultimo = min(self.num_puntos - 1, math.floor((max(xa, xb) - self.x_inicio) / PASO_REJILLA))
            for i in range(primero, ultimo + 1):
                x = self.x_inicio + i * PASO_REJILLA
                y = ya + (x - xa) / (xb - xa) * (yb - ya)
                if rejilla[i] is None or elegir_extremo(y, rejilla[i]) == y:
                    rejilla[i] = y

        x_min = min(punto[0] for punto in contorno)
        x_max = max(punto[0] for punto in contorno)
        anterior = contorno[0][1]
        for i in range(self.num_puntos):
            x = self.x_inicio + i * PASO_REJILLA
            if rejilla[i] is None:
                if x < x_min:
                    rejilla[i] = contorno[0][1] * math.exp(-(x_min - x) / (0.25 * self.cuerda))
                elif x > x_max:
                    rejilla[i] = contorno[-1][1] * math.exp(-(x - x_max) / (0.25 * self.cuerda))
                else:
                    rejilla[i] = anterior
            anterior = rejilla[i]
        return rejilla

    def altura_superficie(self, x, lado):
        rejilla = self.rejilla_superior if lado > 0 else self.rejilla_inferior
        posicion = (x - self.x_inicio) / PASO_REJILLA
        i = max(0, min(self.num_puntos - 2, int(posicion)))
        fraccion = max(0.0, min(1.0, posicion - i))
        return rejilla[i] * (1 - fraccion) + rejilla[i + 1] * fraccion

    def y_linea_corriente(self, x, distancia, lado):
        return lado * distancia + self.altura_superficie(x, lado) * math.exp(-distancia / (0.3 * self.cuerda))

    def factor_local(self, x, distancia, lado):
        factor_ala = self.resultados["factor_sup"] if lado > 0 else self.resultados["factor_inf"]
        cerca_en_x = math.exp(-(x / (0.5 * self.cuerda)) ** 2)
        cerca_en_y = math.exp(-distancia / (0.5 * self.cuerda))
        return 1 + (factor_ala - 1) * cerca_en_x * cerca_en_y

    def nueva_particula(self, lado, en_cualquier_lugar=True):
        if en_cualquier_lugar:
            x = random.uniform(self.x_inicio, self.x_fin)
        else:
            x = self.x_inicio - random.uniform(0, 40)
        distancia = self.cuerda * (0.025 + 0.75 * random.random() ** 1.6)
        return [x, distancia, lado]

    def crear_particulas(self):
        cantidad = max(25, min(55, int(self.ancho / 18)))
        self.particulas = [self.nueva_particula(lado) for lado in (1, -1) for _ in range(cantidad)]
        self.rafagas = [[random.uniform(self.x_inicio, self.x_fin),
                         random.uniform(18, max(30, self.alto_simulacion - 10)),
                         random.uniform(40, 110),
                         random.uniform(0.7, 1.4)] for _ in range(26)]
