"""
Módulo: Guía del Examen Final (III Corte).
Tema: los 131 numerales de la guía precargados, una ruleta para practicar la
      defensa, cronómetro de 5/10 min y la solución explicada paso a paso, con
      un botón para abrir cada ejercicio en el módulo de la calculadora.
Elaborado por: Manuel Antonio Mayorga Mendoza, Andy Daivari Canales Reyes,
               Antonio Esteban Vargas Ramírez, Luis Xavier Aburto Mantilla.
"""

from __future__ import annotations

import html
import random

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QIntValidator
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QPushButton, QSplitter, QTextBrowser, QAbstractItemView, QComboBox, QMenu,
)

from core.guia import TOTAL, todos, resolver
from core.guia.cargas import por_modulo
from core.guia.banco import titulo
from gui.componentes import ControlSegmentado, Tarjeta
from gui.entrada import boton_principal
from gui import sonido
from gui.fuentes import fuente_mono

FILTROS = [("Todos", None), ("Unidad I", 1), ("Unidad II", 2), ("Unidad IV", 4)]

FRASES_RULETA = [
    "¡Te tocó el {n}! Respira hondo.",
    "La ruleta habló: numeral {n}.",
    "Numeral {n}. Tú puedes.",
    "Salió el {n}. Que no cunda el pánico.",
    "¡{n}! A demostrar que la calculadora no miente.",
    "El destino eligió el {n}. Cronómetro en marcha.",
]


