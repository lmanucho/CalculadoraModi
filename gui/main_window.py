"""
Ventana Principal de la Calculadora de Álgebra Lineal.
Tema: Área de trabajo a pantalla completa con menú deslizable de módulos (PyQt6).
Elaborado por: Manuel Antonio Mayorga Mendoza, Andy Daivari Canales Reyes,
               Antonio Esteban Vargas Ramírez, Luis Xavier Aburto Mantilla.
"""

import os
import tempfile

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
    QLabel, QStackedWidget, QFrame, QApplication, QTextBrowser, QSizePolicy, QToolButton,
    QGraphicsOpacityEffect, QMenu, QColorDialog, QLineEdit, QPlainTextEdit
)
from PyQt6.QtCore import Qt, QEasingCurve, QPoint, QSettings, QSize
from PyQt6.QtGui import QKeySequence, QShortcut, QFontDatabase, QActionGroup, QColor, QIntValidator
from gui.modules.ecuaciones_widget import EcuacionesWidget
from gui.modules.transformaciones_widget import TransformacionesWidget
from gui.modules.operaciones_widget import OperacionesWidget
from gui.modules.determinantes_widget import DeterminantesWidget
from gui.modules.lu_widget import LUWidget, TEOREMAS_LU
from gui.modules.verificador_widget import VerificadorWidget
from gui.modules.metodos_numericos_widget import MetodosNumericosWidget
from gui.modules.iterativos_widget import IterativosWidget
from gui.modules.newton_widget import NewtonWidget
from gui.modules.guia_widget import GuiaWidget, SelectorGuia
from gui.simulador import SimuladorModulo
from core.guia import TOTAL, formato_papel
from core.newton import CRITERIO
from gui.styles import construir_estilo, colores_enfasis, TEMAS, ENFASIS
from gui.componentes import BotonIcono, icono, icono_estados
from gui.entrada import TablaMatriz
from gui import sonido
from gui.fuentes import fuente_mono
from gui.animaciones import (
    animar as animar_propiedad, curva_resorte, curva_entrada_salida, RAPIDA, NORMAL, PANEL
)

ANCHO_MENU = 300
ANCHO_RIEL = 60
ANCHO_TEOREMAS = 400

# (icono, título, subtítulo) de cada módulo, en el orden del QStackedWidget
MODULOS = [
    ("mod_sistemas", "Sistemas de Ecuaciones", "Gauss y Gauss-Jordan"),
    ("mod_transformaciones", "Transformaciones Lineales", "T(x) = Ax"),
    ("mod_operaciones", "Operaciones Matriciales", "Combinación lineal"),
    ("mod_determinantes", "Determinantes", "Sarrus, cofactores, Cramer"),
    ("mod_lu", "Factorización LU", "Solución de Ax = b"),
    ("mod_verificador", "Verificador", "16 propiedades"),
    ("mod_metodos_numericos", "Métodos Numéricos", "Bisección, Gráfica, Errores"),
    ("mod_iterativos", "Métodos Iterativos", "Jacobi y Gauss-Seidel"),
    ("mod_newton", "Newton-Raphson", "Raíces de funciones"),
    ("mod_guia", "Guía del Examen", "131 ejercicios · ruleta"),
]

