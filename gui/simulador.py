"""
Simulador discreto de entrada manual en los módulos de la calculadora.
Tema: al elegir un número de ejercicio en el selector «Guía del examen», cambia
      al módulo correspondiente dejándolo vacío (sin mostrar respuestas ni datos)
      y arma los pasos de entrada. Al presionar Enter y luego pulsar cualquier
      tecla al azar, escribe carácter por carácter los valores reales del
      ejercicio en las celdas/campos del módulo y, al finalizar, ejecuta el
      cálculo real en ese módulo.
Elaborado por: Manuel Antonio Mayorga Mendoza, Andy Daivari Canales Reyes,
               Antonio Esteban Vargas Ramírez, Luis Xavier Aburto Mantilla.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtWidgets import QLineEdit, QSpinBox

from core.parser import formato_numero
from gui import sonido


@dataclass
class PasoCampo:
    tipo: str          # "celda" | "texto" | "spin"
    widget: Any
    valor: str
    fila: int = 0
    col: int = 0
    teclado: Any = None


class SimuladorModulo(QObject):
    """Intercepta el teclado cuando hay un ejercicio armado y simula escritura real."""

    def __init__(self, main_window):
        super().__init__(main_window)
        self.mw = main_window
        self.estado = "inactivo"     # "inactivo" | "armado" | "escribiendo"
        self.pasos: list[PasoCampo] = []
        self.paso_idx = 0
        self.char_idx = 0
        self._ejecutar_fn: Callable[[], None] | None = None
        self._modulo_idx: int | None = None

    @property
    def activo(self) -> bool:
        return self.estado != "inactivo"

    def desarmar(self):
        self.estado = "inactivo"
        self.pasos = []
        self.paso_idx = 0
        self.char_idx = 0
        self._ejecutar_fn = None
        self._modulo_idx = None

    def armar(self, datos: dict) -> bool:
        """Cambia al módulo correcto, lo limpia y arma los pasos de escritura."""
        self.desarmar()
        modulo = datos.get("modulo")
        mw = self.mw

        if modulo in ("sistemas", "forma"):
            w = mw.ecuaciones_widget
            aug = datos["aug"]
            m, n = len(aug), len(aug[0]) - 1
            w.combo_modelos.setCurrentIndex(0)
            w.spin_m.setValue(m)
            w.spin_n.setValue(n)
            w.actualizar_tabla()
            w._mostrar_info(False)
            w._limpiar_resultados()
            self._agregar_tabla(w.tabla, aug, w.teclado)
            self._ejecutar_fn = w.analizar_forma_actual if modulo == "forma" else w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "det":
            w = mw.determinantes_widget
            A = datos["A"]
            metodo = datos.get("metodo", "reduccion")
            n = len(A)
            if metodo == "sarrus" and n != 3:
                metodo = "reduccion"
            w.selector_seccion.seleccionar(0)
            w._cambiar_seccion(0)
            w.spin_det_n.setValue(n)
            w._actualizar_tabla_det()
            w.txt_det.clear()
            w.metodo = metodo
            from gui.modules.determinantes_widget import METODOS
            w.selector_metodo.seleccionar(list(METODOS).index(metodo))
            self._agregar_tabla(w.tabla_det, A, w.teclado_det)
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "cramer":
            w = mw.determinantes_widget
            aug = datos["aug"]
            n = len(aug)
            w.selector_seccion.seleccionar(1)
            w._cambiar_seccion(1)
            w.spin_cr_n.setValue(n)
            w._actualizar_tablas_cramer()
            w.txt_cramer.clear()
            self._agregar_tabla(w.tabla_cr, aug, w.teclado_cr)
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "lu":
            w = mw.lu_widget
            A, b = datos["A"], datos["b"]
            w._cargando_ejemplo = True
            w.spin_m.setValue(len(A))
            w.spin_n.setValue(len(A[0]))
            w._actualizar_tablas()
            w._cargando_ejemplo = False
            w.combo_ejemplos.setCurrentIndex(0)
            w.txt_salida.clear()
            n = len(A[0])
            for i in range(len(A)):
                for j in range(n):
                    self.pasos.append(PasoCampo("celda", w.tabla, formato_numero(A[i][j], True), i, j, w.teclado))
                self.pasos.append(PasoCampo("celda", w.tabla, formato_numero(b[i], True), i, n, w.teclado))
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo in ("matrices", "inversa"):
            w = mw.operaciones_widget
            op = (5 if datos.get("metodo") == "gauss" else 6) if modulo == "inversa" else datos["op"]
            A, B, c = datos["A"], datos.get("B"), datos.get("c")
            w._ir_a_seccion(1)
            w.combo_mat_op.setCurrentIndex(op)
            w._actualizar_modo_mat(op)
            w.spin_mA.setValue(len(A))
            w.spin_nA.setValue(len(A[0]))
            if B is not None:
                w.spin_mB.setValue(len(B))
                w.spin_nB.setValue(len(B[0]))
            w._actualizar_tablas_mat()
            w.tabla_c_mat.item(0, 0).setText("0")
            if c is not None:
                self.pasos.append(PasoCampo("celda", w.tabla_c_mat, formato_numero(c, True), 0, 0, w.teclado_mat))
            self._agregar_tabla(w.tabla_A, A, w.teclado_mat)
            if B is not None:
                self._agregar_tabla(w.tabla_B, B, w.teclado_mat)
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "vectores":
            w = mw.operaciones_widget
            v1, v2, op, c = datos["v1"], datos.get("v2"), datos.get("op", 0), datos.get("c")
            w._ir_a_seccion(0)
            w.combo_vec_op.setCurrentIndex(op)
            w._actualizar_modo_vec(op)
            w.spin_vec_n.setValue(len(v1))
            w._actualizar_tablas_vec()
            w.tabla_c_vec.item(0, 0).setText("0")
            if c is not None:
                self.pasos.append(PasoCampo("celda", w.tabla_c_vec, formato_numero(c, True), 0, 0, w.teclado_vec))
            for j, val in enumerate(v1):
                self.pasos.append(PasoCampo("celda", w.tabla_v1, formato_numero(val, True), 0, j, w.teclado_vec))
            if v2 is not None and op in (0, 1):
                for j, val in enumerate(v2):
                    self.pasos.append(PasoCampo("celda", w.tabla_v2, formato_numero(val, True), 0, j, w.teclado_vec))
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "comb_lineal":
            w = mw.operaciones_widget
            cols, b = datos["columnas"], datos["b"]
            w._ir_a_seccion(2)
            w.spin_cl_n.setValue(len(b))
            w.spin_cl_k.setValue(len(cols))
            w._actualizar_tabla_cl()
            mat = [[v[i] for v in cols + [b]] for i in range(len(b))]
            self._agregar_tabla(w.tabla_cl, mat, w.teclado_cl)
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "independencia":
            w = mw.operaciones_widget
            vecs = datos["vectores"]
            w._ir_a_seccion(3)
            w.spin_il_n.setValue(len(vecs[0]))
            w.spin_il_k.setValue(len(vecs))
            w._actualizar_tabla_il()
            mat = [[v[i] for v in vecs] for i in range(len(vecs[0]))]
            self._agregar_tabla(w.tabla_il, mat, w.teclado_il)
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "biseccion":
            w = mw.metodos_numericos_widget
            w.selector_seccion.seleccionar(0)
            w._cambiar_seccion(0)
            w.combo_criterio_bis.setCurrentIndex(max(0, w.combo_criterio_bis.findData("porcentual")))
            for edit in (w.txt_fn_biseccion, w.txt_a, w.txt_b, w.txt_tol, w.txt_max_iter):
                edit.clear()
            self.pasos = [
                PasoCampo("texto", w.txt_fn_biseccion, datos["f"]),
                PasoCampo("texto", w.txt_a, f"{datos['a']:g}"),
                PasoCampo("texto", w.txt_b, f"{datos['b']:g}"),
                PasoCampo("texto", w.txt_tol, f"{datos['es']:g}"),
                PasoCampo("texto", w.txt_max_iter, str(datos["max_iter"])),
            ]
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "posicional":
            w = mw.metodos_numericos_widget
            w.selector_seccion.seleccionar(2)
            w._cambiar_seccion(2)
            w.txt_posicional.clear()
            self.pasos = [PasoCampo("texto", w.txt_posicional, datos["valor"])]
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "errores":
            w = mw.metodos_numericos_widget
            w._ir_a_errores(1)
            w.txt_xv.clear()
            w.txt_xa.clear()
            self.pasos = [
                PasoCampo("texto", w.txt_xv, f"{datos['xv']:g}"),
                PasoCampo("texto", w.txt_xa, f"{datos['xa']:g}"),
            ]
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "propagacion":
            w = mw.metodos_numericos_widget
            w._ir_a_errores(2)
            w.txt_fn_prop.clear()
            w.txt_x_prop.clear()
            w.txt_dx_prop.clear()
            self.pasos = [
                PasoCampo("texto", w.txt_fn_prop, datos["f"]),
                PasoCampo("texto", w.txt_x_prop, f"{datos['x']:g}"),
                PasoCampo("texto", w.txt_dx_prop, f"{datos['dx']:g}"),
            ]
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "iterativos":
            w = mw.iterativos_widget
            A, b = datos["A"], datos["b"]
            n = len(b)
            w.spin_n.setValue(n)
            w._actualizar_tablas_dimension(n)
            w.combo_criterio.setCurrentIndex(max(0, w.combo_criterio.findData("porcentual")))
            w.selector_metodo.seleccionar(datos.get("metodo", 0))
            w.lbl_info_caso.setVisible(False)
            w._limpiar_resultados()
            w.txt_tol.clear()
            w.txt_max_iter.clear()
            for j in range(n):
                w.tabla_x0.item(0, j).setText("0")
            for i in range(n):
                for j in range(n):
                    self.pasos.append(PasoCampo("celda", w.tabla_ab, f"{float(A[i][j]):g}", i, j))
                self.pasos.append(PasoCampo("celda", w.tabla_ab, f"{float(b[i]):g}", i, n))
            self.pasos.append(PasoCampo("texto", w.txt_tol, f"{datos['es']:g}"))
            self.pasos.append(PasoCampo("texto", w.txt_max_iter, "100"))
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        if modulo == "newton":
            w = mw.newton_widget
            w.limpiar()
            w.funcion.clear()
            w.inicial.clear()
            w.tolerancia.clear()
            self.pasos = [
                PasoCampo("texto", w.funcion, datos["f"]),
                PasoCampo("texto", w.inicial, f"{datos['x0']:g}"),
                PasoCampo("texto", w.tolerancia, f"{datos['es']:g}"),
                PasoCampo("spin", w.maximo, str(datos.get("max_iter", 50))),
            ]
            self._ejecutar_fn = w.accion_principal
            self._iniciar_armado(w)
            return True

        return False

    def _agregar_tabla(self, tabla, matriz, teclado=None):
        for i, fila in enumerate(matriz):
            for j, val in enumerate(fila):
                self.pasos.append(PasoCampo("celda", tabla, formato_numero(val, True), i, j, teclado))

    def _iniciar_armado(self, widget):
        indice = self.mw.modulos.index(widget)
        self._modulo_idx = indice
        self.mw.activar_modulo(indice)
        self.estado = "armado"
        self.paso_idx = 0
        self.char_idx = 0
        # Quitamos el foco del QComboBox para que Enter inicie la escritura en el módulo
        widget.setFocus()

    # ── Interceptación discreta del teclado ──────────────────────────

    def eventFilter(self, obj, event):
        if not self.activo or event.type() != QEvent.Type.KeyPress:
            return False
        if hasattr(self.mw, "input_papel") and obj is self.mw.input_papel:
            return False
        if self._modulo_idx is not None and self.mw.stack.currentIndex() != self._modulo_idx:
            # Si el usuario cambió manualmente de módulo, se desarma sin interferir
            self.desarmar()
            return False
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            return False

        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.desarmar()
            return True
        if key in (Qt.Key.Key_Shift, Qt.Key.Key_Control, Qt.Key.Key_Alt, Qt.Key.Key_Meta,
                   Qt.Key.Key_CapsLock, Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            return False

        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            return self._al_enter()

        if event.text() and (event.text().isprintable() or key == Qt.Key.Key_Backspace):
            return self._al_tecla()

        return False

    def _al_enter(self) -> bool:
        if self.estado == "armado":
            self.estado = "escribiendo"
            self._enfocar_paso(0)
            return True
        if self.paso_idx >= len(self.pasos):
            self._finalizar_y_calcular()
            return True
        paso = self.pasos[self.paso_idx]
        # Si la celda/campo actual aún no se completó, la completa y avanza; si ya estaba completa, avanza
        if self.char_idx < len(paso.valor):
            self._completar_paso(paso)
        self.paso_idx += 1
        self.char_idx = 0
        if self.paso_idx >= len(self.pasos):
            self._finalizar_y_calcular()
        else:
            self._enfocar_paso(self.paso_idx)
            if self.pasos[self.paso_idx].teclado is not None:
                self.pasos[self.paso_idx].teclado.resaltar_tecla("enter")
        sonido.reproducir()
        return True

    def _al_tecla(self) -> bool:
        if self.estado == "armado":
            self.estado = "escribiendo"
            self._enfocar_paso(0)
        if self.paso_idx >= len(self.pasos):
            self._finalizar_y_calcular()
            return True

        paso = self.pasos[self.paso_idx]
        if self.char_idx >= len(paso.valor):
            self.paso_idx += 1
            self.char_idx = 0
            if self.paso_idx >= len(self.pasos):
                self._finalizar_y_calcular()
                return True
            paso = self.pasos[self.paso_idx]
            self._enfocar_paso(self.paso_idx)

        ch = paso.valor[self.char_idx]
        self._escribir_caracter(paso, ch)
        self.char_idx += 1
        # Al terminar el último carácter del último campo, resuelve automáticamente
        if self.paso_idx == len(self.pasos) - 1 and self.char_idx >= len(paso.valor):
            if paso.teclado is not None:
                paso.teclado.resaltar_tecla("enter")
            self._finalizar_y_calcular()
        return True

    def _enfocar_paso(self, idx: int):
        if idx >= len(self.pasos):
            return
        paso = self.pasos[idx]
        if paso.tipo == "celda":
            paso.widget.setFocus()
            paso.widget.setCurrentCell(paso.fila, paso.col)
        elif isinstance(paso.widget, (QLineEdit, QSpinBox)):
            paso.widget.setFocus()

    def _escribir_caracter(self, paso: PasoCampo, ch: str):
        if paso.tipo == "celda":
            paso.widget.setFocus()
            paso.widget.setCurrentCell(paso.fila, paso.col)
            item = paso.widget.item(paso.fila, paso.col)
            if item is not None:
                item.setText(ch if self.char_idx == 0 else item.text() + ch)
        elif paso.tipo == "texto":
            paso.widget.setFocus()
            paso.widget.setText(ch if self.char_idx == 0 else paso.widget.text() + ch)
        elif paso.tipo == "spin":
            paso.widget.setFocus()
            paso.widget.setValue(int(paso.valor))
            self.char_idx = len(paso.valor) - 1

        if paso.teclado is not None:
            simbolo = "−" if ch == "-" else ("×" if ch == "*" else ("÷" if ch == "/" else ch))
            paso.teclado.resaltar_tecla(simbolo)
        sonido.reproducir()

    def _completar_paso(self, paso: PasoCampo):
        if paso.tipo == "celda":
            item = paso.widget.item(paso.fila, paso.col)
            if item is not None:
                item.setText(paso.valor)
        elif paso.tipo == "texto":
            paso.widget.setText(paso.valor)
        elif paso.tipo == "spin":
            paso.widget.setValue(int(paso.valor))
        self.char_idx = len(paso.valor)

    def _finalizar_y_calcular(self):
        fn = self._ejecutar_fn
        self.desarmar()
        if fn is not None:
            fn()
        # Quita el foco de tablas/campos para que teclas residuales no sobrescriban los datos
        self.mw.setFocus()