class GuiaWidget(QWidget):
    """Banco de ejercicios de la guía con soluciones explicadas."""

    # Pide a la ventana principal abrir un módulo con datos precargados
    abrir_en_modulo = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.ejercicios = todos()
        self.actual: int | None = None
        self.solucion = None
        self.paleta = None
        self.modo_practica = False
        self.restante = 0
        self._ruleta_pasos: list[int] = []
        self._arriba = True
        self._crear_barra()
        self.init_ui()
        self.reloj = QTimer(self)
        self.reloj.setInterval(1000)
        self.reloj.timeout.connect(self._tic)
        self.timer_ruleta = QTimer(self)
        self.timer_ruleta.setSingleShot(True)
        self.timer_ruleta.timeout.connect(self._paso_ruleta)
        self.mostrar(1)

    # ── Barra superior (la coloca MainWindow) ────────────────────────

    def _crear_barra(self):
        self.filtro = ControlSegmentado([t for t, _ in FILTROS])
        self.filtro.setToolTip("Filtrar los numerales por unidad (también aplica a la ruleta)")
        self.filtro.cambiado.connect(lambda _: self._llenar_lista())
        self.barra_izq = self.filtro

        self.btn_abrir = QPushButton("Abrir en su módulo")
        self.btn_abrir.setToolTip("Carga este ejercicio en el módulo de la calculadora y lo calcula ahí")
        self.btn_abrir.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_abrir.clicked.connect(self.abrir_modulo)
        self.btn_ruleta = boton_principal("Girar ruleta", "Elige un numeral al azar, como en la defensa "
                                                            "(Ctrl+Enter)", self.girar_ruleta)
        self.barra_der = QWidget()
        lay = QHBoxLayout(self.barra_der)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        lay.addWidget(self.btn_abrir)
        lay.addWidget(self.btn_ruleta)

    def barra_contexto(self):
        return self.barra_izq, self.barra_der

    def accion_principal(self):
        self.girar_ruleta()

    # ── Cuerpo ───────────────────────────────────────────────────────

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        divisor = QSplitter(Qt.Orientation.Horizontal)
        divisor.setHandleWidth(12)
        divisor.setChildrenCollapsible(False)

        # Lista de numerales
        izq = Tarjeta("Numerales de la guía")
        self.buscador = QLineEdit()
        self.buscador.setPlaceholderText("Número o tema (ej. 87, Cramer, bisección)")
        self.buscador.setClearButtonEnabled(True)
        self.buscador.textChanged.connect(self._llenar_lista)
        self.buscador.returnPressed.connect(self._ir_al_primero)
        izq.lay.addWidget(self.buscador)
        self.lista = QListWidget()
        self.lista.setObjectName("GuiaLista")
        self.lista.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.lista.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.lista.setUniformItemSizes(True)
        self.lista.currentItemChanged.connect(self._al_elegir)
        izq.lay.addWidget(self.lista, 1)
        self.lbl_conteo = QLabel()
        self.lbl_conteo.setObjectName("Muted")
        izq.lay.addWidget(self.lbl_conteo)
        izq.setMinimumWidth(270)

        # Detalle del ejercicio
        der = QWidget()
        dl = QVBoxLayout(der)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(12)

        cab = Tarjeta()
        fila = QHBoxLayout()
        fila.setSpacing(14)
        self.lbl_numero = QLabel("1")
        self.lbl_numero.setObjectName("GuiaNumero")
        self.lbl_numero.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_numero.setMinimumWidth(84)
        fila.addWidget(self.lbl_numero)
        textos = QVBoxLayout()
        textos.setSpacing(4)
        self.lbl_meta = QLabel()
        self.lbl_meta.setObjectName("GuiaMeta")
        self.lbl_seccion = QLabel()
        self.lbl_seccion.setObjectName("CardTitle")
        self.lbl_seccion.setWordWrap(True)
        self.lbl_frase = QLabel()
        self.lbl_frase.setObjectName("GuiaFrase")
        self.lbl_frase.setVisible(False)
        textos.addWidget(self.lbl_meta)
        textos.addWidget(self.lbl_seccion)
        textos.addWidget(self.lbl_frase)
        fila.addLayout(textos, 1)

        reloj = QVBoxLayout()
        reloj.setSpacing(4)
        self.lbl_reloj = QLabel("05:00")
        self.lbl_reloj.setObjectName("GuiaReloj")
        self.lbl_reloj.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_reloj.setToolTip("Tiempo de la defensa: 5 min por ejercicio, 10 min por problema")
        botones = QHBoxLayout()
        botones.setSpacing(4)
        self.btn_reloj = QPushButton("Iniciar")
        self.btn_reloj.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_reloj.clicked.connect(self._alternar_reloj)
        self.btn_reiniciar = QPushButton("Reiniciar")
        self.btn_reiniciar.setToolTip("Volver a poner el cronómetro en 5:00 o 10:00")
        self.btn_reiniciar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_reiniciar.clicked.connect(self._reiniciar_reloj)
        botones.addWidget(self.btn_reloj)
        botones.addWidget(self.btn_reiniciar)
        reloj.addWidget(self.lbl_reloj)
        reloj.addLayout(botones)
        fila.addLayout(reloj)
        cab.lay.addLayout(fila)

        self.lbl_enunciado = QLabel()
        self.lbl_enunciado.setObjectName("GuiaEnunciado")
        self.lbl_enunciado.setWordWrap(True)
        self.lbl_enunciado.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        cab.lay.addWidget(self.lbl_enunciado)
        dl.addWidget(cab)

        cuerpo = Tarjeta("Solución explicada")
        self.selector_modo = ControlSegmentado(["Ver solución", "Modo práctica"])
        self.selector_modo.setToolTip("Modo práctica: oculta la solución para que intentes resolverlo primero")
        self.selector_modo.cambiado.connect(self._cambiar_modo)
        cuerpo.agregar_a_cabecera(self.selector_modo)
        self.texto = QTextBrowser()
        self.texto.setObjectName("GuiaTexto")
        self.texto.setOpenLinks(False)
        self.texto.anchorClicked.connect(self._al_click_enlace)
        cuerpo.lay.addWidget(self.texto, 1)
        dl.addWidget(cuerpo, 1)

        divisor.addWidget(izq)
        divisor.addWidget(der)
        divisor.setStretchFactor(0, 0)
        divisor.setStretchFactor(1, 1)
        divisor.setSizes([300, 900])
        layout.addWidget(divisor)
        self._llenar_lista()

    # ── Lista y filtro ───────────────────────────────────────────────

    def _unidad_filtro(self):
        return FILTROS[self.filtro.indice()][1]

    def _visibles(self) -> list[dict]:
        unidad = self._unidad_filtro()
        consulta = self.buscador.text().strip().lower()
        resultado = []
        for ej in self.ejercicios:
            if unidad and ej["unidad"] != unidad:
                continue
            if consulta:
                if consulta.isdigit():
                    if not str(ej["numero"]).startswith(consulta):
                        continue
                else:
                    texto = f"{ej['titulo']} {ej['seccion']} {ej['enunciado']} {ej['propio']}".lower()
                    if consulta not in texto:
                        continue
            resultado.append(ej)
        return resultado

    def _llenar_lista(self, *_):
        visibles = self._visibles()
        self.lista.blockSignals(True)
        self.lista.clear()
        for ej in visibles:
            item = QListWidgetItem(f"{ej['numero']:>3}   {ej['titulo']}")
            item.setData(Qt.ItemDataRole.UserRole, ej["numero"])
            item.setToolTip(f"Numeral {ej['numero']} · {ej['tipo']} · {ej['seccion']}")
            self.lista.addItem(item)
            if ej["numero"] == self.actual:
                self.lista.setCurrentItem(item)
        self.lista.blockSignals(False)
        self.lbl_conteo.setText(f"{len(visibles)} de {TOTAL} numerales")

    def _ir_al_primero(self):
        if self.lista.count():
            self.lista.setCurrentRow(0)

    def _al_elegir(self, item, _anterior=None):
        if item is not None:
            self.mostrar(item.data(Qt.ItemDataRole.UserRole), desde_lista=True)

    # ── Mostrar un numeral ───────────────────────────────────────────

    def mostrar(self, numero: int, desde_lista: bool = False):
        """Muestra el numeral y su solución calculada en vivo."""
        ej = self.ejercicios[numero - 1]
        cambio = numero != self.actual
        self._arriba = cambio
        self.actual = numero
        self.lbl_numero.setText(str(numero))
        self.lbl_meta.setText(f"{ej['unidad_nombre']}   ·   {ej['tipo']}   ·   {ej['minutos']} min")
        self.lbl_seccion.setText(f"{ej['titulo']}   ·   {ej['seccion']}")
        enunciado = ej["enunciado"]
        if ej["propio"]:
            enunciado += ("\n\n" if enunciado else "") + ej["propio"]
        self.lbl_enunciado.setText(enunciado)
        if cambio:
            self._detener_reloj()
            self.restante = ej["minutos"] * 60
            self._pintar_reloj()
            self.lbl_frase.setVisible(False)
        if not desde_lista:
            for i in range(self.lista.count()):
                if self.lista.item(i).data(Qt.ItemDataRole.UserRole) == numero:
                    self.lista.blockSignals(True)
                    self.lista.setCurrentRow(i)
                    self.lista.scrollToItem(self.lista.item(i))
                    self.lista.blockSignals(False)
                    break
        self.solucion = resolver(numero)
        self._preparar_boton_abrir()
        self._render()

    def _cambiar_modo(self, idx):
        self.modo_practica = idx == 1
        self._render()

    def _al_click_enlace(self, url):
        if url.toString() == "#mostrar":
            self.selector_modo.seleccionar(0)
            self._cambiar_modo(0)

    # ── Render HTML de la solución ───────────────────────────────────

    def _colores(self):
        p = self.paleta or {"text": "#1D1D1F", "muted": "#6E6E73", "fill": "#F0F0F2", "ok": "#34A853",
                            "red": "#FF3B30", "warn": "#E8930C", "sep": "#E5E5EA", "dim": "#AEAEB2"}
        return p

    def _render(self):
        s = self.solucion
        if s is None:
            return
        p = self._colores()
        mono = fuente_mono().family()
        e = html.escape

        def titulo(texto):
            return (f"<h3 style='margin:18px 0 6px 0; font-size:15px; color:{p['text']};'>{texto}</h3>")

        def pre(texto):
            return (f"<pre style='font-family:\"{mono}\"; font-size:12.5px; background:{p['fill']}; "
                    f"padding:10px; margin:4px 0 8px 0; white-space:pre;'>{e(texto)}</pre>")

        partes = [f"<div style='font-size:14px; line-height:1.45; color:{p['text']};'>"]
        if s.error:
            partes.append(f"<p style='color:{p['red']};'><b>{e(s.error)}</b></p>")
        partes.append(titulo("¿Qué te piden?"))
        partes.append(f"<p>{e(s.objetivo)}</p>")
        if s.idea:
            partes.append(titulo("Idea clave"))
            partes.append(f"<p style='color:{p['muted']};'>{e(s.idea)}</p>")
        if s.planteamiento:
            partes.append(titulo("Planteamiento"))
            partes.append(pre(s.planteamiento))

        if self.modo_practica:
            partes.append(titulo("Modo práctica"))
            partes.append(f"<p>Resuélvelo primero con la calculadora (botón <b>Abrir en su módulo</b>) o en papel, "
                          f"y explícalo en voz alta como si estuviera el docente.</p>"
                          f"<p><a href='#mostrar' style='color:{p['red']}; font-weight:600;'>Mostrar la solución "
                          f"completa →</a></p>")
        else:
            if s.pasos:
                partes.append(titulo("Paso a paso"))
                for i, paso in enumerate(s.pasos, 1):
                    partes.append(f"<p style='margin:12px 0 2px 0;'><b>{i}. {e(paso.titulo)}</b></p>")
                    if paso.explicacion:
                        partes.append(f"<p style='margin:0 0 2px 0; color:{p['muted']};'>"
                                      f"<i>Por qué:</i> {e(paso.explicacion)}</p>")
                    if paso.detalle:
                        partes.append(pre(paso.detalle))
            if s.verificacion:
                color = p["ok"] if s.verificado else (p["warn"] if s.verificado is None else p["red"])
                partes.append(titulo(f"Verificación <span style='color:{color};'>"
                                     f"{'✓' if s.verificado else ('·' if s.verificado is None else '✗')}</span>"))
                partes.append(pre("\n".join(s.verificacion)))
            if s.respuesta:
                partes.append(titulo("Respuesta"))
                bloque = []
                for linea in s.respuesta:
                    if "\n" in linea or linea.startswith("   [") or linea.startswith("   "):
                        bloque.append(pre(linea))
                    else:
                        bloque.append(f"<p style='margin:4px 0;'><b>{e(linea)}</b></p>")
                partes.append(f"<div style='border-left:3px solid {p['ok']}; padding-left:10px;'>"
                              + "".join(bloque) + "</div>")

        if s.preguntas:
            partes.append(titulo("Lo que te puede preguntar el docente"))
            for preg, resp in s.preguntas:
                partes.append(f"<p style='margin:8px 0 0 0;'><b>• {e(preg)}</b><br>"
                              f"<span style='color:{p['muted']};'>{e(resp)}</span></p>")
        partes.append("</div>")
        barra = self.texto.verticalScrollBar().value()
        self.texto.setHtml("".join(partes))
        self.texto.verticalScrollBar().setValue(0 if self._arriba else barra)
        self._arriba = False

    # ── Abrir en el módulo ───────────────────────────────────────────

    def _preparar_boton_abrir(self):
        """Una parte: el botón la abre. Varias: el botón despliega un menú con cada parte."""
        partes = self.solucion.cargas
        self.btn_abrir.setEnabled(bool(partes))
        if len(partes) > 1:
            menu = QMenu(self.btn_abrir)
            for carga in partes:
                accion = menu.addAction(carga["etiqueta"])
                accion.triggered.connect(lambda _, c=carga: self.abrir_en_modulo.emit(dict(c, numero=self.actual)))
            self.btn_abrir.setMenu(menu)
            self.btn_abrir.setToolTip(f"Este numeral tiene {len(partes)} partes: elige cuál abrir")
        else:
            self.btn_abrir.setMenu(None)
            self.btn_abrir.setToolTip("Carga este ejercicio en su módulo y lo calcula ahí" if partes
                                      else "Este numeral se resuelve solo aquí, en la guía")

    def abrir_modulo(self, parte: int = 0):
        """Abre la parte indicada del numeral actual en su módulo."""
        if self.solucion and self.solucion.cargas:
            self.abrir_en_modulo.emit(dict(self.solucion.cargas[parte], numero=self.actual))

    # ── Ruleta ───────────────────────────────────────────────────────

    def girar_ruleta(self):
        candidatos = [ej["numero"] for ej in self._visibles()] or [ej["numero"] for ej in self.ejercicios]
        if self.timer_ruleta.isActive():
            return
        final = random.choice(candidatos)
        # ~22 saltos que se van frenando (de 35 ms a ~260 ms), como una ruleta real
        self._ruleta_pasos = [random.choice(candidatos) for _ in range(21)] + [final]
        self._ruleta_retardo = 35
        self.btn_ruleta.setEnabled(False)
        self.lbl_frase.setVisible(True)
        self.lbl_frase.setText("Girando…")
        self._paso_ruleta()

    def _paso_ruleta(self):
        if not self._ruleta_pasos:
            return
        n = self._ruleta_pasos.pop(0)
        self.lbl_numero.setText(str(n))
        sonido.reproducir()
        if self._ruleta_pasos:
            self._ruleta_retardo = int(self._ruleta_retardo * 1.12)
            self.timer_ruleta.start(self._ruleta_retardo)
            return
        # Cayó en el número final
        self.btn_ruleta.setEnabled(True)
        self.actual = None          # fuerza a reiniciar el cronómetro aunque repita número
        self.mostrar(n)
        self.lbl_frase.setText(random.choice(FRASES_RULETA).format(n=n))
        self.lbl_frase.setVisible(True)
        self._iniciar_reloj()

    # ── Cronómetro de la defensa ─────────────────────────────────────

    def _pintar_reloj(self):
        m, s = divmod(max(self.restante, 0), 60)
        self.lbl_reloj.setText(f"{m:02d}:{s:02d}" if self.restante > 0 else "¡Tiempo!")
        estado = "normal"
        if self.restante <= 0:
            estado = "fin"
        elif self.restante <= 60:
            estado = "aviso"
        self.lbl_reloj.setProperty("estado", estado)
        self.lbl_reloj.style().unpolish(self.lbl_reloj)
        self.lbl_reloj.style().polish(self.lbl_reloj)

    def _iniciar_reloj(self):
        if self.restante <= 0:
            self.restante = self.ejercicios[self.actual - 1]["minutos"] * 60
        self.reloj.start()
        self.btn_reloj.setText("Pausar")
        self._pintar_reloj()

    def _detener_reloj(self):
        self.reloj.stop()
        self.btn_reloj.setText("Iniciar")

    def _alternar_reloj(self):
        if self.reloj.isActive():
            self._detener_reloj()
        else:
            self._iniciar_reloj()

    def _reiniciar_reloj(self):
        self._detener_reloj()
        self.restante = self.ejercicios[self.actual - 1]["minutos"] * 60
        self._pintar_reloj()

    def _tic(self):
        self.restante -= 1
        self._pintar_reloj()
        if self.restante <= 0:
            self._detener_reloj()

    # ── Tema ─────────────────────────────────────────────────────────

    def aplicar_tema(self, paleta):
        self.paleta = paleta
        self._render()


