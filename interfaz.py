import tkinter as tk

from config import FUENTE, CONTROLES, NOMBRE_PERSONALIZADO
from fluidos import formato_densidad, nombres_de_fluidos
from temas import TEMAS
from utilidades import densidad_desde_posicion, limitar_valor, posicion_desde_densidad


class InterfazMixin:

    def registrar_widget(self, widget, tipo):
        self.widgets.append((widget, tipo))
        return widget

    def paso_del_control(self, clave):
        if clave == "velocidad":
            return self.fluido["paso_vel"]
        if clave == "area":
            return 0.1
        return 1

    def construir_barra(self):
        self.barra = self.registrar_widget(tk.Frame(self.raiz), "fondo")
        self.barra.pack(fill="x", padx=14, pady=(10, 4))
        self.controles = {}
        self.etiquetas = {}

        self.crear_selector_fluido()
        for columna, (clave, titulo) in enumerate(CONTROLES, start=1):
            self.crear_control(columna, clave, titulo)
        self.crear_campo_densidad(len(CONTROLES) + 1)
        self.crear_botones(len(CONTROLES) + 2)

    def crear_selector_fluido(self):
        marco = self.registrar_widget(tk.Frame(self.barra), "fondo")
        marco.grid(row=0, column=0, sticky="ew", padx=8)
        titulo = tk.Label(marco, text="FLUIDO", font=(FUENTE, 8, "bold"))
        self.registrar_widget(titulo, "subtexto").pack(anchor="w")

        self.variable_fluido = tk.StringVar(value=self.nombre_fluido)
        menu = tk.OptionMenu(marco, self.variable_fluido, *nombres_de_fluidos(), command=self.cambiar_fluido)
        menu.config(width=17, anchor="w")
        self.registrar_widget(menu, "menu").pack(fill="x", pady=(4, 0))

    def crear_control(self, columna, clave, titulo):
        self.barra.columnconfigure(columna, weight=1, uniform="controles")
        marco = self.registrar_widget(tk.Frame(self.barra), "fondo")
        marco.grid(row=0, column=columna, sticky="ew", padx=8)

        fila = self.registrar_widget(tk.Frame(marco), "fondo")
        fila.pack(fill="x")
        etiqueta_titulo = tk.Label(fila, text=titulo, font=(FUENTE, 8, "bold"))
        self.registrar_widget(etiqueta_titulo, "subtexto").pack(side="left")
        texto_valor = self.formatos[clave].format(self.valores[clave])
        etiqueta_valor = tk.Label(fila, text=texto_valor, font=(FUENTE, 10, "bold"))
        self.registrar_widget(etiqueta_valor, "texto").pack(side="right")
        self.etiquetas[clave] = etiqueta_valor

        minimo, maximo = self.limites[clave]
        deslizador = tk.Scale(marco, from_=minimo, to=maximo, resolution=self.paso_del_control(clave),
                              orient="horizontal", showvalue=0, sliderlength=26, width=14,
                              bd=0, highlightthickness=0)
        self.registrar_widget(deslizador, "control")
        deslizador.set(self.valores[clave])
        deslizador.config(command=lambda valor, clave=clave: self.al_cambiar_valor(clave, valor))
        deslizador.pack(fill="x")
        self.controles[clave] = deslizador

    def crear_campo_densidad(self, columna):
        self.columna_densidad = columna
        self.marco_densidad = self.registrar_widget(tk.Frame(self.barra), "fondo")

        fila = self.registrar_widget(tk.Frame(self.marco_densidad), "fondo")
        fila.pack(fill="x")
        titulo = tk.Label(fila, text="DENSIDAD", font=(FUENTE, 8, "bold"))
        self.registrar_widget(titulo, "subtexto").pack(side="left")
        self.etiqueta_densidad = tk.Label(fila, text="", font=(FUENTE, 10, "bold"))
        self.registrar_widget(self.etiqueta_densidad, "texto").pack(side="right")

        self.control_densidad = tk.Scale(self.marco_densidad, from_=0, to=100, resolution=1,
                                         orient="horizontal", showvalue=0, sliderlength=26, width=14,
                                         bd=0, highlightthickness=0)
        self.registrar_widget(self.control_densidad, "control")
        self.control_densidad.set(posicion_desde_densidad(self.densidad_personalizada))
        self.control_densidad.config(command=self.al_mover_densidad)
        self.control_densidad.pack(fill="x")

    def mostrar_campo_densidad(self, visible):
        if visible:
            self.ignorar_densidad = True
            self.control_densidad.set(posicion_desde_densidad(self.densidad_personalizada))
            self.ignorar_densidad = False
            self.mostrar_texto_densidad()
            self.marco_densidad.grid(row=0, column=self.columna_densidad, sticky="ew", padx=8)
            self.barra.columnconfigure(self.columna_densidad, weight=1, uniform="controles")
        else:
            self.marco_densidad.grid_remove()
            self.barra.columnconfigure(self.columna_densidad, weight=0, uniform="")

    def mostrar_texto_densidad(self):
        densidad = self.densidad_personalizada
        self.etiqueta_densidad.config(text=formato_densidad(densidad).format(densidad))

    def crear_botones(self, columna):
        marco = self.registrar_widget(tk.Frame(self.barra), "fondo")
        marco.grid(row=0, column=columna, padx=(8, 0))

        self.boton_animacion = tk.Button(marco, text="⏸ PAUSAR", width=10, command=self.alternar_animacion)
        self.registrar_widget(self.boton_animacion, "boton").pack(side="left", padx=3)
        boton_reiniciar = tk.Button(marco, text="↻ REINICIAR", width=11, command=self.reiniciar_simulacion)
        self.registrar_widget(boton_reiniciar, "boton").pack(side="left", padx=3)
        icono_tema = "☀" if self.tema is TEMAS["oscuro"] else "☾"
        self.boton_tema = tk.Button(marco, text=icono_tema, width=3, command=self.cambiar_tema)
        self.registrar_widget(self.boton_tema, "boton").pack(side="left", padx=3)

    def aplicar_tema(self):
        tema = self.tema
        self.raiz.configure(bg=tema["fondo"])
        for widget, tipo in self.widgets:
            if tipo == "fondo":
                widget.configure(bg=tema["fondo"])
            elif tipo in ("subtexto", "texto"):
                widget.configure(bg=tema["fondo"], fg=tema[tipo])
            elif tipo == "control":
                widget.configure(bg=tema["fondo"], troughcolor=tema["pista"], fg=tema["texto"])
            elif tipo == "boton":
                widget.configure(bg=tema["panel"], fg=tema["texto"], activebackground=tema["pista"],
                                 activeforeground=tema["texto"], relief="flat", bd=0, padx=6, pady=4,
                                 highlightthickness=0, font=(FUENTE, 9, "bold"))
            elif tipo == "menu":
                widget.configure(bg=tema["panel"], fg=tema["texto"], activebackground=tema["pista"],
                                 activeforeground=tema["texto"], relief="flat", bd=0,
                                 highlightthickness=0, font=(FUENTE, 9, "bold"))
                widget["menu"].configure(bg=tema["panel"], fg=tema["texto"], activebackground=tema["pista"],
                                         activeforeground=tema["texto"], font=(FUENTE, 9))
        self.lienzo.configure(bg=tema["simulacion"])

    def al_cambiar_valor(self, clave, valor):
        minimo, maximo = self.limites[clave]
        self.valores[clave] = limitar_valor(valor, minimo, maximo, self.iniciales[clave])
        self.etiquetas[clave].config(text=self.formatos[clave].format(self.valores[clave]))
        self.recalcular()
        if clave in ("angulo", "area") and self.ancho > 50:
            self.actualizar_ala()

    def actualizar_control_velocidad(self):
        minimo, maximo = self.limites["velocidad"]
        control = self.controles["velocidad"]
        control.config(from_=minimo, to=maximo, resolution=self.paso_del_control("velocidad"))
        control.set(self.iniciales["velocidad"])
        self.al_cambiar_valor("velocidad", self.iniciales["velocidad"])

    def cambiar_fluido(self, nombre):
        self.nombre_fluido = nombre
        self.configurar_fluido()
        self.valores["densidad"] = self.fluido["densidad"]
        self.actualizar_control_velocidad()
        self.mostrar_campo_densidad(nombre == NOMBRE_PERSONALIZADO)
        self.mostrados = dict(self.resultados)
        if self.ancho > 50:
            self.crear_particulas()

    def al_mover_densidad(self, posicion):
        if self.ignorar_densidad or self.nombre_fluido != NOMBRE_PERSONALIZADO:
            return
        self.densidad_personalizada = densidad_desde_posicion(posicion)
        self.mostrar_texto_densidad()

        limites_anteriores = self.limites["velocidad"]
        self.configurar_fluido()
        self.valores["densidad"] = self.densidad_personalizada
        if self.limites["velocidad"] != limites_anteriores:
            self.actualizar_control_velocidad()
        self.recalcular()

    def alternar_animacion(self):
        if self.animando:
            self.pausar_animacion()
        else:
            self.iniciar_animacion()

    def iniciar_animacion(self):
        self.animando = True
        self.boton_animacion.config(text="⏸ PAUSAR")

    def pausar_animacion(self):
        self.animando = False
        self.boton_animacion.config(text="▶ INICIAR")

    def reiniciar_simulacion(self):
        for clave, valor in self.iniciales.items():
            self.controles[clave].set(valor)
            self.al_cambiar_valor(clave, valor)
        self.fase_superior = self.fase_inferior = 0.0
        if self.ancho > 50:
            self.crear_particulas()
        self.iniciar_animacion()

    def cambiar_tema(self):
        pasar_a_oscuro = self.tema is TEMAS["claro"]
        self.tema = TEMAS["oscuro" if pasar_a_oscuro else "claro"]
        self.boton_tema.config(text="☀" if pasar_a_oscuro else "☾")
        self.aplicar_tema()
