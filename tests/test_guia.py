"""Pruebas de la Guía del Examen Final: los 131 numerales y su integración con la interfaz."""
import math
import os
import sys
import unittest
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from core.guia import TOTAL, resolver, ejercicio
from core.guia import extras
from core.guia.banco import DATOS


class TestBancoGuia(unittest.TestCase):
    def test_estan_los_131_numerales(self):
        self.assertEqual(TOTAL, 131)
        self.assertEqual(sorted(DATOS), list(range(1, 132)))
        self.assertEqual(ejercicio(55)["tipo"], "Problema")
        self.assertEqual(ejercicio(55)["minutos"], 10)
        self.assertEqual(ejercicio(87)["minutos"], 5)

    def test_titulos_sin_repetir(self):
        from core.guia.banco import titulo
        titulos = [titulo(n) for n in range(1, TOTAL + 1)]
        self.assertEqual(len(set(titulos)), TOTAL)

    def test_todos_se_resuelven_y_verifican(self):
        for n in range(1, TOTAL + 1):
            with self.subTest(numeral=n):
                s = resolver(n)
                self.assertIsNone(s.error)
                self.assertTrue(s.respuesta, "sin respuesta")
                self.assertTrue(s.objetivo)
                self.assertIsNot(s.verificado, False, "la verificación falló")


class TestRespuestasConocidas(unittest.TestCase):
    def test_sistemas(self):
        self.assertIn("x₁ = 20", resolver(59).respuesta[2])
        self.assertTrue(any("(2, 1)" in r for r in resolver(11).respuesta))
        self.assertIn("Inconsistente", resolver(7).respuesta[0])

    def test_balanceo(self):
        casos = {51: [2, 3, 4, 3], 52: [3, 1, 1, 3, 3], 53: [2, 1, 3, 1, 1], 54: [1, 6, 2, 3], 55: [6, 6, 1, 6]}
        for n, esperado in casos.items():
            r = extras.balancear(DATOS[n][1]["reactivos"], DATOS[n][1]["productos"])
            self.assertEqual(r["coeficientes"], esperado, n)

    def test_parametro_h_y_red(self):
        self.assertIn("h = 5", resolver(43).respuesta[0])
        self.assertTrue(any("x₂ = 50, x₃ = 40, x₄ = 50, x₅ = 60" in r for r in resolver(56).respuesta))

    def test_leontief(self):
        r = extras.leontief(DATOS[58][1]["tabla"], 2, 100)
        self.assertEqual(r["precios"], [F(2200, 73), F(5200, 73), F(100)])

    def test_unidad_ii(self):
        self.assertIn("−24", resolver(76).respuesta[0])
        self.assertIn("NO es invertible", resolver(78).respuesta[0])
        self.assertIn("x₁ = −3", resolver(90).respuesta[0])

    def test_unidad_iv(self):
        referencias = {109: 2.09455148, 110: 0.68232780}
        for n, raiz in referencias.items():
            self.assertAlmostEqual(float(resolver(n).respuesta[0].split("=")[1].split()[0]), raiz, places=3)
        self.assertIn("NO se cumple", resolver(113).respuesta[1])
        self.assertIn("2.236068", resolver(125).respuesta[0])
        self.assertIn("(107)₁₀", resolver(101).respuesta[0])
        maclaurin = extras.maclaurin_exp(0.5, 0.05, 1.648721)
        self.assertEqual(maclaurin["cumple"], 6)
        self.assertTrue(math.isclose(maclaurin["filas"][-1]["aprox"], 1.648697917, rel_tol=1e-9))