TEOREMAS = [
    (
        "Módulo 1: Sistemas de Ecuaciones Lineales\n\n"
        "• Teorema de Rouché-Frobenius: Un sistema es consistente si y solo si "
        "el rango de la matriz de coeficientes coincide con el rango de la aumentada.\n"
        "• Clasificación: Solución única (sin variables libres), Infinitas soluciones "
        "(con variables libres), Inconsistente (0 = k con k ≠ 0)."
    ),
    (
        "Módulo 2: Transformaciones Lineales [T(x) = Ax]\n\n"
        "• Definición: T es lineal si T(cu + v) = cT(u) + T(v).\n"
        "• Inyectiva (1 a 1): T(x)=0 tiene solo la solución trivial (columnas de A L.I.).\n"
        "• Sobreyectiva (Sobre R^m): Las columnas de A generan R^m (pivote en cada fila)."
    ),
    (
        "Módulo 3: Operaciones Matriciales e Independencia Lineal\n\n"
        "• Independencia Lineal: c1·v1 + ... + ck·vk = 0 implica c1 = ... = ck = 0.\n"
        "• Matriz Inversa: A es invertible si det(A) ≠ 0. Se cumple A · A⁻¹ = I."
    ),
    (
        "Módulo 4: Determinantes y Regla de Cramer\n\n"
        "• Regla de Sarrus: Válida exclusivamente para matrices 3×3.\n"
        "• Expansión por Cofactores: det(A) = sum((-1)^(i+j) · a_ij · M_ij).\n"
        "• Regla de Cramer: x_i = det(A_i) / det(A)."
    ),
    TEOREMAS_LU,
    (
        "Módulo 6: Verificador de Propiedades\n\n"
        "Evalúa ambos miembros para 16 teoremas en tres categorías:\n"
        "1. Operaciones y Transposición: (Aᵀ)ᵀ=A, (A+B)ᵀ=Aᵀ+Bᵀ, (kA)ᵀ=kAᵀ, (AB)ᵀ=BᵀAᵀ, A(B+C)=AB+AC, (AB)C=A(BC).\n"
        "2. Matriz Inversa: (A⁻¹)⁻¹=A, (AB)⁻¹=B⁻¹A⁻¹, (Aᵀ)⁻¹=(A⁻¹)ᵀ, A·A⁻¹=I.\n"
        "3. Determinantes: det(Aᵀ)=det(A), det(AB)=det(A)det(B), det(A⁻¹)=1/det(A), det(kA)=kⁿdet(A), "
        "operaciones de fila, y determinante de matriz triangular."
    ),
    (
        "Módulo 7: Métodos Numéricos\n\n"
        "1. Teorema de Bolzano (Existencia de Raíces):\n"
        "   Si f(x) es continua en [a, b] y f(a)·f(b) < 0, existe al menos un r ∈ (a, b) tal que f(r) = 0.\n\n"
        "2. Método de Bisección:\n"
        "   • Punto medio: xr = (a + b) / 2.\n"
        "   • Cota del error por semiancho: Eb = (b - a) / 2.\n"
        "   • Cota en el paso n: |r - xr,n| ≤ (b - a) / 2ⁿ.\n"
        "   • Número teórico de iteraciones: n = ⌈log₂((b - a) / E)⌉.\n"
        "   • Error relativo aproximado: εa = |(xr,k - xr,k-1) / xr,k| (si xr,k ≠ 0).\n\n"
        "3. Representación en Punto Flotante (IEEE 754):\n"
        "   • 0.1 + 0.2 ≠ 0.3 por el redondeo de fracciones binarias periódicas.\n"
        "   • Épsilon de máquina (eps ≈ 2.22e-16): distancia entre 1.0 y el siguiente representable.\n\n"
        "4. Propagación de Errores:\n"
        "   • Aproximación lineal por derivada: Δy_aprox = f'(x) · Δx.\n"
        "   • Cambio real: Δy_real = f(x + Δx) - f(x)."
    ),
    (
        "Módulo 8: Métodos Numéricos Iterativos (Jacobi y Gauss-Seidel)\n\n"
        "1. Planteamiento General:\n"
        "   Descomposición de la matriz de coeficientes: A = D - L - U\n"
        "   donde D es diagonal, L triangular inferior estricta y U triangular superior estricta.\n\n"
        "2. Método de Jacobi (Actualización Simultánea):\n"
        "   • Ecuación matricial: x⁽ᵏ⁾ = D⁻¹(L + U)x⁽ᵏ⁻¹⁾ + D⁻¹b\n"
        "   • Forma escalar:\n"
        "     x_i⁽ᵏ⁾ = (1 / a_ii) · [ b_i - ∑_{j≠i} a_ij · x_j⁽ᵏ⁻¹⁾ ]\n"
        "   • Todos los nuevos valores x_i⁽ᵏ⁾ se calculan usando exclusivamente los valores de la iteración previa x⁽ᵏ⁻¹⁾.\n\n"
        "3. Método de Gauss-Seidel (Actualización Inmediata/Sucesiva):\n"
        "   • Ecuación matricial: x⁽ᵏ⁾ = (D - L)⁻¹ U x⁽ᵏ⁻¹⁾ + (D - L)⁻¹ b\n"
        "   • Forma escalar:\n"
        "     x_i⁽ᵏ⁾ = (1 / a_ii) · [ b_i - ∑_{j<i} a_ij · x_j⁽ᵏ⁾ - ∑_{j>i} a_ij · x_j⁽ᵏ⁻¹⁾ ]\n"
        "   • Utiliza inmediatamente los valores recién calculados dentro de la misma iteración k, lo que generalmente acelera la convergencia.\n\n"
        "4. Criterios de Convergencia:\n"
        "   • Condición Suficiente (Dominancia Diagonal Estricta por filas):\n"
        "     |a_ii| > ∑_{j≠i} |a_ij| para todo i = 1, ..., n.\n"
        "     ¡FUNDAMENTO ESENCIAL!: Es condición SUFICIENTE pero NO necesaria. Su ausencia no implica divergencia.\n"
        "   • Condición Necesaria y Suficiente (Radio Espectral):\n"
        "     El método converge para cualquier vector inicial x⁽⁰⁾ si y solo si ρ(T) < 1,\n"
        "     donde ρ(T) = max |λ_i| es el radio espectral de la matriz de iteración T.\n\n"
        "5. Criterios de Parada y Control:\n"
        "   • Error entre iteraciones sucesivas: ||x⁽ᵏ⁾ - x⁽ᵏ⁻¹⁾||_∞ ≤ ε\n"
        "   • Residuo final: ||Ax - b||_∞\n"
        "   • Detección de divergencia y desbordamiento ante crecimiento descontrolado de errores."
    ),
    "Newton-Raphson\n\nxᵢ₊₁ = xᵢ − f(xᵢ) / f′(xᵢ)\n\n" + CRITERIO
    + "\n\nEl proceso se detiene si |f′(xᵢ)| ≤ 10⁻¹² o si se agotan las iteraciones.",
    (
        "Guía del Examen Final (III Corte)\n\n"
        "• Los 131 numerales de la guía están precargados. Elige uno en la lista, búscalo por número o tema, "
        "o gira la ruleta (Ctrl+Enter) como en la defensa.\n"
        "• Cada solución se calcula en vivo con los módulos de la calculadora y se explica: qué piden, "
        "idea clave, planteamiento, paso a paso con el «por qué», verificación y respuesta.\n"
        "• «Abrir en su módulo» carga los datos en el módulo correspondiente y lo calcula ahí.\n"
        "• «Modo práctica» oculta la solución para que intentes resolverlo primero.\n"
        "• El cronómetro marca 5 min por ejercicio y 10 min por problema.\n\n"
        "Criterio de paro de la guía en métodos numéricos: εa = |(nuevo − anterior)/nuevo|·100 % < εs."
    ),
]