class SelectorGuia(QComboBox):
    """Combo discreto «Guía del examen» en la barra de cada módulo.

    Muestra únicamente los números de ejercicio (1..131) sin nombres, descripciones
    ni subíndices decimales. Al elegir uno, la ventana principal cambia al módulo
    correspondiente y arma la escritura simulada.
    """

    elegido = pyqtSignal(dict)

    def __init__(self, modulo: str = "", parent=None):
        super().__init__(parent)
        self.addItem("")
        from core.guia.cargas import cargas
        for numero in range(1, TOTAL + 1):
            partes = cargas(numero)
            elegida = self._parte_principal(partes) if partes else {"modulo": "papel", "etiqueta": str(numero)}
            self.addItem(str(numero), dict(elegida, numero=numero))
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.lineEdit().setPlaceholderText("Guía del examen")
        self.lineEdit().setValidator(QIntValidator(1, TOTAL, self))
        self.lineEdit().returnPressed.connect(self._al_escribir)
        self.setToolTip("Escribe o selecciona un número de ejercicio (1 a 131)")
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(14)
        self.view().setMinimumWidth(140)
        self.setFixedHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.activated.connect(self._al_activar)

    @staticmethod
    def _parte_principal(partes: list[dict]) -> dict:
        for c in partes:
            if c.get("modulo") in ("inversa", "lu"):
                return c
        return partes[0]

    def _al_escribir(self):
        texto = self.lineEdit().text().strip()
        if not texto.isdigit():
            return
        idx = self.findText(texto)
        if idx > 0:
            self.setCurrentIndex(idx)
            self._al_activar(idx)

    def _al_activar(self, indice: int):
        carga = self.itemData(indice)
        if carga:
            self.elegido.emit(carga)
