import math

from config import AREA_A320, FUENTE, PRESION_ATMOSFERICA
from utilidades import formatear_fuerza, formatear_presion, mezclar_colores


class DibujoMixin:

    def rectangulo_redondeado(self, x1, y1, x2, y2, radio, **opciones):
        puntos = [x1 + radio, y1, x2 - radio, y1, x2, y1, x2, y1 + radio,
                  x2, y2 - radio, x2, y2, x2 - radio, y2, x1 + radio, y2,
                  x1, y2, x1, y2 - radio, x1, y1 + radio, x1, y1]
        return self.lienzo.create_polygon(puntos, smooth=True, **opciones)

    def dibujar(self, tiempo):
        self.lienzo.delete("all")
        pulso = 1.5 * math.sin(tiempo * 4)
        self.dibujar_fondo_viento()
        self.dibujar_titulo_flujo()
        self.dibujar_lineas_corriente()
        self.dibujar_particulas()
        self.dibujar_referencia_a320()
        self.dibujar_ala()
        self.dibujar_burbujas()
        self.dibujar_borde_presion(pulso)
        self.dibujar_flecha_sustentacion(pulso)
        self.dibujar_indicadores_ala()
        self.dibujar_medidores()

    def dibujar_fondo_viento(self):
        for x, y, largo, _ in self.rafagas:
            self.lienzo.create_line(self.centro_x + x - largo, y, self.centro_x + x, y,
                                    fill=self.tema["viento"], width=2, capstyle="round")

    def dibujar_titulo_flujo(self):
        velocidad = self.formatos["velocidad"].format(self.valores["velocidad"])
        densidad = self.fluido["fmt_dens"].format(self.valores["densidad"])
        flujo = "FLUJO DE %s (ρ = %s)  →  %s" % (self.nombre_fluido.upper(), densidad, velocidad)
        referencia = "REFERENCIA A320: %.1f m²" % AREA_A320
        self.lienzo.create_text(16, 14, anchor="nw", fill=self.tema["subtexto"], font=(FUENTE, 9, "bold"), text=flujo)
        self.lienzo.create_text(16, 32, anchor="nw", fill=self.tema["subtexto"], font=(FUENTE, 9, "bold"), text=referencia)

    def dibujar_linea_animada(self, lado, distancia, fase, color, grosor):
        periodo, largo_trazo = 46.0, 24.0
        inicio = self.x_inicio - periodo + (fase % periodo)
        while inicio < self.x_fin:
            a = max(inicio, self.x_inicio)
            b = min(inicio + largo_trazo, self.x_fin)
            if b - a > 1:
                puntos = []
                x = a
                while x < b:
                    puntos += [self.centro_x + x, self.centro_y - self.y_linea_corriente(x, distancia, lado)]
                    x += 8
                puntos += [self.centro_x + b, self.centro_y - self.y_linea_corriente(b, distancia, lado)]
                self.lienzo.create_line(puntos, fill=color, width=grosor, capstyle="round")
            inicio += periodo

    def dibujar_lineas_corriente(self):
        tema = self.tema
        grupos = ((1, self.fase_superior, tema["arriba"]), (-1, self.fase_inferior, tema["abajo"]))
        for lado, fase, color in grupos:
            for fraccion in (0.04, 0.11, 0.2, 0.33, 0.5):
                cerca = fraccion < 0.2
                self.dibujar_linea_animada(lado, fraccion * self.cuerda, fase,
                                           color if cerca else tema["tenue"], 2 if cerca else 1)

    def dibujar_particulas(self):
        velocidad = self.velocidad_visual()
        for x, distancia, lado in self.particulas:
            largo = 8 + self.factor_local(x, distancia, lado) * velocidad * 0.07
            x_cola = x - largo
            self.lienzo.create_line(self.centro_x + x_cola, self.centro_y - self.y_linea_corriente(x_cola, distancia, lado),
                                    self.centro_x + x, self.centro_y - self.y_linea_corriente(x, distancia, lado),
                                    fill=self.tema["arriba"] if lado > 0 else self.tema["abajo"],
                                    width=2, arrow="last")

    def dibujar_referencia_a320(self):
        if not self.contorno_referencia or abs(self.valores["area"] - AREA_A320) < 0.5:
            return
        puntos = [coordenada for x, y in self.contorno_referencia
                  for coordenada in (self.centro_x + x, self.centro_y - y)]
        self.lienzo.create_polygon(puntos, fill="", outline=self.tema["subtexto"], dash=(5, 4), width=1)
        x, y = max(self.contorno_referencia, key=lambda punto: punto[0])
        self.lienzo.create_text(self.centro_x + x + 8, self.centro_y - y, anchor="w", text="A320",
                                fill=self.tema["subtexto"], font=(FUENTE, 8, "bold"))

    def dibujar_ala(self):
        puntos = [(self.centro_x + x, self.centro_y - y)
                  for x, y in self.contorno_superior + self.contorno_inferior[::-1]]
        sombra = [coordenada for px, py in puntos for coordenada in (px + 4, py + 7)]
        forma = [coordenada for punto in puntos for coordenada in punto]
        self.lienzo.create_polygon(sombra, fill=self.tema["sombra"], outline="")
        self.lienzo.create_polygon(forma, fill=self.tema["ala"], outline=self.tema["borde_ala"], width=2)

    def dibujar_burbujas(self):
        hay_cavitacion = self.fluido["liquido"] and self.resultados["pres_sup"] < self.fluido["presion_vapor"]
        if not hay_cavitacion:
            return
        for x, distancia, lado in self.particulas:
            if lado > 0 and abs(x) < 0.45 * self.cuerda and distancia < 0.35 * self.cuerda:
                bx = self.centro_x + x
                by = self.centro_y - self.y_linea_corriente(x, distancia, lado)
                self.lienzo.create_oval(bx - 3, by - 3, bx + 3, by + 3,
                                        fill=self.tema["panel"], outline=self.tema["alerta"])

    def dibujar_borde_presion(self, pulso):
        tema = self.tema
        presion_referencia = 9600.0 * self.valores["densidad"]
        for contorno, presion in ((self.contorno_superior, self.mostrados["pres_sup"]),
                                  (self.contorno_inferior, self.mostrados["pres_inf"])):
            desviacion = (presion - PRESION_ATMOSFERICA) / presion_referencia
            color_extremo = tema["presion_alta"] if desviacion > 0 else tema["presion_baja"]
            color = mezclar_colores(tema["neutro"], color_extremo, abs(desviacion) * 1.3)
            puntos = [coordenada for x, y in contorno
                      for coordenada in (self.centro_x + x, self.centro_y - y)]
            self.lienzo.create_line(puntos, fill=color, width=6 + pulso)

    def dibujar_flecha_sustentacion(self, pulso):
        sustentacion = self.mostrados["sustentacion"]
        if abs(sustentacion) <= 1:
            return
        hacia_arriba = sustentacion > 0
        fraccion = max(0.0, min(1.0, (math.log10(abs(sustentacion)) - 2.0) / 6.0))
        largo = 26 + 80 * fraccion
        if hacia_arriba:
            y_inicio = self.centro_y - self.altura_superficie(0, 1) - 8
            y_fin = y_inicio - largo
        else:
            y_inicio = self.centro_y - self.altura_superficie(0, -1) + 8
            y_fin = y_inicio + largo
        self.lienzo.create_line(self.centro_x, y_inicio, self.centro_x, y_fin, fill=self.tema["sustentacion"],
                                width=5 + pulso, arrow="last", arrowshape=(14, 16, 7))

    def dibujar_recuadro(self, x, y, titulo, valor, color):
        self.rectangulo_redondeado(x - 66, y - 23, x + 66, y + 23, 10,
                                   fill=self.tema["panel"], outline=color, width=2)
        self.lienzo.create_text(x, y - 10, text=titulo, fill=self.tema["subtexto"], font=(FUENTE, 7, "bold"))
        self.lienzo.create_text(x, y + 8, text=valor, fill=self.tema["texto"], font=(FUENTE, 12, "bold"))

    def dibujar_indicadores_ala(self):
        tema = self.tema
        datos = self.mostrados
        y_arriba = self.centro_y - 0.46 * self.cuerda_base
        y_abajo = self.centro_y + 0.46 * self.cuerda_base
        x_velocidad = self.centro_x - 0.22 * self.cuerda_base
        x_presion = self.centro_x + 0.22 * self.cuerda_base

        if abs(datos["dif_pres"]) < 30:
            titulo_arriba = titulo_abajo = "= PRESIÓN IGUAL"
            color_arriba = color_abajo = tema["subtexto"]
        else:
            arriba_es_baja = datos["pres_sup"] < datos["pres_inf"]
            titulo_arriba = "↓ BAJA PRESIÓN" if arriba_es_baja else "↓ MAYOR PRESIÓN"
            titulo_abajo = "↑ MAYOR PRESIÓN" if arriba_es_baja else "↑ BAJA PRESIÓN"
            color_baja, color_alta = tema["presion_baja"], tema["presion_alta"]
            color_arriba = mezclar_colores(tema["neutro"], color_baja if arriba_es_baja else color_alta, 1)
            color_abajo = mezclar_colores(tema["neutro"], color_alta if arriba_es_baja else color_baja, 1)

        self.dibujar_recuadro(x_velocidad, y_arriba, "VELOCIDAD SUPERIOR",
                              "%.1f m/s" % datos["vel_sup"], tema["velocidad"])
        self.dibujar_recuadro(x_presion, y_arriba, titulo_arriba,
                              "P = " + formatear_presion(datos["pres_sup"]), color_arriba)
        self.dibujar_recuadro(x_velocidad, y_abajo, "VELOCIDAD INFERIOR",
                              "%.1f m/s" % datos["vel_inf"], tema["velocidad"])
        self.dibujar_recuadro(x_presion, y_abajo, titulo_abajo,
                              "P = " + formatear_presion(datos["pres_inf"]), color_abajo)

        for x, color in ((x_velocidad, tema["velocidad"]), (x_presion, color_arriba)):
            y_ala = self.centro_y - self.altura_superficie(x - self.centro_x, 1) - 5
            self.lienzo.create_line(x, y_arriba + 23, x, y_ala, fill=color, width=2, arrow="last")
        for x, color in ((x_velocidad, tema["velocidad"]), (x_presion, color_abajo)):
            y_ala = self.centro_y - self.altura_superficie(x - self.centro_x, -1) + 5
            self.lienzo.create_line(x, y_abajo - 23, x, y_ala, fill=color, width=2, arrow="last")

    def dibujar_medidor(self, centro_x, centro_y, radio, valor, minimo, maximo,
                        titulo, unidad, color, decimales=1):
        lienzo, tema = self.lienzo, self.tema
        fraccion = max(0.0, min(1.0, (valor - minimo) / (maximo - minimo)))
        caja = (centro_x - radio, centro_y - radio, centro_x + radio, centro_y + radio)
        grosor = max(6, radio * 0.16)

        lienzo.create_arc(caja, start=0, extent=180, style="arc", outline=tema["pista"], width=grosor)
        if fraccion > 0.003:
            lienzo.create_arc(caja, start=180 - 180 * fraccion, extent=180 * fraccion,
                              style="arc", outline=color, width=grosor)

        for marca in range(7):
            theta = math.pi * (1 - marca / 6)
            lienzo.create_line(centro_x + 0.7 * radio * math.cos(theta), centro_y - 0.7 * radio * math.sin(theta),
                               centro_x + 0.8 * radio * math.cos(theta), centro_y - 0.8 * radio * math.sin(theta),
                               fill=tema["subtexto"])

        theta = math.pi * (1 - fraccion)
        lienzo.create_line(centro_x, centro_y,
                           centro_x + 0.66 * radio * math.cos(theta), centro_y - 0.66 * radio * math.sin(theta),
                           fill=tema["texto"], width=3, capstyle="round")
        lienzo.create_oval(centro_x - 6, centro_y - 6, centro_x + 6, centro_y + 6, fill=tema["texto"], outline="")

        y_valor = centro_y + 0.34 * radio + 8
        lienzo.create_text(centro_x, y_valor, text="%.*f %s" % (decimales, valor, unidad), fill=tema["texto"],
                           font=(FUENTE, max(10, int(radio * 0.22)), "bold"))
        lienzo.create_text(centro_x, y_valor + max(16, radio * 0.26), text=titulo, fill=tema["subtexto"],
                           font=(FUENTE, max(7, int(radio * 0.12)), "bold"))

    def dibujar_medidores(self):
        tema, datos, ancho = self.tema, self.mostrados, self.ancho
        arriba = self.alto_simulacion
        radio = max(34, min(ancho / 12.5, 80, self.alto_medidores - 86))
        centro_y = arriba + 14 + radio
        self.lienzo.create_line(20, arriba + 4, ancho - 20, arriba + 4, fill=tema["pista"])

        if self.rango_presion >= 1e6:
            divisor, unidad_presion, decimales = 1e6, "MPa", 2
        else:
            divisor, unidad_presion, decimales = 1e3, "kPa", 1
        presion_min = max(0.0, PRESION_ATMOSFERICA - self.rango_presion) / divisor
        presion_max = (PRESION_ATMOSFERICA + self.rango_presion) / divisor
        vel_max = self.rango_velocidad

        self.dibujar_medidor(ancho * 0.10, centro_y, radio, datos["vel_sup"], 0, vel_max,
                             "VELOCIDAD SUPERIOR", "m/s", tema["velocidad"])
        self.dibujar_medidor(ancho * 0.28, centro_y, radio, datos["vel_inf"], 0, vel_max,
                             "VELOCIDAD INFERIOR", "m/s", tema["velocidad"])
        self.dibujar_medidor(ancho * 0.72, centro_y, radio, datos["pres_sup"] / divisor, presion_min, presion_max,
                             "PRESIÓN SUPERIOR", unidad_presion, tema["presion"], decimales)
        self.dibujar_medidor(ancho * 0.90, centro_y, radio, datos["pres_inf"] / divisor, presion_min, presion_max,
                             "PRESIÓN INFERIOR", unidad_presion, tema["presion"], decimales)

        self.dibujar_cajas_centrales(arriba)

    def dibujar_cajas_centrales(self, arriba):
        tema, datos, ancho = self.tema, self.mostrados, self.ancho
        ancho_caja = min(ancho * 0.20, 240)
        alto_caja = (self.alto_medidores - 26) / 2
        cajas = (("DIFERENCIA DE PRESIÓN", formatear_presion(datos["dif_pres"]), tema["presion"]),
                 ("SUSTENTACIÓN", formatear_fuerza(datos["sustentacion"]), tema["sustentacion"]))
        for posicion, (titulo, valor, color) in enumerate(cajas):
            y1 = arriba + 12 + posicion * (alto_caja + 6)
            self.rectangulo_redondeado(ancho / 2 - ancho_caja / 2, y1, ancho / 2 + ancho_caja / 2, y1 + alto_caja,
                                       12, fill=tema["panel"], outline=color, width=2)
            self.lienzo.create_text(ancho / 2, y1 + alto_caja * 0.28, text=titulo,
                                    fill=tema["subtexto"], font=(FUENTE, 8, "bold"))
            self.lienzo.create_text(ancho / 2, y1 + alto_caja * 0.68, text=valor, fill=tema["texto"],
                                    font=(FUENTE, max(11, min(20, int(alto_caja * 0.36))), "bold"))