def _atajo(indice):
    """Atajo de teclado del módulo: Ctrl+1 … Ctrl+9 y Ctrl+G para la Guía del Examen."""
    return f"Ctrl+{indice + 1}" if indice < 9 else "Ctrl+G"


class Scrim(QWidget):
    """Capa semitransparente detrás de los paneles; un clic los cierra."""

    def __init__(self, al_cerrar, parent=None):
        super().__init__(parent)
        self.setObjectName("Scrim")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.al_cerrar = al_cerrar
        self.hide()

    def mousePressEvent(self, event):
        self.al_cerrar()


class ItemModulo(QPushButton):
    """Entrada del menú lateral: icono, título y subtítulo."""

    def __init__(self, indice, ico, titulo, sub, parent=None):
        super().__init__(parent)
        self.setObjectName("NavItem")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(_atajo(indice))
        self.setMinimumHeight(54)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(12)
        self.nombre_icono = ico
        self.lbl_ico = QLabel()
        self.lbl_ico.setObjectName("NavIcon")
        self.lbl_ico.setFixedSize(34, 34)
        self.lbl_ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
        textos = QVBoxLayout()
        textos.setSpacing(0)
        t = QLabel(titulo)
        t.setObjectName("NavTitle")
        s = QLabel(sub)
        s.setObjectName("NavSub")
        textos.addWidget(t)
        textos.addWidget(s)
        lay.addWidget(self.lbl_ico)
        lay.addLayout(textos, 1)
        for w in (self.lbl_ico, t, s):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def marcar(self, activo):
        self.setChecked(activo)
        self.lbl_ico.setProperty("activo", "true" if activo else "false")
        self.lbl_ico.style().unpolish(self.lbl_ico)
        self.lbl_ico.style().polish(self.lbl_ico)
        self._pintar_icono()

    def aplicar_tema(self, paleta):
        self.paleta = paleta
        self._pintar_icono()

    def _pintar_icono(self):
        paleta = getattr(self, "paleta", None)
        if paleta:
            color = paleta["surface"] if self.isChecked() else paleta["muted"]
            self.lbl_ico.setPixmap(icono(self.nombre_icono, color, 18).pixmap(18, 18))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calculadora de Álgebra Lineal - UAM")
        self.resize(1280, 820)
        self.ajustes = QSettings("UAM", "CalculadoraAlgebraLineal")
        # "sistema" (predeterminado) sigue el modo claro/oscuro del sistema operativo
        preferencia = self.ajustes.value("tema", "sistema")
        self.preferencia_tema = preferencia if preferencia in ("sistema", *TEMAS) else "sistema"
        self.tema = self._tema_efectivo()
        sonido.activar(self.ajustes.value("sonido", "true") == "true")
        # Color de los botones principales: vacío = rojo del tema
        self.enfasis = self.ajustes.value("enfasis", "") or ""
        self._panel_abierto = None
        self.init_ui()
        self.simulador = SimuladorModulo(self)
        QApplication.instance().installEventFilter(self.simulador)
        self._crear_atajos()
        self.aplicar_tema(self.tema)
        # Si el usuario cambia el modo del sistema con la app abierta, se actualiza sola
        QApplication.styleHints().colorSchemeChanged.connect(self._al_cambiar_esquema_sistema)
        self.activar_modulo(0)

    # ── Construcción ──────────────────────────────────────────────────

    def init_ui(self):
        self.central = QWidget()
        self.central.setObjectName("Central")
        self.setCentralWidget(self.central)
        main_layout = QHBoxLayout(self.central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Vistas de los módulos (mismo orden que MODULOS)
        self.ecuaciones_widget = EcuacionesWidget()
        self.transformaciones_widget = TransformacionesWidget()
        self.operaciones_widget = OperacionesWidget()
        self.determinantes_widget = DeterminantesWidget()
        self.lu_widget = LUWidget()
        self.verificador_widget = VerificadorWidget()
        self.metodos_numericos_widget = MetodosNumericosWidget()
        self.iterativos_widget = IterativosWidget()
        self.newton_widget = NewtonWidget()
        self.guia_widget = GuiaWidget()
        self.guia_widget.abrir_en_modulo.connect(self.abrir_desde_guia)
        self.modulos = [
            self.ecuaciones_widget, self.transformaciones_widget, self.operaciones_widget,
            self.determinantes_widget, self.lu_widget, self.verificador_widget,
            self.metodos_numericos_widget, self.iterativos_widget, self.newton_widget,
            self.guia_widget,
        ]

        main_layout.addWidget(self._crear_riel())
        columna = QVBoxLayout()
        columna.setSpacing(0)
        columna.addWidget(self._crear_barra_superior())

        self.stack = QStackedWidget()
        for w in self.modulos:
            self.stack.addWidget(w)
        cuerpo = QHBoxLayout()
        cuerpo.setContentsMargins(0, 0, 0, 0)
        cuerpo.setSpacing(0)
        cuerpo.addWidget(self.stack, 1)
        self.panel_papel = self._crear_panel_papel()
        cuerpo.addWidget(self.panel_papel)
        columna.addLayout(cuerpo, 1)
        main_layout.addLayout(columna, 1)

        # Capas superpuestas: fondo, menú de módulos y panel de teoremas
        self.scrim = Scrim(self.cerrar_paneles, self.central)
        self.opacidad_scrim = QGraphicsOpacityEffect(self.scrim)
        self.opacidad_scrim.setOpacity(0.0)
        self.scrim.setGraphicsEffect(self.opacidad_scrim)
        self.drawer = self._crear_menu()
        self.sheet = self._crear_panel_teoremas()

    def _crear_riel(self):
        """Columna fija de iconos: cambiar de módulo cuesta un solo clic."""
        riel = QFrame()
        riel.setObjectName("Rail")
        riel.setFixedWidth(ANCHO_RIEL)
        lay = QVBoxLayout(riel)
        lay.setContentsMargins(8, 12, 8, 12)
        lay.setSpacing(8)

        self.btn_menu = BotonIcono("menu", "Menú (Ctrl+M)")
        self.btn_menu.clicked.connect(self.abrir_menu)
        lay.addWidget(self.btn_menu, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(6)

        self.items_riel = []
        for i, (ico, titulo, sub) in enumerate(MODULOS):
            b = QToolButton()
            b.setObjectName("RailItem")
            b.setProperty("nombre_icono", ico)
            b.setIconSize(QSize(22, 22))
            b.setCheckable(True)
            b.setToolTip(f"{titulo}  ·  {sub}  ({_atajo(i)})")
            b.setAccessibleName(titulo)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFixedSize(ANCHO_RIEL - 16, ANCHO_RIEL - 16)
            b.clicked.connect(lambda _, k=i: self.activar_modulo(k))
            lay.addWidget(b)
            self.items_riel.append(b)
        lay.addStretch()

        self.btn_ajustes = BotonIcono("ajustes", "Ajustes: tema, color de énfasis y sonido")
        self.btn_ajustes.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_ajustes.setMenu(self._crear_menu_ajustes())
        lay.addWidget(self.btn_ajustes, 0, Qt.AlignmentFlag.AlignHCenter)
        return riel

    def _crear_menu_ajustes(self):
        """Menú del engranaje: tema, color de énfasis y sonido, cada uno con opciones excluyentes."""
        menu = QMenu(self)
        self.acciones_tema = {}
        self.acciones_enfasis = {}
        self.acciones_sonido = {}
        for titulo, opciones, destino, al_elegir in (
            ("Tema", (("sistema", "Igual que el sistema"), ("oscuro", "Oscuro"), ("claro", "Claro")),
             self.acciones_tema, self.elegir_tema),
            ("Color de énfasis", (("rojo", "Rojo"), ("naranja", "Naranja"), ("personalizado", "Elegir color…")),
             self.acciones_enfasis, self.elegir_enfasis),
            ("Sonido", ((True, "Clic suave"), (False, "Silencio")), self.acciones_sonido, self._cambiar_sonido),
        ):
            # Encabezado visible en todos los sistemas (addSection no muestra el texto en macOS)
            if menu.actions():
                menu.addSeparator()
            encabezado = menu.addAction(titulo)
            encabezado.setEnabled(False)
            grupo = QActionGroup(menu)
            for clave, texto in opciones:
                accion = menu.addAction(texto)
                accion.setCheckable(True)
                accion.triggered.connect(lambda _, k=clave, f=al_elegir: f(k))
                grupo.addAction(accion)
                destino[clave] = accion
        self.acciones_sonido[sonido.esta_activo()].setChecked(True)
        return menu

    def _clave_enfasis(self):
        if not self.enfasis:
            return "rojo"
        for clave, color in ENFASIS.items():
            if color and color.lower() == self.enfasis.lower():
                return clave
        return "personalizado"

    def elegir_enfasis(self, clave, color=None):
        """Rojo (predeterminado), naranja o un color elegido con el selector del sistema."""
        if clave == "personalizado" and color is None:
            inicial = QColor(self.enfasis or TEMAS[self.tema]["red"])
            elegido = QColorDialog.getColor(inicial, self, "Color de énfasis")
            if not elegido.isValid():
                # Cancelado: se mantiene la marca en la opción anterior
                self.acciones_enfasis[self._clave_enfasis()].setChecked(True)
                return
            color = elegido.name()
        self.enfasis = color if clave == "personalizado" else (ENFASIS[clave] or "")
        self.ajustes.setValue("enfasis", self.enfasis)
        self.aplicar_tema(self.tema)

    def _crear_barra_superior(self):
        barra = QFrame()
        barra.setObjectName("TopBar")
        barra.setFixedHeight(56)
        lay = QHBoxLayout(barra)
        lay.setContentsMargins(16, 0, 12, 0)
        lay.setSpacing(8)

        self.lbl_titulo = QLabel()
        self.lbl_titulo.setObjectName("ModuleTitle")
        lay.addWidget(self.lbl_titulo)
        lay.addSpacing(4)

        # Cada módulo puede aportar controles a la izquierda y acciones a la derecha
        self.barras_izq, self.barras_der = [], []
        for w in self.modulos:
            izq, der = w.barra_contexto() if hasattr(w, "barra_contexto") else (None, None)
            self.barras_izq.append(izq)
            self.barras_der.append(der)
            if izq:
                lay.addWidget(izq)

        # «Guía del examen»: en cada módulo, los numerales de la guía que se resuelven ahí
        claves = {self.ecuaciones_widget: "sistemas", self.determinantes_widget: "determinantes",
                  self.operaciones_widget: "operaciones", self.lu_widget: "lu",
                  self.metodos_numericos_widget: "numericos", self.iterativos_widget: "iterativos",
                  self.newton_widget: "newton"}
        self.selectores_guia = []
        for w in self.modulos:
            selector = SelectorGuia(claves[w]) if w in claves else None
            if selector:
                selector.elegido.connect(self.armar_desde_guia)
                lay.addWidget(selector)
            self.selectores_guia.append(selector)

        lay.addStretch()

        self.btn_papel = BotonIcono("papel", "")
        self.btn_papel.clicked.connect(self.alternar_panel_papel)
        lay.addWidget(self.btn_papel)

        self.btn_teoremas = BotonIcono("ayuda", "Teoremas clave del módulo")
        self.btn_teoremas.clicked.connect(self.abrir_teoremas)
        lay.addWidget(self.btn_teoremas)
        for der in self.barras_der:
            if der:
                lay.addWidget(der)
        return barra

    def _crear_menu(self):
        drawer = QFrame(self.central)
        drawer.setObjectName("Drawer")
        drawer.setFixedWidth(ANCHO_MENU)
        lay = QVBoxLayout(drawer)
        lay.setContentsMargins(12, 16, 12, 16)
        lay.setSpacing(2)

        cab = QHBoxLayout()
        cab.setContentsMargins(8, 0, 0, 12)
        marca = QVBoxLayout()
        marca.setSpacing(2)
        lbl = QLabel("Álgebra Lineal")
        lbl.setObjectName("Brand")
        sub = QLabel("UAM · FIA 2026")
        sub.setObjectName("BrandSub")
        marca.addWidget(lbl)
        marca.addWidget(sub)
        cab.addLayout(marca)
        cab.addStretch()
        self.btn_cerrar_menu = BotonIcono("cerrar", "Cerrar (Esc)", 16)
        self.btn_cerrar_menu.clicked.connect(self.cerrar_paneles)
        cab.addWidget(self.btn_cerrar_menu, 0, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(cab)

        self.items_menu = []
        for i, (ico, titulo, sub_t) in enumerate(MODULOS):
            item = ItemModulo(i, ico, titulo, sub_t)
            item.clicked.connect(lambda _, k=i: self._elegir_desde_menu(k))
            lay.addWidget(item)
            self.items_menu.append(item)

        lay.addStretch()

        # Ajustes también desde el menú: comparte el mismo menú que el engranaje del riel
        self.btn_ajustes_menu = QToolButton()
        self.btn_ajustes_menu.setObjectName("DrawerSettings")
        self.btn_ajustes_menu.setText("Ajustes")
        self.btn_ajustes_menu.setToolTip("Tema, color de énfasis y sonido")
        self.btn_ajustes_menu.setIconSize(QSize(18, 18))
        self.btn_ajustes_menu.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_ajustes_menu.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_ajustes_menu.setMenu(self.btn_ajustes.menu())
        self.btn_ajustes_menu.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ajustes_menu.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn_ajustes_menu.setMinimumHeight(48)
        lay.addWidget(self.btn_ajustes_menu)
        drawer.hide()
        return drawer

    def _crear_panel_teoremas(self):
        sheet = QFrame(self.central)
        sheet.setObjectName("Sheet")
        sheet.setFixedWidth(ANCHO_TEOREMAS)
        lay = QVBoxLayout(sheet)
        lay.setContentsMargins(16, 16, 12, 16)
        cab = QHBoxLayout()
        lbl = QLabel("Teoremas")
        lbl.setObjectName("Brand")
        cab.addWidget(lbl)
        cab.addStretch()
        self.btn_cerrar_teoremas = BotonIcono("cerrar", "Cerrar (Esc)", 16)
        self.btn_cerrar_teoremas.clicked.connect(self.cerrar_paneles)
        cab.addWidget(self.btn_cerrar_teoremas)
        lay.addLayout(cab)
        self.txt_teoremas = QTextBrowser()
        self.txt_teoremas.setObjectName("SheetText")
        lay.addWidget(self.txt_teoremas, 1)
        sheet.hide()
        return sheet

    def _crear_panel_papel(self):
        panel = QFrame()
        panel.setObjectName("PaperPane")
        panel.setFixedWidth(430)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)
        cab = QHBoxLayout()
        cab.setContentsMargins(2, 0, 0, 0)
        self.input_papel = QLineEdit()
        self.input_papel.setObjectName("PaperInput")
        self.input_papel.setValidator(QIntValidator(1, TOTAL, self))
        self.input_papel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.input_papel.setFixedSize(64, 30)
        self.input_papel.returnPressed.connect(self._al_escribir_papel)
        cab.addWidget(self.input_papel)
        cab.addStretch()
        self.btn_cerrar_papel = BotonIcono("cerrar", "", 16)
        self.btn_cerrar_papel.clicked.connect(panel.hide)
        cab.addWidget(self.btn_cerrar_papel)
        lay.addLayout(cab)
        self.txt_papel = QPlainTextEdit()
        self.txt_papel.setObjectName("PaperText")
        self.txt_papel.setReadOnly(True)
        self.txt_papel.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        lay.addWidget(self.txt_papel, 1)
        panel.hide()
        return panel

    def alternar_panel_papel(self):
        if not self.panel_papel.isHidden():
            self.panel_papel.hide()
        else:
            self.panel_papel.show()
            if not self.txt_papel.toPlainText():
                self.input_papel.setFocus()

    def _al_escribir_papel(self):
        txt = self.input_papel.text().strip()
        if txt.isdigit():
            n = int(txt)
            if 1 <= n <= TOTAL:
                self.mostrar_en_papel(n)

    def mostrar_en_papel(self, numero: int):
        if not (1 <= numero <= TOTAL):
            return
        self.input_papel.setText(str(numero))
        self.txt_papel.setPlainText(formato_papel(numero))
        self.txt_papel.verticalScrollBar().setValue(0)

    def _crear_atajos(self):
        for i in range(min(9, len(self.modulos))):
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self, activated=lambda k=i: self.activar_modulo(k))
        # La Guía del Examen (décimo módulo) usa Ctrl+G
        QShortcut(QKeySequence("Ctrl+G"), self, activated=lambda: self.activar_modulo(self.modulos.index(self.guia_widget)))
        QShortcut(QKeySequence("Ctrl+H"), self, activated=self.alternar_panel_papel)
        QShortcut(QKeySequence("Ctrl+M"), self, activated=self.abrir_menu)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self._accion_principal)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=self._accion_principal)

    # ── Navegación ────────────────────────────────────────────────────

    def activar_modulo(self, idx):
        # Solo el módulo visible define el tamaño mínimo de la ventana
        for i, w in enumerate(self.modulos):
            politica = QSizePolicy.Policy.Preferred if i == idx else QSizePolicy.Policy.Ignored
            w.setSizePolicy(politica, politica)
        self.stack.setCurrentIndex(idx)
        self.lbl_titulo.setText(MODULOS[idx][1])
        for i, item in enumerate(self.items_menu):
            item.marcar(i == idx)
        for i, b in enumerate(self.items_riel):
            b.setChecked(i == idx)
        for i, (izq, der, guia) in enumerate(zip(self.barras_izq, self.barras_der, self.selectores_guia)):
            for w in (izq, der, guia):
                if w:
                    w.setVisible(i == idx)
        self.txt_teoremas.setPlainText(TEOREMAS[idx])

    def armar_desde_guia(self, datos):
        """Cambia al módulo correspondiente, lo deja vacío y arma la escritura simulada."""
        numero = datos.get("numero")
        if numero:
            self.mostrar_en_papel(numero)
        if datos.get("modulo") == "papel":
            self.simulador.desarmar()
            self.panel_papel.show()
            return
        if not self.simulador.armar(datos):
            return
        indice = self.simulador._modulo_idx
        selector = self.selectores_guia[indice] if indice is not None else None
        if selector is not None:
            for i in range(1, selector.count()):
                dato = selector.itemData(i)
                if dato and dato["numero"] == numero:
                    selector.setCurrentIndex(i)
                    break

    def abrir_desde_guia(self, datos):
        """Carga un ejercicio de la Guía del Examen en su módulo y lo calcula ahí."""
        modulo = datos.get("modulo")
        destinos = {
            "sistemas": (self.ecuaciones_widget, lambda w: w.cargar_matriz_aumentada(datos["aug"])),
            "forma": (self.ecuaciones_widget, lambda w: w.cargar_matriz_aumentada(datos["aug"])),
            "vectores": (self.operaciones_widget, lambda w: w.cargar_vectores(
                datos["v1"], datos.get("v2"), datos.get("op", 0), datos.get("c"))),
            "det": (self.determinantes_widget, lambda w: w.cargar_determinante(datos["A"], datos.get("metodo", "reduccion"))),
            "cramer": (self.determinantes_widget, lambda w: w.cargar_cramer(datos["aug"])),
            "lu": (self.lu_widget, lambda w: w.cargar(datos["A"], datos["b"])),
            "matrices": (self.operaciones_widget,
                         lambda w: w.cargar_matrices(datos["op"], datos["A"], datos.get("B"), datos.get("c"))),
            "inversa": (self.operaciones_widget,
                        lambda w: w.cargar_matrices(5 if datos.get("metodo") == "gauss" else 6, datos["A"])),
            "comb_lineal": (self.operaciones_widget, lambda w: w.cargar_comb_lineal(datos["columnas"], datos["b"])),
            "independencia": (self.operaciones_widget, lambda w: w.cargar_independencia(datos["vectores"])),
            "biseccion": (self.metodos_numericos_widget, lambda w: w.cargar_biseccion(
                datos["f"], datos["a"], datos["b"], datos["es"], datos["max_iter"], "porcentual")),
            "posicional": (self.metodos_numericos_widget, lambda w: w.cargar_posicional(datos["valor"])),
            "errores": (self.metodos_numericos_widget, lambda w: w.cargar_errores(datos["xv"], datos["xa"])),
            "propagacion": (self.metodos_numericos_widget,
                            lambda w: w.cargar_propagacion(datos["f"], datos["x"], datos["dx"])),
            "iterativos": (self.iterativos_widget, lambda w: w.cargar_sistema(
                datos["A"], datos["b"], datos["es"], "porcentual", metodo=datos.get("metodo", 0))),
            "newton": (self.newton_widget, lambda w: w.cargar(datos["f"], datos["x0"], datos["es"],
                                                              datos.get("max_iter", 50))),
        }
        if modulo not in destinos:
            return
        widget, cargar = destinos[modulo]
        cargar(widget)
        indice = self.modulos.index(widget)
        # El selector «Guía del examen» del módulo muestra qué numeral está cargado
        selector = self.selectores_guia[indice]
        if selector is not None:
            for i in range(1, selector.count()):
                dato = selector.itemData(i)
                if dato and dato["numero"] == datos.get("numero"):
                    selector.setCurrentIndex(i)
                    break
        self.activar_modulo(indice)
        if modulo == "forma":
            # ¿Está la matriz en forma escalonada? (botón «¿Escalonada?» del módulo)
            widget.analizar_forma_actual()
        elif hasattr(widget, "accion_principal"):
            widget.accion_principal()

    def _cambiar_sonido(self, activo):
        sonido.activar(activo)
        self.ajustes.setValue("sonido", "true" if activo else "false")
        sonido.reproducir()

    def _elegir_desde_menu(self, idx):
        self.activar_modulo(idx)
        self.cerrar_paneles()

    def _accion_principal(self):
        actual = self.stack.currentWidget()
        if hasattr(actual, "accion_principal"):
            actual.accion_principal()

    # ── Paneles deslizables ──────────────────────────────────────────

    def abrir_menu(self):
        self._abrir_panel(self.drawer, QPoint(-ANCHO_MENU, 0), QPoint(0, 0))

    def abrir_teoremas(self):
        ancho = self.central.width()
        self._abrir_panel(self.sheet, QPoint(ancho, 0), QPoint(ancho - ANCHO_TEOREMAS, 0))

    def _abrir_panel(self, panel, desde, hasta):
        if self._panel_abierto is panel:
            return
        self.cerrar_paneles(animar=False)
        self._panel_abierto = panel
        self.scrim.setGeometry(self.central.rect())
        self.scrim.show()
        self.scrim.raise_()
        animar_propiedad(self.opacidad_scrim, b"opacity", self.opacidad_scrim.opacity(), 1.0, NORMAL, padre=self)
        panel.setFixedHeight(self.central.height())
        panel.move(desde)
        panel.show()
        panel.raise_()
        # Entrada con un leve rebote de resorte; la salida es más corta y sin rebote
        animar_propiedad(panel, b"pos", desde, hasta, PANEL, curva_resorte(), padre=self)

    def cerrar_paneles(self, animar=True):
        panel = self._panel_abierto
        if panel is None:
            return
        self._panel_abierto = None
        destino = QPoint(-ANCHO_MENU, 0) if panel is self.drawer else QPoint(self.central.width(), 0)
        if not animar:
            self.scrim.hide()
            self.opacidad_scrim.setOpacity(0.0)
            panel.hide()
            return
        fondo = animar_propiedad(self.opacidad_scrim, b"opacity", self.opacidad_scrim.opacity(), 0.0,
                                 RAPIDA + 40, curva_entrada_salida(), padre=self)
        fondo.finished.connect(lambda: self.scrim.hide() if self._panel_abierto is None else None)
        anim = animar_propiedad(panel, b"pos", panel.pos(), destino, NORMAL,
                                QEasingCurve(QEasingCurve.Type.InCubic), padre=self)
        anim.finished.connect(lambda p=panel: p.hide() if self._panel_abierto is not p else None)

    def keyPressEvent(self, event):
        # Esc llega aquí solo si ningún editor lo usó (p. ej. para cancelar una celda)
        if event.key() == Qt.Key.Key_Escape and self._panel_abierto is not None:
            self.cerrar_paneles()
            return
        super().keyPressEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._panel_abierto is not None:
            self.scrim.setGeometry(self.central.rect())
            self._panel_abierto.setFixedHeight(self.central.height())
            if self._panel_abierto is self.sheet:
                self.sheet.move(self.central.width() - ANCHO_TEOREMAS, 0)

    # ── Tema ─────────────────────────────────────────────────────────

    def _tema_efectivo(self):
        if self.preferencia_tema != "sistema":
            return self.preferencia_tema
        # Windows, macOS y los escritorios Linux modernos informan su esquema;
        # si el sistema no lo informa se usa el claro
        esquema = QApplication.styleHints().colorScheme()
        return "oscuro" if esquema == Qt.ColorScheme.Dark else "claro"

    def elegir_tema(self, preferencia):
        """Opción del menú de ajustes: 'sistema', 'oscuro' o 'claro'. Se recuerda entre sesiones."""
        self.preferencia_tema = preferencia
        self.ajustes.setValue("tema", preferencia)
        self.aplicar_tema(self._tema_efectivo())

    def _al_cambiar_esquema_sistema(self, _esquema):
        if self.preferencia_tema == "sistema":
            self.aplicar_tema(self._tema_efectivo())

    def aplicar_tema(self, tema):
        """Aplica la paleta 'oscuro' o 'claro' a toda la ventana."""
        self.tema = tema
        paleta = dict(TEMAS[tema], on_red="#FFFFFF")
        if self.enfasis:
            paleta.update(colores_enfasis(self.enfasis))
        mono = fuente_mono().family()
        sans = QApplication.font().family()
        # Las imágenes que usa la hoja de estilo se dibujan en el color del tema
        rutas = {}
        for nombre, color in (("chevron", paleta["muted"]), ("check", paleta["text"])):
            ruta = os.path.join(tempfile.gettempdir(), f"calculadora_{nombre}_{tema}.png")
            icono(nombre, color, 12).pixmap(24, 24).save(ruta)
            rutas[nombre] = ruta.replace("\\", "/")
        self.setStyleSheet(construir_estilo(tema, mono=mono, sans=sans, flecha=rutas["chevron"],
                                            check=rutas["check"], enfasis=self.enfasis or None))
        self.acciones_tema[self.preferencia_tema].setChecked(True)
        self.acciones_enfasis[self._clave_enfasis()].setChecked(True)
        for b in (self.btn_menu, self.btn_ajustes, self.btn_papel, self.btn_teoremas,
                  self.btn_cerrar_menu, self.btn_cerrar_teoremas, self.btn_cerrar_papel):
            b.aplicar_tema(paleta)
        self.btn_ajustes_menu.setIcon(icono("ajustes", paleta["muted"], 18))
        for b in self.items_riel:
            b.setIcon(icono_estados(b.property("nombre_icono"), paleta["muted"], paleta["text"], 22))
        for item in self.items_menu:
            item.aplicar_tema(paleta)
        for w in self.modulos:
            if hasattr(w, "aplicar_tema"):
                w.aplicar_tema(paleta)
        # Las líneas de la cuadrícula las pinta cada tabla, no la hoja de estilo
        for tabla in self.findChildren(TablaMatriz):
            tabla.aplicar_tema(paleta)
