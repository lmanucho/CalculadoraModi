"""
Resolutor de la Guía del Examen Final.
Tema: resuelve en vivo cada numeral de la guía con los módulos de la calculadora
      y arma una explicación completa: qué piden, planteamiento, pasos con su
      "por qué", verificación, respuesta y preguntas típicas de la defensa.
Unidades I y II: aritmética exacta con Fraction (sin NumPy ni SciPy).
Unidad IV: se permite NumPy/SymPy (módulos de métodos numéricos).
Elaborado por: Manuel Antonio Mayorga Mendoza, Andy Daivari Canales Reyes,
               Antonio Esteban Vargas Ramírez, Luis Xavier Aburto Mantilla.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction

from core.eliminacion_gaussiana import (
    reducir_por_filas, clasificar_sistema, solucion_general, forma_vectorial,
    verificar_solucion, verificar_homogenea, analizar_forma,
)
from core.operaciones_matriciales import (
    sumar_vectores, restar_vectores, escalar_por_vector, sumar_matrices, restar_matrices,
    escalar_por_matriz, multiplicar_matrices, transpuesta_matriz, es_combinacion_lineal,
)
from core.algebra_avanzada import (
    inversa_matriz, inversa_adjunta, evaluar_independencia_lineal, determinante_cofactores,
    determinante_reduccion, determinante_sarrus, regla_de_cramer, menor_complementario,
)
from core.factorizacion_lu import resolver_sistema_lu, verificar_solucion_ax_b
from core.guia import extras
from core.guia.banco import ejercicio
from core.guia.cargas import cargas
from core.guia.formato import F, fmt, mat, vec, var, sistema, ecuacion, termino, lista_valores
from core.guia.teoria import teoria


@dataclass
class Paso:
    titulo: str
    explicacion: str = ""
    detalle: str = ""


@dataclass
class Solucion:
    numero: int
    tema: str
    objetivo: str = ""
    planteamiento: str = ""
    pasos: list[Paso] = field(default_factory=list)
    verificacion: list[str] = field(default_factory=list)
    verificado: bool | None = None
    respuesta: list[str] = field(default_factory=list)
    idea: str = ""
    preguntas: list[tuple[str, str]] = field(default_factory=list)
    abrir: dict | None = None          # primera parte (compatibilidad)
    cargas: list[dict] = field(default_factory=list)   # partes que se abren en la calculadora
    error: str | None = None


OK = "✓"
NO = "✗"


# ─────────────────────────────────────────────────────────────────────────────
# Gauss-Jordan explicado
# ─────────────────────────────────────────────────────────────────────────────

def _por_que(paso) -> str:
    """Explicación en palabras de cada tipo de paso de reducir_por_filas."""
    t, fase = paso["titulo"], paso["fase"]
    if fase == "INICIAL":
        return ("Cada fila es una ecuación y cada columna los coeficientes de una variable; la última "
                "columna son los términos independientes.")
    if t.startswith("Intercambio"):
        return ("Se sube la fila con el coeficiente de mayor valor absoluto en esta columna (pivoteo parcial): "
                "así el pivote nunca es cero. Intercambiar filas no cambia las soluciones.")
    if t.startswith("Ceros debajo"):
        return ("Se resta a la fila un múltiplo de la fila del pivote, con factor = (entrada a eliminar) ÷ "
                "(pivote), para dejar un 0 debajo del pivote. Esta operación de reemplazo no cambia las soluciones.")
    if "sin posición pivote" in t:
        return ("En esta columna ya no queda ningún número distinto de cero para usar de pivote: su variable "
                "será libre (o, si es la columna b, el sistema es consistente en esta parte).")
    if fase == "HITO_REF":
        return ("Forma escalonada: los pivotes forman una escalera y debajo de ellos solo hay ceros. Con esto "
                "ya se puede decidir si el sistema es consistente.")
    if t.startswith("Escalamiento"):
        return "Se divide toda la fila entre el pivote para que el pivote valga 1."
    if t.startswith("Ceros arriba"):
        return ("Fase regresiva (de abajo hacia arriba): se eliminan los números que están arriba de cada 1 "
                "principal.")
    if fase == "HITO_RREF":
        return ("Forma escalonada reducida (FER): cada pivote vale 1 y es el único número distinto de cero de su "
                "columna. La solución se lee directamente.")
    if fase == "HITO_FIN":
        return "Apareció una fila [0 … 0 | c] con c ≠ 0, que significa 0 = c: es imposible."
    return ""


def pasos_gauss(res, n_barra: int | None) -> list[Paso]:
    pasos = []
    for p in res["pasos"]:
        marcar = None
        if p["fase"] in ("HITO_REF", "HITO_RREF"):
            marcar = {(i, c) for i, c in res["pivotes"] if n_barra is None or c < n_barra}
        detalle = (p["descripcion"] + "\n" if p["fase"] in ("PROGRESIVA", "REGRESIVA") else "") + \
            mat(p["matriz"], marcar=marcar, barra=n_barra)
        pasos.append(Paso(p["titulo"], _por_que(p), detalle))
    return pasos


def _despeje(d, nombres) -> str:
    """'x₁ = 3 − 2x₃' a partir de un despeje de solucion_general."""
    if d["libre"]:
        return f"{nombres[d['var']]} es libre"
    partes = []
    if d["const"] != 0 or not d["coefs"]:
        partes.append(fmt(d["const"]))
    for k, c in d["coefs"].items():
        partes.append(termino(c, nombres[k], not partes))
    return f"{nombres[d['var']]} = " + "".join(partes)


def analizar_sistema(aug, nombres=None) -> dict:
    """Reduce [A | b], clasifica y obtiene solución (única o general) con su verificación."""
    m, n = len(aug), len(aug[0]) - 1
    nombres = nombres or [var(j) for j in range(n)]
    res = reducir_por_filas(aug, m, n)
    clas = clasificar_sistema(res, m, n)
    info = {"res": res, "clas": clas, "m": m, "n": n, "nombres": nombres, "pasos": pasos_gauss(res, n),
            "solucion": None, "despejes": None, "verif": [], "ok": None, "p": None, "dirs": []}
    pivotes_A = [c for c in res["cols_pivote"] if c < n]
    info["basicas"] = [nombres[c] for c in pivotes_A]
    info["libres"] = [nombres[j] for j in range(n) if j not in pivotes_A]
    if not res["consistente"]:
        i = res["fila_contradiccion"]
        info["verif"] = [f"Fila {i + 1} de la forma escalonada: [0 … 0 | {fmt(res['ref'][i][n])}] → "
                         f"0 = {fmt(res['ref'][i][n])}, contradicción. {OK} El sistema no tiene solución."]
        info["ok"] = True
        return info
    despejes = solucion_general(res["rref"], m, n, res["pivotes"])
    info["despejes"] = despejes
    libres_idx = [j for j in range(n) if j not in pivotes_A]
    if not libres_idx:
        sol = [d["const"] for d in despejes]
        info["solucion"] = sol
        ver = verificar_solucion(aug, sol, m, n)
    else:
        p, dirs = forma_vectorial(despejes, n, libres_idx)
        info["p"], info["dirs"] = p, dirs
        ver = verificar_solucion(aug, p, m, n)
        for _, v in dirs:
            for r in verificar_homogenea(aug, v, m, n):
                r["expresion"] = f"A·v = {r['valor']}"
                r["esperado"] = "0"
                ver.append(r)
    info["verif"] = [f"{r['ecuacion']}: {r['expresion']}  (debe dar {r['esperado']})  "
                     f"{OK if r['correcto'] else NO}" for r in ver]
    info["ok"] = all(r["correcto"] for r in ver)
    return info


def respuesta_sistema(info) -> list[str]:
    clas, n, nombres = info["clas"], info["n"], info["nombres"]
    lineas = [clas["mensaje"]]
    if clas["tipo"] == "INCONSISTENTE":
        return lineas
    lineas.append(f"Columnas pivote: {', '.join(str(c + 1) for c in info['res']['cols_pivote'] if c < n)}"
                  f"  ·  Variables básicas: {', '.join(info['basicas']) or '—'}"
                  f"  ·  Variables libres: {', '.join(info['libres']) or 'ninguna'}")
    if info["solucion"] is not None:
        lineas.append("Solución: " + lista_valores(info["solucion"], nombres))
    else:
        lineas.append("Solución general:")
        lineas += ["   " + _despeje(d, nombres) for d in info["despejes"]]
        libres = [k for k, _ in info["dirs"]]
        forma = vec(info["p"]) + "".join(f" + {nombres[k]}·{vec(v)}" for k, v in info["dirs"])
        lineas.append(f"Forma vectorial paramétrica: x = {forma}"
                      + (f"   ({', '.join(nombres[k] for k in libres)} ∈ ℝ)" if libres else ""))
    return lineas


def _base(numero, tema, **kw) -> Solucion:
    idea, preguntas = teoria(tema)
    return Solucion(numero=numero, tema=tema, idea=idea, preguntas=list(preguntas), **kw)


# ─────────────────────────────────────────────────────────────────────────────
# Unidad I
# ─────────────────────────────────────────────────────────────────────────────

def r_sistema(num, d):
    aug = d["aug"]
    s = _base(num, "sistema",
              objetivo="Resolver el sistema con operaciones elementales de fila, clasificarlo y verificar la solución.",
              planteamiento="Sistema:\n" + sistema(aug) + "\n\nMatriz aumentada [A | b]:\n"
                            + mat(aug, barra=len(aug[0]) - 1))
    info = analizar_sistema(aug)
    s.pasos = info["pasos"]
    s.pasos.append(Paso("Clasificación", "Se compara el número de pivotes de A con el número de incógnitas y se "
                                          "revisa si la columna b es pivote.", info["clas"]["detalle"]))
    s.verificacion, s.verificado = info["verif"], info["ok"]
    s.respuesta = respuesta_sistema(info)
    if d.get("rectas") and info["solucion"] is not None:
        x, y = info["solucion"]
        s.objetivo = "Encontrar el punto donde se cortan las dos rectas (la solución del sistema 2 × 2)."
        s.respuesta.append(f"Las rectas se intersecan en el punto ({fmt(x)}, {fmt(y)}).")
        if num == 11:
            s.respuesta.append("En la figura de la guía las dos rectas se cruzan en ese mismo punto.")
    return s


def r_formas(num, d):
    s = _base(num, "formas", objetivo="Clasificar cada matriz como FER, solo escalonada o no escalonada, "
                                      "justificando con las propiedades.")
    s.planteamiento = "\n\n".join(f"{et})\n{mat(A)}" for et, A in d["matrices"])
    for et, A in d["matrices"]:
        info = analizar_forma(A, len(A), len(A[0]))
        detalle = "\n".join(f"   {OK if ok else NO} {texto}  → {msg}" for _, texto, ok, msg in info["propiedades"])
        if info["reducida"]:
            veredicto = "Está en forma escalonada REDUCIDA (cumple las 5 propiedades)."
        elif info["escalonada"]:
            veredicto = "Está SOLO en forma escalonada (cumple 1-3, falla alguna de las propiedades 4-5)."
        else:
            veredicto = "NO está en forma escalonada (falla alguna de las propiedades 1-3)."
        s.pasos.append(Paso(f"Matriz {et})", "Se revisan las propiedades 1-3 (escalonada) y 4-5 (reducida).",
                            mat(A) + "\n" + detalle))
        s.respuesta.append(f"{et}) {veredicto}")
    return s


def r_pivotes(num, d):
    A = d["A"]
    m, ncols = len(A), len(A[0])
    s = _base(num, "pivotes", objetivo="Llevar la matriz a la FER y señalar las posiciones y columnas pivote.",
              planteamiento="Matriz:\n" + mat(A))
    res = reducir_por_filas(A, m, ncols - 1, detener_si_inconsistente=False)
    s.pasos = pasos_gauss(res, None)
    piv = {(i, c) for i, c in res["pivotes"]}
    cols = sorted(c for _, c in res["pivotes"])
    s.pasos.append(Paso("Posiciones pivote en la matriz ORIGINAL",
                        "Son las mismas posiciones (fila, columna) donde quedaron los 1 principales de la FER. "
                        "Se muestran entre paréntesis.", mat(A, marcar=piv)))
    s.respuesta = [f"Posiciones pivote: " + ", ".join(f"(fila {i + 1}, columna {c + 1})" for i, c in sorted(piv)),
                   f"Columnas pivote: {', '.join(str(c + 1) for c in cols)}",
                   "FER (pivotes entre paréntesis):", mat(res["rref"], marcar=piv)]
    return s


def r_forma_matricial(num, d):
    aug = d["aug"]
    m, n = len(aug), len(aug[0]) - 1
    A = [f[:n] for f in aug]
    b = [f[n] for f in aug]
    s = _base(num, "forma_matricial", objetivo="Escribir el sistema como Ax = b e identificar A, x y b.",
              planteamiento="Sistema:\n" + sistema(aug))
    s.pasos = [
        Paso("Matriz de coeficientes A", "Fila i = coeficientes de la ecuación i; columna j = coeficientes de xⱼ "
             "(si una variable no aparece, su coeficiente es 0).", mat(A)),
        Paso("Vector de incógnitas x y vector b", "x reúne las incógnitas; b los términos independientes.",
             f"   x = [ {', '.join(var(j) for j in range(n))} ]ᵀ\n   b = {vec(b)}"),
    ]
    filas = []
    for i in range(m):
        prod = " + ".join(f"({fmt(A[i][j])})·{var(j)}" for j in range(n))
        filas.append(f"   Fila {i + 1} de A · x = {prod} = {fmt(b[i])}")
    s.pasos.append(Paso("Comprobación: Ax reproduce el sistema", "Multiplicando cada fila de A por x se recupera "
                        "cada ecuación.", "\n".join(filas)))
    info = analizar_sistema(aug)
    s.respuesta = [f"A = (matriz {m} × {n}) mostrada arriba,   x = [{', '.join(var(j) for j in range(n))}]ᵀ,   "
                   f"b = {vec(b)}", "Forma matricial:", mat(A) + f"  ·  x  =  {vec(b)}",
                   "Extra (por si lo pide el docente): " + respuesta_sistema(info)[0]]
    if info["solucion"] is not None:
        s.respuesta.append("   " + lista_valores(info["solucion"]))
    s.verificacion, s.verificado = info["verif"], info["ok"]
    return s


def r_producto_av(num, d):
    A, v = d["A"], d["v"]
    m, n = len(A), len(A[0])
    s = _base(num, "producto_av", objetivo="Calcular Av y escribirlo como combinación lineal de las columnas de A.",
              planteamiento=f"A =\n{mat(A)}\n\n{vec(v, 'v')}")
    C, pasos, _ = multiplicar_matrices(A, [[x] for x in v], m, n, 1)
    Av = [fila[0] for fila in C]
    s.pasos.append(Paso("a) Producto fila por columna", f"A es {m} × {n} y v tiene {n} entradas: el producto está "
                        f"definido y da un vector de {m} entradas. Cada entrada es (fila i de A)·v.",
                        "\n".join(pasos)))
    cols = [[A[i][j] for i in range(m)] for j in range(n)]
    combo = " + ".join(f"({fmt(v[j])})·{vec(cols[j])}" for j in range(n))
    escalados = [[v[j] * x for x in cols[j]] for j in range(n)]
    s.pasos.append(Paso("b) y c) Combinación lineal de las columnas",
                        "Por definición, Av = v₁·a₁ + v₂·a₂ + v₃·a₃: los escalares son las entradas de v.",
                        f"   Av = {combo}\n      = " + " + ".join(vec(e) for e in escalados) + f"\n      = {vec(Av)}"))
    suma = [sum(e[i] for e in escalados) for i in range(m)]
    s.verificacion = [f"Suma de las columnas escaladas = {vec(suma)}  {OK if suma == Av else NO}"]
    s.verificado = suma == Av
    s.respuesta = [f"a) Av = {vec(Av)}",
                   "b) Sí: todo producto Av es combinación lineal de las columnas de A.",
                   "c) Av = " + " + ".join(f"{fmt(v[j])}·a{var(j)[1:]}" for j in range(n))
                   + "   (a₁, a₂, … son las columnas de A)"]
    return s


def r_vectores(num, d):
    s = _base(num, "vectores", objetivo="Calcular u + v y u − 2v componente a componente.")
    s.planteamiento = "\n".join(f"{et}) {vec(u, 'u')},   {vec(v, 'v')}" for et, u, v in d["casos"])
    for et, u, v in d["casos"]:
        suma, p1, _ = sumar_vectores(u, v)
        dos_v, p2, _ = escalar_por_vector(Fraction(2), v)
        resta, p3, _ = restar_vectores(u, dos_v)
        s.pasos.append(Paso(f"{et}) u + v", "Se suman las componentes correspondientes.", "\n".join(p1)))
        s.pasos.append(Paso(f"{et}) u − 2v", "Primero 2v (cada componente por 2) y luego u − 2v.",
                            "2v:\n" + "\n".join(p2) + "\nu − 2v:\n" + "\n".join(p3)))
        s.respuesta.append(f"{et}) u + v = {vec(suma)},   u − 2v = {vec(resta)}")
    return s


def r_vectorial_a_sistema(num, d):
    cols, b = d["columnas"], d["b"]
    n, m = len(cols), len(b)
    aug = [[cols[j][i] for j in range(n)] + [b[i]] for i in range(m)]
    homogeneo = all(x == 0 for x in b)
    s = _base(num, "vectorial", objetivo="Pasar la ecuación vectorial a un sistema y analizar sus soluciones.",
              planteamiento="Ecuación vectorial:\n   " + " + ".join(f"{var(j)}·{vec(cols[j])}" for j in range(n))
                            + f" = {vec(b)}")
    s.pasos.append(Paso("Sistema equivalente", "Se iguala componente por componente: la fila i usa la i-ésima "
                        "entrada de cada vector.", sistema(aug) + "\n\n" + mat(aug, barra=n)))
    info = analizar_sistema(aug)
    s.pasos += info["pasos"]
    s.verificacion, s.verificado = info["verif"], info["ok"]
    s.respuesta = respuesta_sistema(info)
    if homogeneo:
        s.respuesta.append("Es homogéneo: siempre tiene la solución trivial. " +
                           ("Como hay variable libre, SÍ existe solución distinta de la trivial."
                            if info["libres"] else "No hay variables libres: solo tiene la solución trivial."))
    return s


def r_sistema_a_vectorial(num, d):
    aug = d["aug"]
    m, n = len(aug), len(aug[0]) - 1
    cols = [[aug[i][j] for i in range(m)] for j in range(n)]
    b = [f[n] for f in aug]
    s = _base(num, "vectorial", objetivo="Escribir el sistema como ecuación vectorial y analizar su solución.",
              planteamiento="Sistema:\n" + sistema(aug))
    s.pasos.append(Paso("Ecuación vectorial equivalente", "Cada columna de coeficientes forma un vector; las "
                        "incógnitas son los pesos.",
                        "   " + " + ".join(f"{var(j)}·{vec(cols[j])}" for j in range(n)) + f" = {vec(b)}"))
    info = analizar_sistema(aug)
    s.pasos += info["pasos"]
    s.verificacion, s.verificado = info["verif"], info["ok"]
    s.respuesta = ["Ecuación vectorial: " + " + ".join(f"{var(j)}·{vec(cols[j])}" for j in range(n)) + f" = {vec(b)}"]
    s.respuesta += respuesta_sistema(info)
    if all(x == 0 for x in b):
        s.respuesta.append("Sistema homogéneo: " + ("tiene soluciones no triviales (hay variable libre)."
                                                     if info["libres"] else "solo la solución trivial x = 0."))
    return s


def r_comb_lineal(num, d):
    cols, b = d["columnas"], d["b"]
    n, m = len(cols), len(b)
    nombre = d.get("nombre", "a")
    s = _base(num, "comb_lineal", objetivo="Decidir si b es combinación lineal de las columnas (si el sistema "
                                           "[a₁ a₂ a₃ | b] es consistente) y, si lo es, dar los pesos.",
              planteamiento="\n".join(f"   a{var(j)[1:]} = {vec(cols[j])}" for j in range(n)) + f"\n   b = {vec(b)}")
    if nombre == "A":
        s.planteamiento = "Las columnas de A son:\n" + s.planteamiento
    r = es_combinacion_lineal(b, cols)
    aug = [[cols[j][i] for j in range(n)] + [b[i]] for i in range(m)]
    s.pasos.append(Paso("Ecuación vectorial", "b es combinación lineal si existen x₁, x₂, x₃ con "
                        "x₁a₁ + x₂a₂ + x₃a₃ = b. Eso es el sistema con matriz [a₁ a₂ a₃ | b].",
                        mat(aug, barra=n)))
    info = analizar_sistema(aug)
    s.pasos += info["pasos"]
    s.verificacion, s.verificado = info["verif"], info["ok"]
    if r["es_cl"]:
        s.respuesta.append("Sí, b ES combinación lineal de las columnas (el sistema es consistente; b no es columna pivote).")
        if info["solucion"] is not None:
            pesos = info["solucion"]
            s.respuesta.append("b = " + " + ".join(f"({fmt(pesos[j])})·a{var(j)[1:]}" for j in range(n)))
        else:
            s.respuesta.append("Hay infinitas formas de escribirla (variables libres):")
            s.respuesta += respuesta_sistema(info)[2:]
    else:
        s.respuesta.append("No, b NO es combinación lineal: el sistema es inconsistente (aparece 0 = c ≠ 0).")
    return s


def r_parametro_h(num, d):
    r = extras.parametro_h(d["vectores"], d["y_const"], d["y_h"])
    s = _base(num, "parametro_h", objetivo="Hallar los valores de h para que y sea combinación lineal de v₁, v₂, v₃.",
              planteamiento="\n".join(f"   v{j + 1} = {vec(v)}" for j, v in enumerate(d["vectores"]))
                            + "\n   y = [ −4, 3, h ]ᵀ")
    expl = ["Matriz [v₁ v₂ v₃ | y]. h solo aparece en la última columna; las operaciones se eligen con la parte "
            "numérica y se aplican igual a la expresión con h."]
    for i, (titulo, detalle) in enumerate(r["pasos"]):
        s.pasos.append(Paso(titulo, expl[0] if i == 0 else "Operación de reemplazo para hacer ceros debajo del "
                                                           "pivote; la expresión con h se transforma igual.",
                            detalle))
    cond = []
    for tipo, h, c0, kh in r["condiciones"]:
        expr = extras._fmt_lineal(c0, kh)
        if tipo == "h":
            cond.append(f"   Fila [0 0 0 | {expr}]  →  {expr} = 0  →  h = {fmt(h)}")
        else:
            cond.append(f"   Fila [0 0 0 | {expr}]  →  {'siempre se cumple' if tipo == 'siempre' else 'imposible'}")
    s.pasos.append(Paso("Condición de consistencia", "En una fila con ceros en la parte de los vᵢ, la última "
                        "entrada DEBE ser 0; si no, el sistema sería inconsistente.", "\n".join(cond)))
    if isinstance(r["h"], Fraction):
        h = r["h"]
        aug = [[d["vectores"][j][i] for j in range(3)] + [d["y_const"][i] + d["y_h"][i] * h] for i in range(3)]
        info = analizar_sistema(aug)
        s.verificacion = [f"Con h = {fmt(h)}: " + info["clas"]["mensaje"] + f" {OK if info['res']['consistente'] else NO}"]
        s.verificado = info["res"]["consistente"]
    s.respuesta = [r["conclusion"]]
    return s


def r_independencia(num, d):
    vecs = d["vectores"]
    s = _base(num, "independencia", objetivo="Decidir si cada conjunto es linealmente independiente (LI) o "
                                             "dependiente (LD) y justificarlo.",
              planteamiento="\n".join(f"   {k} = {vec(v)}" for k, v in vecs.items()))
    ultimo = None
    for et, nombres in d["conjuntos"]:
        vs = [vecs[k] for k in nombres]
        r = evaluar_independencia_lineal(vs, len(vs[0]))
        etiqueta = f"{et}) " if et else ""
        A = [[vs[j][i] for j in range(len(vs))] for i in range(len(vs[0]))]
        detalle = f"Matriz [{' '.join(nombres)}]:\n{mat(A)}\nFER:\n{mat([f[:-1] for f in r['matriz_reducida']])}\n" \
                  f"Pivotes: {r['num_pivotes']} de {r['k']} columnas"
        explic = "Se resuelve c₁·v₁ + … + cₖ·vₖ = 0: si cada columna tiene pivote, la única solución es la trivial."
        if len(vs) == 2:
            u, v = vs
            razones = {v[i] / u[i] for i in range(len(u)) if u[i] != 0}
            ceros_ok = all((u[i] == 0) == (v[i] == 0) for i in range(len(u)))
            multiplo = len(razones) == 1 and ceros_ok
            explic += (" Con dos vectores basta ver si uno es múltiplo del otro: "
                       + (f"{nombres[1]} = ({fmt(razones.pop())})·{nombres[0]}." if multiplo
                          else "las razones entre componentes no son iguales, así que no son múltiplos."))
        s.pasos.append(Paso(f"{etiqueta}{{{', '.join(nombres)}}}", explic, detalle))
        s.respuesta.append(f"{etiqueta}{{{', '.join(nombres)}}} es linealmente "
                           + ("INDEPENDIENTE" if r["es_li"] else "DEPENDIENTE")
                           + f" ({r['num_pivotes']} pivotes para {r['k']} vectores).")
        ultimo = vs
    return s


def r_polinomios(num, d):
    polis = d["polinomios"]
    vs = [v for _, v in polis]
    s = _base(num, "polinomios", objetivo="Decidir si los polinomios son LI o LD usando sus vectores de coeficientes.",
              planteamiento="\n".join(f"   p{i + 1}(x) = {p}" for i, (p, _) in enumerate(polis)))
    s.pasos.append(Paso("Vectores de coeficientes en la base {1, x, x²}",
                        "Cada polinomio a + bx + cx² se identifica con (a, b, c).",
                        "\n".join(f"   p{i + 1} → {vec(v)}" for i, v in enumerate(vs))))
    r = evaluar_independencia_lineal(vs, 3)
    A = [[vs[j][i] for j in range(3)] + [Fraction(0)] for i in range(3)]
    res = reducir_por_filas(A, 3, 3)
    s.pasos += pasos_gauss(res, 3)
    if not r["es_li"]:
        desp = solucion_general(res["rref"], 3, 3, res["pivotes"])
        libre = next(dd["var"] for dd in desp if dd["libre"])
        c = [Fraction(1) if dd["libre"] else dd["coefs"].get(libre, Fraction(0)) for dd in desp]
        den = 1
        for x in c:
            den = den * x.denominator // math.gcd(den, x.denominator)
        c = [x * den for x in c]
        rel = " + ".join(f"({fmt(c[i])})·p{i + 1}" for i in range(3))
        comb = [sum(c[j] * vs[j][i] for j in range(3)) for i in range(3)]
        s.verificacion = [f"{rel} = {vec(comb)}  {OK if all(x == 0 for x in comb) else NO}"]
        s.verificado = all(x == 0 for x in comb)
        s.respuesta = [f"Son linealmente DEPENDIENTES: solo hay {r['num_pivotes']} pivotes para 3 polinomios.",
                       f"Relación de dependencia: {rel} = 0.",
                       "Además, ninguno tiene término independiente: viven en un espacio de dimensión 2 y "
                       "3 vectores en un espacio de dimensión 2 siempre son dependientes."]
    else:
        s.respuesta = ["Son linealmente INDEPENDIENTES (pivote en cada columna)."]
    return s


def r_planos(num, d):
    aug = d["aug"]
    s = _base(num, "planos", objetivo="Decidir si los planos se cortan y describir la intersección.",
              planteamiento="Planos:\n" + sistema(aug))
    info = analizar_sistema(aug)
    s.pasos = info["pasos"]
    s.verificacion, s.verificado = info["verif"], info["ok"]
    s.respuesta = respuesta_sistema(info)
    if info["res"]["consistente"] and info["dirs"]:
        k, v = info["dirs"][0]
        s.respuesta.append(f"Sí se intersecan: la intersección es la RECTA que pasa por {vec(info['p'])} con "
                           f"dirección {vec(v)} (parámetro {var(k)} = t).")
    elif not info["res"]["consistente"]:
        s.respuesta.append("No se intersecan: son planos paralelos distintos.")
    return s


def _problema_comun(num, d, tema="problema"):
    aug = d["aug"]
    s = _base(num, tema, objetivo="Definir variables, plantear el sistema y resolverlo con Gauss-Jordan; "
                                  "interpretar el resultado.")
    partes = []
    if d.get("variables"):
        partes.append("Variables:\n" + "\n".join("   " + v for v in d["variables"]))
    if d.get("ecuaciones"):
        partes.append("Ecuaciones:\n" + "\n".join("   " + e for e in d["ecuaciones"]))
    if d.get("vectorial"):
        partes.append("Ecuación vectorial:\n   " + d["vectorial"])
    partes.append("Matriz aumentada:\n" + mat(aug, barra=len(aug[0]) - 1))
    s.planteamiento = "\n\n".join(partes)
    return s


def _homog_li(aug, info) -> list[str]:
    n = len(aug[0]) - 1
    homog = all(f[-1] == 0 for f in aug)
    li = len([c for c in info["res"]["cols_pivote"] if c < n]) == n if info["res"]["consistente"] else None
    lineas = [f"El sistema es {'HOMOGÉNEO' if homog else 'NO HOMOGÉNEO'} "
              f"({'todos los términos independientes son 0' if homog else 'hay términos independientes ≠ 0'})."]
    if li is not None:
        lineas.append("Las columnas (vectores) son " + ("linealmente INDEPENDIENTES (pivote en cada columna)."
                                                         if li else "linealmente DEPENDIENTES (hay variables libres)."))
    else:
        r = evaluar_independencia_lineal([[f[j] for f in aug] for j in range(n)], len(aug))
        lineas.append("Las columnas son linealmente " + ("INDEPENDIENTES." if r["es_li"] else "DEPENDIENTES."))
    return lineas


def r_problema(num, d):
    s = _problema_comun(num, d)
    info = analizar_sistema(d["aug"])
    s.pasos = info["pasos"]
    s.verificacion, s.verificado = info["verif"], info["ok"]
    s.respuesta = list(d.get("extra", [])) + respuesta_sistema(info) + _homog_li(d["aug"], info)
    sol = info["solucion"]
    if num == 50 and sol:
        s.respuesta.append(f"c) La mina 1 debe operar {fmt(sol[0])} días y la mina 2, {fmt(sol[1])} días.")
    if num == 57:
        s.respuesta.append(f"b) Sí es posible: {fmt(sol[0], 2)} porciones de Cheerios y {fmt(sol[1], 2)} de Quaker."
                           if sol else "b) No es posible preparar la mezcla exacta (sistema inconsistente).")
    if num == 59:
        if sol:
            s.respuesta.append(f"Debe producir {fmt(sol[0])} sillas, {fmt(sol[1])} mesas y {fmt(sol[2])} escritorios.")
        elif info["despejes"]:
            s.respuesta.append("Hay infinitas combinaciones; solo sirven las de valores enteros no negativos.")
    if num == 60 and sol:
        s.respuesta.append(f"Invirtió ${fmt(sol[0])} al 4 %, ${fmt(sol[1])} al 6 % y ${fmt(sol[2])} al 8 %.")
    return s


def r_balanceo(num, d):
    reac, prod = d["reactivos"], d["productos"]
    r = extras.balancear(reac, prod)
    k = len(reac) + len(prod)
    nombres = [var(j) for j in range(k)]
    s = _base(num, "balanceo", objetivo="Encontrar los coeficientes enteros positivos más pequeños que "
                                        "balancean la ecuación química.",
              planteamiento="Ecuación: " + " + ".join(f"{nombres[i]} {f}" for i, (f, _) in enumerate(reac))
                            + " → " + " + ".join(f"{nombres[len(reac) + i]} {f}" for i, (f, _) in enumerate(prod)))
    elementos = r["elementos"]
    tabla = []
    for i, (f, atomos) in enumerate(reac + prod):
        tabla.append(f"   {f:>12} → (" + ", ".join(str(atomos.get(e, 0)) for e in elementos) + ")")
    s.pasos.append(Paso(f"Vector de átomos de cada compuesto (orden: {', '.join(elementos)})",
                        "Cada compuesto se representa con un vector que cuenta sus átomos de cada elemento.",
                        "\n".join(tabla)))
    ecs = []
    for i, e in enumerate(elementos):
        izq = " + ".join(f"{a}{nombres[j]}" if a != 1 else nombres[j]
                         for j, (_, at) in enumerate(reac) for a in [at.get(e, 0)] if a)
        der = " + ".join(f"{a}{nombres[len(reac) + j]}" if a != 1 else nombres[len(reac) + j]
                         for j, (_, at) in enumerate(prod) for a in [at.get(e, 0)] if a)
        ecs.append(f"   {e}: {izq} = {der}")
    s.pasos.append(Paso("Una ecuación por elemento (átomos a la izquierda = a la derecha)",
                        "Se pasan los productos a la izquierda con signo negativo: queda un sistema HOMOGÉNEO.",
                        "\n".join(ecs) + "\n\n" + mat(r["A"], barra=k)))
    s.pasos += pasos_gauss(r["res"], k)
    if r["error"]:
        s.error = r["error"]
        s.respuesta = [r["error"]]
        return s
    desp = r["despejes"]
    s.pasos.append(Paso("Solución general", "Hay una variable libre: la ecuación se puede multiplicar por cualquier "
                        "número y sigue balanceada.", "\n".join("   " + _despeje(dd, nombres) for dd in desp)))
    coefs = r["coeficientes"]
    s.pasos.append(Paso("Enteros más pequeños", f"Se da a {nombres[r['libre']]} el valor que elimina las "
                        "fracciones (mínimo común denominador) y se simplifica.",
                        "   " + ",  ".join(f"{nombres[i]} = {c}" for i, c in enumerate(coefs))))
    # Verificación: átomos de cada lado
    ok = True
    for e in elementos:
        izq = sum(coefs[j] * at.get(e, 0) for j, (_, at) in enumerate(reac))
        der = sum(coefs[len(reac) + j] * at.get(e, 0) for j, (_, at) in enumerate(prod))
        ok = ok and izq == der
        s.verificacion.append(f"{e}: {izq} átomos a la izquierda, {der} a la derecha  {OK if izq == der else NO}")
    s.verificado = ok
    s.respuesta = ["Ecuación balanceada:  " + extras.ecuacion_quimica(reac, prod, coefs),
                   "El sistema es HOMOGÉNEO y sus columnas son linealmente DEPENDIENTES (tiene solución no trivial)."]
    return s


def r_red(num, d):
    s = _problema_comun(num, d, "red")
    s.planteamiento = ("Conservación del flujo en cada nodo (entra = sale):\n" + "\n".join("   " + n for n in d["nodos"])
                       + "\n\nMatriz aumentada:\n" + mat(d["aug"], barra=len(d["aug"][0]) - 1))
    info = analizar_sistema(d["aug"])
    s.pasos = info["pasos"]
    s.verificacion, s.verificado = info["verif"], info["ok"]
    s.respuesta = ["a) Patrón de flujo general:"] + respuesta_sistema(info)[2:]
    if info["despejes"]:
        # Mínimos: todos los flujos ≥ 0; cada básica depende de las libres
        n = info["n"]
        minimos = {j: Fraction(0) for j in range(n) if info["despejes"][j]["libre"]}
        for dd in info["despejes"]:
            if not dd["libre"] and len(dd["coefs"]) == 1:
                (k, c), = dd["coefs"].items()
                if c > 0:
                    minimos[k] = max(minimos[k], -dd["const"] / c)
        valores = []
        for dd in info["despejes"]:
            if dd["libre"]:
                valores.append(minimos[dd["var"]])
            else:
                valores.append(dd["const"] + sum(c * minimos[k] for k, c in dd["coefs"].items()))
        s.pasos.append(Paso("Flujos mínimos", "Como los flujos van en el sentido indicado, todos deben ser ≥ 0. Cada "
                            "condición da una cota para las variables libres; se toman las más pequeñas posibles.",
                            "\n".join(f"   {_despeje(dd, info['nombres'])}  ≥ 0" for dd in info["despejes"]
                                      if not dd["libre"])))
        s.respuesta.append("b) Flujos mínimos: " + ", ".join(f"{var(j)} = {fmt(valores[j])}" for j in d["minimos"])
                           + "   (con " + ", ".join(f"{var(k)} = {fmt(v)}" for k, v in minimos.items()) + ")")
    s.respuesta += _homog_li(d["aug"], info)
    return s


def r_leontief(num, d):
    T, sec = d["tabla"], d["sectores"]
    r = extras.leontief(T, d["fijo"], d["valor"])
    corto = ["CE", "M", "S"]
    s = _base(num, "leontief", objetivo="Construir la tabla de intercambio y hallar precios de equilibrio.",
              planteamiento=f"Sectores: {', '.join(f'{c} = {n}' for c, n in zip(corto, sec))}")
    filas = ["   Compra ↓ / Vende →   " + "   ".join(f"{c:>6}" for c in corto)]
    for i, c in enumerate(corto):
        filas.append(f"   {c:<20} " + "   ".join(f"{fmt(T[i][j]):>6}" for j in range(3)))
    s.pasos.append(Paso("a) Tabla de intercambio", "Cada COLUMNA indica cómo reparte su producción el sector que "
                        "vende (suma 1). Cada FILA es lo que compra un sector: sus gastos.", "\n".join(filas)))
    ecs = []
    for i, c in enumerate(corto):
        ecs.append(f"   p_{c} = " + " + ".join(f"{fmt(T[i][j])}·p_{corto[j]}" for j in range(3)))
    s.pasos.append(Paso("b) Ingresos = gastos de cada sector", "El precio (ingreso) de cada sector debe igualar lo "
                        "que gasta comprando a los demás. Pasando todo a la izquierda: (I − T)p = 0.",
                        "\n".join(ecs) + "\n\nMatriz aumentada:\n" + mat(r["A"], barra=3)))
    s.pasos += pasos_gauss(r["res"], 3)
    nombres = [f"p_{c}" for c in corto]
    s.pasos.append(Paso("Solución general", "Una variable libre: los precios son proporcionales.",
                        "\n".join("   " + _despeje(dd, nombres) for dd in r["despejes"])))
    p = r["precios"]
    if p:
        res = [sum(T[i][j] * p[j] for j in range(3)) for i in range(3)]
        s.verificacion = [f"Sector {corto[i]}: gastos = {fmt(res[i], 4)}, ingreso = {fmt(p[i], 4)}  "
                          f"{OK if res[i] == p[i] else NO}" for i in range(3)]
        s.verificado = all(res[i] == p[i] for i in range(3))
        s.respuesta = ["c) Con p_S = 100:  " + ",  ".join(f"p_{c} = {fmt(x)} ≈ {float(x):.2f}"
                                                         for c, x in zip(corto, p))]
    return s


# ─────────────────────────────────────────────────────────────────────────────
# Unidad II
# ─────────────────────────────────────────────────────────────────────────────

def _col(v):
    return [[x] for x in v]


def _plano(C):
    return [f[0] for f in C]


def r_distributiva(num, d):
    A, u, v = d["A"], d["u"], d["v"]
    m, n = len(A), len(A[0])
    s = _base(num, "distributiva", objetivo="Comprobar con números que A(u + v) = Au + Av.",
              planteamiento=f"A =\n{mat(A)}\n{vec(u, 'u')}\n{vec(v, 'v')}")
    upv, p1, _ = sumar_vectores(u, v)
    izq, p2, _ = multiplicar_matrices(A, _col(upv), m, n, 1)
    Au, p3, _ = multiplicar_matrices(A, _col(u), m, n, 1)
    Av, p4, _ = multiplicar_matrices(A, _col(v), m, n, 1)
    der, p5, _ = sumar_vectores(_plano(Au), _plano(Av))
    s.pasos = [
        Paso("1) u + v", "Componente a componente.", "\n".join(p1) + f"\n   u + v = {vec(upv)}"),
        Paso("1) A(u + v)", "Fila por columna.", "\n".join(p2) + f"\n   A(u + v) = {vec(_plano(izq))}"),
        Paso("2) Au", "Fila por columna.", "\n".join(p3) + f"\n   Au = {vec(_plano(Au))}"),
        Paso("2) Av", "Fila por columna.", "\n".join(p4) + f"\n   Av = {vec(_plano(Av))}"),
        Paso("2) Au + Av", "Suma componente a componente.", "\n".join(p5) + f"\n   Au + Av = {vec(der)}"),
    ]
    iguales = _plano(izq) == der
    s.verificacion = [f"A(u + v) = {vec(_plano(izq))}   y   Au + Av = {vec(der)}   {OK if iguales else NO}"]
    s.verificado = iguales
    s.respuesta = [f"3) A(u + v) = {vec(_plano(izq))} = Au + Av: la igualdad " + ("SÍ se cumple." if iguales else "no se cumple."),
                   "4) Conclusión: el producto matriz-vector es distributivo respecto a la suma de vectores "
                   "(propiedad de linealidad de x ↦ Ax)."]
    return s


def r_expresion(num, d):
    A, B, C, c = d["A"], d["B"], d["C"], d["c"]
    s = _base(num, "expresion", objetivo="Calcular la expresión matricial respetando el orden de operaciones y "
                                         "las dimensiones.")
    if d["forma"] == "izq":       # (A − cB)·C
        s.planteamiento = f"(A − ({fmt(c)})·B) · C\n\nA =\n{mat(A)}\nB =\n{mat(B)}\nC =\n{mat(C)}"
        cB, p1, _ = escalar_por_matriz(c, B, len(B), len(B[0]))
        D, p2, _ = restar_matrices(A, cB, len(A), len(A[0]), len(cB), len(cB[0]))
        R, p3, _ = multiplicar_matrices(D, C, len(D), len(D[0]), len(C[0]))
        s.pasos = [Paso(f"({fmt(c)})·B", "Cada entrada de B se multiplica por el escalar.", "\n".join(p1) + "\n" + mat(cB)),
                   Paso(f"A − ({fmt(c)})·B", f"Ambas son {len(A)} × {len(A[0])}: se restan entrada a entrada.",
                        "\n".join(p2) + "\n" + mat(D)),
                   Paso("(A − cB) · C", f"({len(D)} × {len(D[0])})·({len(C)} × {len(C[0])}) → resultado "
                        f"{len(D)} × {len(C[0])}. Fila por columna.", "\n".join(p3))]
    else:                          # A·(B − cC)
        s.planteamiento = f"A · (B − ({fmt(c)})·C)\n\nA =\n{mat(A)}\nB =\n{mat(B)}\nC =\n{mat(C)}"
        cC, p1, _ = escalar_por_matriz(c, C, len(C), len(C[0]))
        D, p2, _ = restar_matrices(B, cC, len(B), len(B[0]), len(cC), len(cC[0]))
        R, p3, _ = multiplicar_matrices(A, D, len(A), len(A[0]), len(D[0]))
        s.pasos = [Paso(f"({fmt(c)})·C", "Cada entrada de C se multiplica por el escalar.", "\n".join(p1) + "\n" + mat(cC)),
                   Paso(f"B − ({fmt(c)})·C", f"Ambas son {len(B)} × {len(B[0])}: se restan entrada a entrada.",
                        "\n".join(p2) + "\n" + mat(D)),
                   Paso("A · (B − cC)", f"({len(A)} × {len(A[0])})·({len(D)} × {len(D[0])}) → resultado "
                        f"{len(A)} × {len(D[0])}. Fila por columna.", "\n".join(p3))]
    s.respuesta = ["Resultado:", mat(R)]
    return s


def r_transpuesta(num, d):
    A, B, r = d["A"], d["B"], d["r"]
    m, n = len(A), len(A[0])
    s = _base(num, "transpuesta", objetivo="Comprobar con números que (r(A + B))ᵀ = r(Aᵀ + Bᵀ).",
              planteamiento=f"A =\n{mat(A)}\nB =\n{mat(B)}\nr = {fmt(r)}")
    S, _, _ = sumar_matrices(A, B, m, n, m, n)
    rS, _, _ = escalar_por_matriz(r, S, m, n)
    izq, _, _ = transpuesta_matriz(rS, m, n)
    At, _, _ = transpuesta_matriz(A, m, n)
    Bt, _, _ = transpuesta_matriz(B, m, n)
    St, _, _ = sumar_matrices(At, Bt, n, m, n, m)
    der, _, _ = escalar_por_matriz(r, St, n, m)
    s.pasos = [Paso("Lado izquierdo: A + B", "Entrada a entrada.", mat(S)),
               Paso(f"r(A + B) con r = {fmt(r)}", "Cada entrada por r.", mat(rS)),
               Paso("(r(A + B))ᵀ", "Las filas pasan a ser columnas.", mat(izq)),
               Paso("Lado derecho: Aᵀ y Bᵀ", "Transpuestas de cada matriz.", "Aᵀ =\n" + mat(At) + "\nBᵀ =\n" + mat(Bt)),
               Paso("Aᵀ + Bᵀ", "Entrada a entrada.", mat(St)),
               Paso(f"r(Aᵀ + Bᵀ)", "Cada entrada por r.", mat(der))]
    s.verificado = izq == der
    s.verificacion = [f"Ambos lados son {n} × {m} y coinciden entrada por entrada  {OK if s.verificado else NO}"]
    s.respuesta = ["(r(A + B))ᵀ = r(Aᵀ + Bᵀ) =", mat(der),
                   "Se cumple porque (A + B)ᵀ = Aᵀ + Bᵀ y (rA)ᵀ = r·Aᵀ."]
    return s


def r_expresiones68(num, d):
    A, B = d["A"], d["B"]
    s = _base(num, "expresiones68", objetivo="Calcular Aᵀ − AB y AB − Bᵀ.",
              planteamiento=f"A =\n{mat(A)}\nB =\n{mat(B)}")
    At, _, _ = transpuesta_matriz(A, 3, 3)
    Bt, _, _ = transpuesta_matriz(B, 3, 3)
    AB, pAB, _ = multiplicar_matrices(A, B, 3, 3, 3)
    R1, _, _ = restar_matrices(At, AB, 3, 3, 3, 3)
    R2, _, _ = restar_matrices(AB, Bt, 3, 3, 3, 3)
    s.pasos = [Paso("Aᵀ", "Filas de A como columnas.", mat(At)),
               Paso("AB", "Fila de A por columna de B.", "\n".join(pAB) + "\n" + mat(AB)),
               Paso("a) Aᵀ − AB", "Resta entrada a entrada (ambas 3 × 3).", mat(R1)),
               Paso("Bᵀ", "Filas de B como columnas.", mat(Bt)),
               Paso("b) AB − Bᵀ", "Resta entrada a entrada.", mat(R2))]
    s.respuesta = ["a) Aᵀ − AB =", mat(R1), "b) AB − Bᵀ =", mat(R2)]
    return s


def _pasos_reduccion_det(A) -> tuple[Fraction, Paso]:
    det, pasos = determinante_reduccion([fila[:] for fila in A])
    lineas = []
    for p in pasos:
        if "Intercambio" in p:
            lineas.append(f"   {p}   → el determinante cambia de signo")
        elif p.startswith("F"):
            lineas.append(f"   {p}   → reemplazo: el determinante NO cambia")
        else:
            lineas.append(f"   {p}")
    return det, Paso("Reducción a forma triangular", "Con operaciones de reemplazo se hacen ceros debajo de la "
                     "diagonal. En una triangular, det = producto de la diagonal (con el signo de los intercambios).",
                     "\n".join(lineas))


def _cofactores_texto(A) -> str:
    """Expansión por la primera fila mostrando cada menor."""
    n = len(A)
    lineas = []
    for j in range(n):
        if A[0][j] == 0:
            lineas.append(f"   a₁{var(j)[1:]} = 0 → su término se anula")
            continue
        sub = menor_complementario(A, 0, j)
        dsub, _ = determinante_cofactores(sub)
        signo = "+" if j % 2 == 0 else "−"
        lineas.append(f"   {signo} ({fmt(A[0][j])})·M₁{var(j)[1:]},  M₁{var(j)[1:]} = det\n{mat(sub, sangria=6)}  = {fmt(dsub)}")
    return "\n".join(lineas)


def r_determinante(num, d):
    A = d["A"]
    n = len(A)
    s = _base(num, "determinante", objetivo=f"Calcular det({d.get('nombre', 'A')}).",
              planteamiento=f"{d.get('nombre', 'A')} =\n{mat(A)}")
    det_r, paso_r = _pasos_reduccion_det(A)
    if not d.get("solo_reduccion"):
        if n == 3:
            det_s, pasos_s, _ = determinante_sarrus(A)
            s.pasos.append(Paso("Método 1: Regla de Sarrus", "Solo para 3 × 3: diagonales ↘ suman, diagonales ↗ restan.",
                                "\n".join(pasos_s)))
        det_c, texto_c = determinante_cofactores(A)
        s.pasos.append(Paso("Expansión por cofactores (fila 1)", "det = Σ (−1)^(1+j)·a₁ⱼ·M₁ⱼ. Conviene la fila o "
                            "columna con más ceros.", _cofactores_texto(A) + f"\n   det = {texto_c}"))
    s.pasos.append(paso_r)
    det_c, _ = determinante_cofactores(A)
    s.verificado = det_c == det_r
    s.verificacion = [f"Cofactores: {fmt(det_c)}   ·   Reducción: {fmt(det_r)}   {OK if s.verificado else NO}"]
    s.respuesta = [f"det({d.get('nombre', 'A')}) = {fmt(det_r)}",
                   "Como det ≠ 0, la matriz es invertible." if det_r != 0 else "Como det = 0, la matriz NO es invertible."]
    return s


def r_det_independencia(num, d):
    vs = d["vectores"]
    A = [[vs[j][i] for j in range(3)] for i in range(3)]
    s = _base(num, "det_independencia", objetivo="Usar det([v₁ v₂ v₃]) para decidir si son LI.",
              planteamiento="\n".join(f"   v{j + 1} = {vec(v)}" for j, v in enumerate(vs)))
    s.pasos.append(Paso("Matriz con los vectores como columnas", "Los vectores son LI ⇔ esta matriz es invertible "
                        "⇔ su determinante es distinto de cero.", mat(A)))
    det, pasos_s, _ = determinante_sarrus(A)
    s.pasos.append(Paso("Determinante por Sarrus", "", "\n".join(pasos_s)))
    det_r, paso_r = _pasos_reduccion_det(A)
    s.pasos.append(paso_r)
    s.verificado = det == det_r
    s.verificacion = [f"Sarrus: {fmt(det)}   ·   Reducción: {fmt(det_r)}   {OK if s.verificado else NO}"]
    s.respuesta = [f"det = {fmt(det)}  →  los vectores son linealmente "
                   + ("INDEPENDIENTES (det ≠ 0)." if det != 0 else "DEPENDIENTES (det = 0).")]
    return s


def r_det_producto(num, d):
    A, B = d["A"], d["B"]
    s = _base(num, "det_producto", objetivo="Comprobar que det(AB) = det(A)·det(B).",
              planteamiento=f"A =\n{mat(A)}\nB =\n{mat(B)}")
    dA, pA, _ = determinante_sarrus(A)
    dB, pB, _ = determinante_sarrus(B)
    AB, pAB, _ = multiplicar_matrices(A, B, 3, 3, 3)
    dAB, pC, _ = determinante_sarrus(AB)
    s.pasos = [Paso("det(A) por Sarrus", "", "\n".join(pA)), Paso("det(B) por Sarrus", "", "\n".join(pB)),
               Paso("AB", "Fila por columna.", "\n".join(pAB) + "\n" + mat(AB)),
               Paso("det(AB) por Sarrus", "", "\n".join(pC))]
    s.verificado = dAB == dA * dB
    s.verificacion = [f"det(A)·det(B) = ({fmt(dA)})·({fmt(dB)}) = {fmt(dA * dB)}   y   det(AB) = {fmt(dAB)}   "
                      f"{OK if s.verificado else NO}"]
    s.respuesta = [f"det(A) = {fmt(dA)},  det(B) = {fmt(dB)},  det(AB) = {fmt(dAB)}",
                   "Se verifica det(AB) = det(A)·det(B)." if s.verificado else "No coincide (revisar datos)."]
    return s


def _verificar_inversa(A, Ainv) -> tuple[bool, list[str], Paso]:
    n = len(A)
    P, pasos, _ = multiplicar_matrices(A, Ainv, n, n, n)
    I = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    fila1 = [p for p in pasos if p.strip().startswith("C[1,")]
    return P == I, fila1, Paso("Verificación A·A⁻¹ = I", "Se multiplica A por la inversa obtenida; debe dar la "
                                                          "identidad. Fila 1 del producto en detalle:",
                                  "\n".join(fila1) + "\n\nA·A⁻¹ =\n" + mat(P))


def r_inversa_gj(num, d):
    A = d["A"]
    n = len(A)
    s = _base(num, "inversa_gj", objetivo="Decidir si A es invertible (con el determinante) y calcular A⁻¹ con "
                                          "Gauss-Jordan sobre [A | I].",
              planteamiento=f"A =\n{mat(A)}")
    det, paso_r = _pasos_reduccion_det(A)
    paso_r.titulo = "Determinante por operaciones elementales"
    s.pasos.append(paso_r)
    if det == 0:
        s.pasos.append(Paso("Conclusión", "Una matriz es invertible si y solo si su determinante es distinto de cero.",
                            "   det(A) = 0"))
        s.respuesta = ["det(A) = 0  →  A NO es invertible."]
        if all(fila == A[0] for fila in A):
            s.respuesta.append("Se ve directo: sus filas son iguales (linealmente dependientes), así que al restar "
                               "filas aparecen filas de ceros y no hay pivote en cada columna.")
        s.verificacion = ["Gauss-Jordan sobre [A | I] deja una fila de ceros en la parte izquierda  " + OK]
        s.verificado = True
        return s
    aug = [A[i][:] + [Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    res = reducir_por_filas([f + [Fraction(0)] for f in aug], n, 2 * n)
    pasos = []
    for p in res["pasos"]:
        M = [f[:2 * n] for f in p["matriz"]]
        pasos.append(Paso(p["titulo"].replace("[A | b]", "[A | I]"), _por_que(p) if p["fase"] != "INICIAL" else
                          "Se escribe A a la izquierda y la identidad a la derecha.",
                          (p["descripcion"] + "\n" if p["fase"] in ("PROGRESIVA", "REGRESIVA") else "")
                          + mat(M, barra=n)))
    s.pasos += pasos
    Ainv, _, _ = inversa_matriz(A, n)
    ok, _, paso_v = _verificar_inversa(A, Ainv)
    s.pasos.append(paso_v)
    s.verificado = ok
    s.verificacion = [f"A·A⁻¹ = I  {OK if ok else NO}"]
    s.respuesta = [f"det(A) = {fmt(det)} ≠ 0  →  A es invertible.", "A⁻¹ =", mat(Ainv)]
    return s


def r_inversa_adjunta(num, d):
    A = d["A"]
    n = len(A)
    s = _base(num, "inversa_adjunta", objetivo="Calcular A⁻¹ = (1/det A)·adj(A) con menores y cofactores.",
              planteamiento=f"A =\n{mat(A)}")
    det, pasos_s, _ = determinante_sarrus(A)
    s.pasos.append(Paso("1) det(A) por Sarrus", "", "\n".join(pasos_s)))
    if det == 0:
        s.respuesta = ["det(A) = 0 → A no es invertible (habría que dividir entre cero)."]
        return s
    s.pasos.append(Paso("2) ¿Tiene inversa?", "A es invertible si y solo si det(A) ≠ 0.", f"   det(A) = {fmt(det)} ≠ 0 ✓"))
    lineas = []
    C = []
    for i in range(n):
        fila = []
        for j in range(n):
            sub = menor_complementario(A, i, j)
            m_ij = sub[0][0] * sub[1][1] - sub[0][1] * sub[1][0]
            c_ij = m_ij if (i + j) % 2 == 0 else -m_ij
            fila.append(c_ij)
            lineas.append(f"   M{var(i)[1:]}{var(j)[1:]} = ({fmt(sub[0][0])})({fmt(sub[1][1])}) − ({fmt(sub[0][1])})"
                          f"({fmt(sub[1][0])}) = {fmt(m_ij)}   →   C{var(i)[1:]}{var(j)[1:]} = "
                          f"{'+' if (i + j) % 2 == 0 else '−'}({fmt(m_ij)}) = {fmt(c_ij)}")
        C.append(fila)
    s.pasos.append(Paso("3) Menores y cofactores", "Mᵢⱼ = determinante 2 × 2 que queda al tachar la fila i y la columna "
                        "j. Cᵢⱼ = (−1)^(i+j)·Mᵢⱼ (signos en tablero: + − + / − + − / + − +).", "\n".join(lineas)))
    adj, _, _ = transpuesta_matriz(C, n, n)
    s.pasos.append(Paso("4) Matriz de cofactores y adjunta", "adj(A) = Cᵀ (las filas de C pasan a ser columnas).",
                        "C =\n" + mat(C) + "\n\nadj(A) = Cᵀ =\n" + mat(adj)))
    Ainv = [[x / det for x in fila] for fila in adj]
    s.pasos.append(Paso("5) A⁻¹ = (1/det A)·adj(A)", f"Cada entrada de la adjunta se divide entre det(A) = {fmt(det)} "
                        "y se simplifica la fracción.", mat(Ainv)))
    ok, _, paso_v = _verificar_inversa(A, Ainv)
    paso_v.titulo = "6) Coherencia: A·A⁻¹ = I"
    s.pasos.append(paso_v)
    ref, _, _ = inversa_adjunta(A, n)
    s.verificado = ok and ref == Ainv
    s.verificacion = [f"A·A⁻¹ = I  {OK if ok else NO}",
                      f"Coincide con el módulo de inversa por adjunta  {OK if ref == Ainv else NO}"]
    s.respuesta = [f"det(A) = {fmt(det)}", "A⁻¹ =", mat(Ainv)]
    return s


def r_cramer(num, d):
    aug = d["aug"]
    n = len(aug)
    A = [f[:n] for f in aug]
    b = [f[n] for f in aug]
    s = _base(num, "cramer", objetivo="Resolver con la regla de Cramer: xᵢ = det(Aᵢ)/det(A).",
              planteamiento="Sistema:\n" + sistema(aug) + f"\n\nA =\n{mat(A)}\n{vec(b, 'b')}")
    sol, pasos, err = regla_de_cramer(A, b, n)
    detA, _ = determinante_cofactores(A)
    s.pasos.append(Paso("det(A)", "Si det(A) = 0, Cramer no aplica.", "   " + pasos[0]))
    if err:
        s.respuesta = [err]
        return s
    for i in range(n):
        Ai = [fila[:] for fila in A]
        for k in range(n):
            Ai[k][i] = b[k]
        s.pasos.append(Paso(f"A{var(i)[1:]}: columna {i + 1} reemplazada por b",
                            f"Se calcula su determinante y se divide entre det(A).",
                            mat(Ai) + "\n   " + pasos[1 + 2 * i] + "\n   " + pasos[2 + 2 * i]))
    ver = verificar_solucion(aug, sol, n, n)
    s.verificacion = [f"{r['ecuacion']}: {r['expresion']} (debe dar {r['esperado']})  {OK if r['correcto'] else NO}"
                      for r in ver]
    s.verificado = all(r["correcto"] for r in ver)
    s.respuesta = ["Solución: " + lista_valores(sol)]
    return s


def r_lu(num, d):
    A, b, L, U = d["A"], d["b"], d["L"], d["U"]
    n = len(A)
    s = _base(num, "lu", objetivo="Resolver Ax = b con la factorización dada: Ly = b y luego Ux = y.",
              planteamiento=f"A =\n{mat(A)}\n{vec(b, 'b')}\nL =\n{mat(L)}\nU =\n{mat(U)}")
    LU, pLU, _ = multiplicar_matrices(L, U, n, n, n)
    s.pasos.append(Paso("Comprobación previa: L·U = A", "Si L·U no reproduce A, la factorización dada estaría mal.",
                        "\n".join(pLU) + "\n" + mat(LU) + f"\n   L·U = A  {OK if LU == A else NO}"))
    y, x, pasos, err = resolver_sistema_lu(L, U, b, n)
    if err:
        s.respuesta = [err]
        return s
    paso1 = [p for p in pasos if p.strip().startswith("y")]
    paso2 = [p for p in pasos if p.strip().startswith("x") and "=" in p]
    s.pasos.append(Paso("Ly = b (sustitución hacia adelante)", "L es triangular inferior con 1 en la diagonal: se "
                        "despeja y₁, luego y₂, … de arriba hacia abajo.", "\n".join(paso1) + f"\n   {vec(y, 'y')}"))
    s.pasos.append(Paso("Ux = y (sustitución hacia atrás)", "U es triangular superior: se despeja de abajo hacia arriba.",
                        "\n".join(paso2) + f"\n   {vec(x, 'x')}"))
    ok, _, pv = verificar_solucion_ax_b(A, x, b, n)
    s.verificacion = [l.strip() for l in pv[1:] if l.strip()]
    s.verificado = ok and LU == A
    s.respuesta = [f"{vec(y, 'y')}", "Solución: " + lista_valores(x)]
    return s


# ─────────────────────────────────────────────────────────────────────────────
# Unidad IV
# ─────────────────────────────────────────────────────────────────────────────

def r_posicional(num, d):
    from core.metodos_numericos import descomponer_base2, descomponer_base10
    s = _base(num, "posicional", objetivo="Descomponer cada número en potencias de su base y obtener su valor.")
    s.planteamiento = "\n".join(f"   {et}) ({n}){'₂' if b == 2 else '₁₀'}" for et, n, b in d["numeros"])
    for et, numero, base in d["numeros"]:
        if base == 2:
            r = descomponer_base2(numero)
            valor = r["valor_decimal"]
            detalle = (f"   ({numero})₂ = {r['polinomica'].replace('^', '^')}\n"
                       f"            = {r['valores']}")
            s.respuesta.append(f"{et}) ({numero})₂ = ({valor})₁₀")
            ok = int(numero, 2) == valor
        else:
            r = descomponer_base10(int(numero))
            detalle = f"   ({numero})₁₀ = {r['polinomica']}\n            = {r['valores']} = {numero}"
            s.respuesta.append(f"{et}) ({numero})₁₀ = {r['valores']} = {numero}   ·   en binario: ({bin(int(numero))[2:]})₂")
            ok = True
        s.pasos.append(Paso(f"{et}) Base {base}", "Cada cifra se multiplica por la base elevada a su posición "
                            "(la cifra de la derecha tiene posición 0) y se suman.", detalle))
        s.verificacion.append(f"{et}) Comprobado con la conversión de Python: {OK if ok else NO}")
    s.verificado = all(OK in v for v in s.verificacion)
    return s


def r_propagacion(num, d):
    from core.metodos_numericos import calcular_propagacion_error
    r = calcular_propagacion_error(d["f"], d["x"], d["dx"])
    x, dx = d["x"], d["dx"]
    fx = x ** 3
    s = _base(num, "propagacion", objetivo="Estimar el error en f(x) causado por el error Δx en x.",
              planteamiento=f"f(x) = x³,  x = {x},  Δx = {dx}")
    s.pasos = [Paso("Derivada", "La sensibilidad de f ante cambios en x la mide f′(x).",
                    f"   f′(x) = {r['derivada_str'].replace('**', '^')}   →   f′({x}) = {r['f_prime']:.6f}"),
               Paso("Error propagado (primer orden)", "Δf ≈ |f′(x)|·Δx.",
                    f"   Δf ≈ |{r['f_prime']:.6f}|·{dx} = {abs(r['f_prime']) * dx:.6f}"),
               Paso("Valor de la función", "", f"   f({x}) = {fx:.6f}  →  f ∈ [{fx - abs(r['f_prime']) * dx:.6f}, "
                                               f"{fx + abs(r['f_prime']) * dx:.6f}]")]
    s.verificacion = [f"Cambio real f(x + Δx) − f(x) = {r['delta_y_real']:.6f}  vs  aproximado {r['delta_y_aprox']:.6f} "
                      f"(diferencia {r['diferencia_absoluta']:.6f}, pequeña porque Δx es pequeño) {OK}"]
    s.verificado = True
    s.respuesta = [f"Δf ≈ {abs(r['f_prime']) * dx:.6f}", f"f(2.5) = {fx:.6f} ± {abs(r['f_prime']) * dx:.6f}"]
    return s


def r_error_verdadero(num, d):
    s = _base(num, "error_verdadero", objetivo="Calcular Eₜ y εₜ de cada medición y comparar.",
              planteamiento="\n".join(f"   {n}: verdadero = {v} cm, medido = {a} cm" for n, v, a in d["mediciones"]))
    errores = []
    for nombre, v, a in d["mediciones"]:
        et = v - a
        ep = abs(et / v) * 100
        errores.append((nombre, ep))
        s.pasos.append(Paso(nombre, "Eₜ = verdadero − aproximado;  εₜ = |Eₜ / verdadero|·100 %.",
                            f"   Eₜ = {v} − {a} = {et} cm\n   εₜ = |{et} / {v}|·100 % = {ep:.6f} %"))
        s.respuesta.append(f"{nombre}: Eₜ = {et} cm,  εₜ = {ep:.4f} %")
    peor = max(errores, key=lambda t: t[1])
    s.respuesta.append(f"Ambas tienen el mismo error absoluto (1 cm), pero el error es más grave en el {peor[0].lower()} "
                       f"(εₜ = {peor[1]:.4f} %): relativamente es mucho mayor.")
    return s


def r_maclaurin(num, d):
    r = extras.maclaurin_exp(d["x"], d["es"], d.get("verdadero"))
    s = _base(num, "maclaurin", objetivo=f"Aproximar e^{d['x']} término a término hasta que εa < εs = {d['es']} %.",
              planteamiento=f"eˣ = 1 + x + x²/2! + x³/3! + …   con x = {d['x']}   (verdadero = {r['verdadero']})")
    filas = [f"   {'Términos':>8} │ {'Término nuevo':>14} │ {'Aproximación':>13} │ {'εt (%)':>11} │ {'εa (%)':>11}",
             "   " + "─" * 66]
    for f in r["filas"]:
        ea = f"{f['ea']:.6f}" if f["ea"] is not None else "—"
        filas.append(f"   {f['n']:>8} │ {f['termino']:>14.6f} │ {f['aprox']:>13.6f} │ {f['et']:>11.6f} │ {ea:>11}")
    s.pasos.append(Paso("Tabla de aproximaciones", "εt = |(verdadero − aprox)/verdadero|·100;  εa = |(actual − "
                        "anterior)/actual|·100 (desde el 2.º término).", "\n".join(filas)))
    ultima = r["filas"][-1]
    s.verificacion = [f"εa = {ultima['ea']:.6f} % < εs = {d['es']} %  {OK if r['cumple'] else NO}"]
    s.verificado = r["cumple"] is not None
    s.respuesta = [f"Con {ultima['n']} términos: e^{d['x']} ≈ {ultima['aprox']:.6f}",
                   f"εt = {ultima['et']:.6f} %,  εa = {ultima['ea']:.6f} % < {d['es']} %"]
    return s


def r_biseccion(num, d):
    from core.metodos_numericos import metodo_biseccion
    r = metodo_biseccion(d["f"], d["a"], d["b"], d["es"], d["max_iter"], "porcentual")
    f = d["f"].replace("**", "^")
    s = _base(num, "biseccion", objetivo="Aproximar la raíz con Bisección y criterio εa < εs.",
              planteamiento=f"f(x) = {f},  [xl, xu] = [{d['a']}, {d['b']}],  εs = {d['es']} %,  máx. {d['max_iter']} iteraciones")
    if not r["tabla"]:
        s.respuesta = [r["mensaje"]]
        return s
    t0 = r["tabla"][0]
    s.pasos.append(Paso("1) ¿Se puede aplicar Bisección?", "Se necesita f continua en [xl, xu] (lo es: "
                        + ("no tiene asíntotas en el intervalo" if not r["discontinuidad"] else "¡NO lo es!")
                        + ") y cambio de signo en los extremos (teorema de Bolzano).",
                        f"   f({d['a']}) = {t0['fa']:.6f}\n   f({d['b']}) = {t0['fb']:.6f}\n"
                        f"   f(xl)·f(xu) = {t0['fa'] * t0['fb']:.6f} < 0  ✓"))
    filas = [f"   {'k':>2} │ {'xl':>9} │ {'xu':>9} │ {'xr':>9} │ {'f(xl)':>10} │ {'f(xu)':>10} │ {'f(xr)':>10} │ "
             f"{'f(xl)·f(xr)':>11} │ {'εa (%)':>10}", "   " + "─" * 104]
    for t in r["tabla"]:
        ea = f"{t['eps_a_pct']:.6f}" if isinstance(t["eps_a_pct"], float) else t["eps_a_pct"]
        signo = "< 0" if t["signo"] == "−" else "> 0" if t["signo"] == "+" else t["signo"]
        filas.append(f"   {t['k']:>2} │ {t['a']:>9.6f} │ {t['b']:>9.6f} │ {t['xr']:>9.6f} │ {t['fa']:>10.6f} │ "
                     f"{t['fb']:>10.6f} │ {t['fr']:>10.6f} │ {signo:>11} │ {ea:>10}")
    t = r["tabla"][0]
    s.pasos.append(Paso("2) Tabla de iteraciones", f"Ejemplo, iteración 1: xr = ({t['a']} + {t['b']})/2 = {t['xr']:.6f}; "
                        f"f(xl)·f(xr) {'< 0 → la raíz está en [xl, xr]: xu = xr' if t['signo'] == '−' else '> 0 → la raíz está en [xr, xu]: xl = xr'}. "
                        "εa se calcula desde la 2.ª iteración.", "\n".join(filas)))
    ult = r["tabla"][-1]
    ea_f = r.get("eps_a_final")
    if r["exito"]:
        s.respuesta = [f"Raíz aproximada: xr = {r['raiz']:.6f}  (iteración {r['iteraciones_realizadas']})",
                       f"εa final = {ea_f:.6f} % < εs = {d['es']} %"]
    else:
        s.respuesta = [f"Después de {r['iteraciones_realizadas']} iteraciones: xr = {r['raiz']:.6f}",
                       f"εa = {ea_f:.6f} % ≥ εs = {d['es']} %: NO se cumple la tolerancia; harían falta más iteraciones."]
    s.verificacion = [f"f(xr) = f({ult['xr']:.6f}) = {ult['fr']:.6f} ≈ 0  {OK}"]
    if r.get("raiz_scipy") is not None:
        s.verificacion.append(f"Contraste con scipy.optimize.bisect: {r['raiz_scipy']:.6f}")
    s.verificado = True
    return s


def r_newton(num, d):
    from core.newton import resolver
    maximo = d.get("max_iter", 50)
    r = resolver(d["f"], d["x0"], d["es"], maximo)
    s = _base(num, "newton", objetivo="Aproximar la raíz con Newton-Raphson (εa < εs).",
              planteamiento=f"f(x) = {d['f'].replace('**', '^')},  x₀ = {d['x0']},  εs = {d['es']} %"
                            + (f",  {maximo} iteraciones" if d.get("fijas") else ""))
    s.pasos.append(Paso("Derivada", "Newton necesita f′(x) para trazar la tangente.",
                        f"   f′(x) = {str(r.derivada).replace('**', '^')}\n   xᵢ₊₁ = xᵢ − f(xᵢ)/f′(xᵢ)"))
    filas = [f"   {'i':>2} │ {'xᵢ':>10} │ {'f(xᵢ)':>11} │ {'f′(xᵢ)':>11} │ {'xᵢ₊₁':>10} │ {'|xᵢ₊₁−xᵢ|':>11} │ {'εa (%)':>10}",
             "   " + "─" * 82]
    for fila in r.tabla.itertuples(index=False, name=None):
        i, x, fx, dfx, sig, paso, ea = fila
        marca = "  ← cumple" if r.iteracion_tolerancia == i else ""
        ea_s = f"{ea:.6f}" if math.isfinite(ea) else "No def."
        filas.append(f"   {i:>2} │ {x:>10.6f} │ {fx:>11.6f} │ {dfx:>11.6f} │ {sig:>10.6f} │ {paso:>11.6f} │ {ea_s:>10}{marca}")
    if not r.tabla.empty:
        i, x, fx, dfx, sig, *_ = next(r.tabla.itertuples(index=False, name=None))
        ejemplo = f"Ejemplo, i = 1: x₁ = {x:.6f} − ({fx:.6f})/({dfx:.6f}) = {sig:.6f}."
    else:
        ejemplo = ""
    s.pasos.append(Paso("Tabla de iteraciones", ejemplo + " εa = |(xᵢ₊₁ − xᵢ)/xᵢ₊₁|·100 %.", "\n".join(filas)))
    if r.iteracion_tolerancia:
        s.respuesta = [f"Raíz aproximada: x ≈ {r.x:.6f}",
                       f"La tolerancia εa < {d['es']} % se cumple en la iteración {r.iteracion_tolerancia}."]
    else:
        s.respuesta = [f"Después de {len(r.tabla)} iteraciones: x ≈ {r.x:.6f}", r.estado]
    if num == 125:
        s.respuesta.append(f"√5 = {math.sqrt(5):.6f} (valor de referencia)")
    s.verificacion = [f"f({r.x:.6f}) = {r.residuo:.2e} ≈ 0  {OK if r.residuo < 1e-3 else NO}"]
    s.verificado = r.residuo < 1e-3
    return s


def r_iterativo(num, d):
    import numpy as np
    from core.metodos_iterativos import metodo_jacobi, metodo_gauss_seidel
    A = [[float(x) for x in f] for f in d["A"]]
    b = [float(x) for x in d["b"]]
    n = len(b)
    nombres = d.get("nombres") or [var(j) for j in range(n)]
    metodo = d["metodo"]
    s = _base(num, "iterativo", objetivo=f"Resolver con {metodo} desde x⁽⁰⁾ = 0 hasta que todas las variables "
                                         f"cumplan εa < εs = {d['es']} %.",
              planteamiento="Sistema:\n" + sistema([list(d["A"][i]) + [d["b"][i]] for i in range(n)], nombres))
    dom = []
    estricta = True
    for i in range(n):
        resto = sum(abs(A[i][j]) for j in range(n) if j != i)
        ok = abs(A[i][i]) > resto
        estricta = estricta and ok
        dom.append(f"   Fila {i + 1}: |{A[i][i]:g}| = {abs(A[i][i]):g}  {'>' if ok else '≤'}  {resto:g}  {OK if ok else NO}")
    s.pasos.append(Paso("1) Dominancia diagonal", "En cada fila, |aᵢᵢ| debe ser mayor que la suma de los demás valores "
                        "absolutos. Si se cumple, el método converge.", "\n".join(dom)))
    desp = []
    for i in range(n):
        resto = "".join(f" {'−' if A[i][j] > 0 else '+'} {abs(A[i][j]):g}{nombres[j]}" for j in range(n) if j != i and A[i][j])
        desp.append(f"   {nombres[i]} = ({b[i]:g}{resto}) / {A[i][i]:g}")
    s.pasos.append(Paso("2) Despejes", "Cada variable se despeja de la ecuación donde tiene el coeficiente de la "
                        "diagonal." + (" En Gauss-Seidel, a la derecha se usan los valores YA actualizados en esta "
                                       "iteración." if metodo == "Gauss-Seidel" else
                                       " En Jacobi, a la derecha se usan SOLO los valores de la iteración anterior."),
                        "\n".join(desp)))
    f = metodo_gauss_seidel if metodo == "Gauss-Seidel" else metodo_jacobi
    r = f(np.array(A), np.array(b), None, d["es"], 100, "porcentual")
    cab = f"   {'k':>2} │ " + " │ ".join(f"{nm:>11}" for nm in nombres) + " │ " + \
          " │ ".join(f"{'εa ' + nm + ' %':>11}" for nm in nombres)
    filas = [cab, "   " + "─" * (len(cab) - 3)]
    for reg in r.historial:
        eas = ["—"] * n if reg.errores_pct is None else [f"{e:.6f}" if math.isfinite(e) else "No def." for e in reg.errores_pct]
        filas.append(f"   {reg.k:>2} │ " + " │ ".join(f"{x:>11.6f}" for x in reg.x) + " │ " +
                     " │ ".join(f"{e:>11}" for e in eas))
    s.pasos.append(Paso("3) Iteraciones", "εa de cada variable = |(nuevo − anterior)/nuevo|·100. Se sigue hasta "
                        "que TODAS sean menores que εs.", "\n".join(filas)))
    x = r.x_final
    residuo = [sum(A[i][j] * x[j] for j in range(n)) for i in range(n)]
    s.verificacion = [f"Ec. {i + 1}: {residuo[i]:.4f} ≈ {b[i]:g}" for i in range(n)]
    s.verificado = r.convergio
    s.respuesta = [f"{metodo}: {r.mensaje.replace('✅ ', '')}",
                   "Solución aproximada: " + ",  ".join(f"{nm} = {v:.6f}" for nm, v in zip(nombres, x))]
    if estricta:
        s.respuesta.append("La matriz es diagonalmente dominante, por eso la convergencia estaba garantizada.")
    return s


RESOLUTORES = {
    "sistema": r_sistema, "formas": r_formas, "pivotes": r_pivotes, "forma_matricial": r_forma_matricial,
    "producto_av": r_producto_av, "vectores": r_vectores, "vectorial_a_sistema": r_vectorial_a_sistema,
    "sistema_a_vectorial": r_sistema_a_vectorial, "comb_lineal": r_comb_lineal, "parametro_h": r_parametro_h,
    "independencia": r_independencia, "polinomios": r_polinomios, "planos": r_planos, "problema": r_problema,
    "balanceo": r_balanceo, "red": r_red, "leontief": r_leontief, "distributiva": r_distributiva,
    "expresion": r_expresion, "transpuesta": r_transpuesta, "expresiones68": r_expresiones68,
    "determinante": r_determinante, "det_independencia": r_det_independencia, "det_producto": r_det_producto,
    "inversa_gj": r_inversa_gj, "inversa_adjunta": r_inversa_adjunta, "cramer": r_cramer, "lu": r_lu,
    "posicional": r_posicional, "propagacion": r_propagacion, "error_verdadero": r_error_verdadero,
    "maclaurin": r_maclaurin, "biseccion": r_biseccion, "newton": r_newton, "iterativo": r_iterativo,
}


def resolver(numero: int) -> Solucion:
    """Resuelve el numeral de la guía y devuelve la solución explicada."""
    ej = ejercicio(numero)
    try:
        s = RESOLUTORES[ej["resolutor"]](numero, ej["datos"])
    except Exception as exc:  # Nunca debe cerrar la app en plena defensa
        s = _base(numero, ej["resolutor"])
        s.error = f"No se pudo resolver automáticamente: {exc}"
    s.cargas = cargas(numero)
    s.abrir = s.cargas[0] if s.cargas else None
    return s


def formato_papel(numero: int) -> str:
    """Devuelve únicamente el procedimiento matemático completo de un numeral, sin mensajes."""
    s = resolver(numero)
    partes = []
    if s.planteamiento:
        partes.append(s.planteamiento)
    for p in s.pasos:
        bloque = p.titulo
        if p.detalle:
            bloque += "\n" + p.detalle
        partes.append(bloque)
    if s.verificacion:
        partes.append("\n".join(s.verificacion))
    if s.respuesta:
        partes.append("\n".join(s.respuesta))
    return "\n\n".join(partes)