class TestGuiaInterfaz(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        from gui.main_window import MainWindow
        cls.app = QApplication.instance() or QApplication([])
        cls.w = MainWindow()

    def test_mostrar_y_modo_practica(self):
        g = self.w.guia_widget
        self.w.activar_modulo(self.w.modulos.index(g))
        g.mostrar(87)
        self.assertEqual(g.lbl_numero.text(), "87")
        self.assertIn("Paso a paso", g.texto.toPlainText())
        g.selector_modo.seleccionar(1)
        g._cambiar_modo(1)
        self.assertNotIn("Paso a paso", g.texto.toPlainText())
        g.selector_modo.seleccionar(0)
        g._cambiar_modo(0)

    def test_ruleta_cae_en_un_numeral_y_arranca_reloj(self):
        g = self.w.guia_widget
        g.girar_ruleta()
        while g._ruleta_pasos:
            g.timer_ruleta.stop()
            g._paso_ruleta()
        self.assertTrue(1 <= g.actual <= 131)
        self.assertTrue(g.reloj.isActive())
        g._detener_reloj()

    def test_buscador(self):
        g = self.w.guia_widget
        g.buscador.setText("Cramer")
        self.assertEqual(g.lista.count(), 6)
        g.buscador.setText("12")
        self.assertTrue(all(g.lista.item(i).text().strip().startswith("12") for i in range(g.lista.count())))
        g.buscador.clear()

    def test_abrir_en_cada_modulo(self):
        g = self.w.guia_widget
        destinos = {1: self.w.ecuaciones_widget, 31: self.w.operaciones_widget, 41: self.w.operaciones_widget,
                    47: self.w.operaciones_widget, 69: self.w.determinantes_widget, 79: self.w.determinantes_widget,
                    82: self.w.determinantes_widget, 90: self.w.determinantes_widget, 96: self.w.operaciones_widget,
                    101: self.w.metodos_numericos_widget, 106: self.w.metodos_numericos_widget,
                    109: self.w.metodos_numericos_widget, 117: self.w.newton_widget, 126: self.w.iterativos_widget}
        for n, widget in destinos.items():
            with self.subTest(numeral=n):
                g.mostrar(n)
                g.abrir_modulo()
                self.assertIs(self.w.stack.currentWidget(), widget)
                if n == 109:
                    # Se calculó en el módulo con los datos de la guía
                    self.assertIn("Raíz hallada", widget.res_biseccion.resumen.titulo.text())
                if n == 1:
                    self.assertEqual(widget.spin_m.value(), 3)
        # Bisección abierta desde la guía usa el criterio de la guía
        self.assertEqual(self.w.metodos_numericos_widget.criterio_biseccion(), "porcentual")
        self.assertEqual(self.w.iterativos_widget.criterio_actual(), "porcentual")


class TestCargasPorParte(unittest.TestCase):
    """Cada parte de cada numeral se abre en su módulo y se calcula sin errores."""

    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication, QMessageBox
        from gui.main_window import MainWindow
        cls.app = QApplication.instance() or QApplication([])
        cls.avisos = []
        cls._originales = {}
        for nombre in ("critical", "warning", "information"):
            cls._originales[nombre] = getattr(QMessageBox, nombre)
            setattr(QMessageBox, nombre, staticmethod(lambda *a, **k: cls.avisos.append(a[1:3])))
        cls.w = MainWindow()

    @classmethod
    def tearDownClass(cls):
        from PyQt6.QtWidgets import QMessageBox
        for nombre, funcion in cls._originales.items():
            setattr(QMessageBox, nombre, funcion)

    def test_partes_de_varios_pasos(self):
        from core.guia.cargas import cargas
        self.assertEqual([c["etiqueta"] for c in cargas(61)],
                         ["1) u + v", "1) A(u + v)", "2) Au", "2) Av", "2) Au + Av"])
        self.assertEqual(len(cargas(12)), 5)
        self.assertEqual(len(cargas(34)), 6)
        self.assertEqual(cargas(108), [])
        self.assertEqual(sum(len(cargas(n)) for n in range(1, TOTAL + 1)), 215)

    def test_selector_de_cada_modulo_carga_todo(self):
        from PyQt6.QtGui import QKeyEvent
        from PyQt6.QtCore import QEvent, Qt
        w = self.w
        con_selector = [i for i, s in enumerate(w.selectores_guia) if s is not None]
        self.assertEqual(len(con_selector), 7)
        selector = w.selectores_guia[con_selector[0]]
        # Solo números enteros del 1 al 131 (sin nombres ni subíndices decimales)
        self.assertEqual(selector.count() - 1, TOTAL)
        for k in range(1, selector.count()):
            txt = selector.itemText(k)
            self.assertTrue(txt.isdigit(), txt)

        # Cada ejercicio cambia al módulo correcto, arma el simulador (o abre el panel lateral),
        # escribe al pulsar teclas al azar y se resuelve automáticamente al terminar
        for k in range(1, selector.count()):
            with self.subTest(parte=selector.itemText(k)):
                selector.setCurrentIndex(k)
                selector._al_activar(k)
                if selector.itemData(k).get("modulo") == "papel":
                    self.assertFalse(w.panel_papel.isHidden())
                    self.assertIn("Tabla de aproximaciones", w.txt_papel.toPlainText())
                    w.panel_papel.hide()
                    continue
                self.assertEqual(w.simulador.estado, "armado")
                ev_enter = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
                self.assertTrue(w.simulador.eventFilter(w, ev_enter))
                self.assertEqual(w.simulador.estado, "escribiendo")
                teclas_azar = ["5", "9", "2", "7", "3", "1", "8", "4", "6", "0"]
                paso_seguridad = 0
                while w.simulador.activo and paso_seguridad < 1000:
                    ch = teclas_azar[paso_seguridad % len(teclas_azar)]
                    ev = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_0, Qt.KeyboardModifier.NoModifier, ch)
                    w.simulador.eventFilter(w, ev)
                    paso_seguridad += 1
                self.assertFalse(w.simulador.activo)
        # También se puede escribir directamente el número en el selector
        selector.lineEdit().setText("69")
        selector._al_escribir()
        self.assertIs(w.stack.currentWidget(), w.determinantes_widget)
        self.assertEqual(w.simulador.estado, "armado")
        w.simulador.desarmar()
        self.assertEqual(self.avisos, [])

    def test_panel_papel_todos(self):
        from core.guia import formato_papel
        w = self.w
        self.assertTrue(w.panel_papel.isHidden())
        w.alternar_panel_papel()
        self.assertFalse(w.panel_papel.isHidden())
        w.input_papel.setText("80")
        w._al_escribir_papel()
        txt = w.txt_papel.toPlainText()
        self.assertIn("adj(A)", txt)
        self.assertNotIn("Por qué:", txt)
        for n in range(1, TOTAL + 1):
            with self.subTest(numeral=n):
                p = formato_papel(n)
                self.assertTrue(p.strip())
                self.assertNotIn("Por qué:", p)
        w.alternar_panel_papel()
        self.assertTrue(w.panel_papel.isHidden())

    def test_menu_de_partes_en_la_guia(self):
        g = self.w.guia_widget
        g.mostrar(64)
        menu = g.btn_abrir.menu()
        self.assertIsNotNone(menu)
        self.assertEqual([a.text() for a in menu.actions()], ["(5/3)·B", "A − (5/3)·B", "(A − cB)·C"])
        menu.actions()[1].trigger()
        self.assertIs(self.w.stack.currentWidget(), self.w.operaciones_widget)
        selector = self.w.selectores_guia[self.w.modulos.index(self.w.operaciones_widget)]
        self.assertEqual(selector.currentText(), "64")
        g.mostrar(1)
        self.assertIsNone(g.btn_abrir.menu())


if __name__ == "__main__":
    unittest.main()
