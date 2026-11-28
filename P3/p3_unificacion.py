# Práctica 3 · Parte A · Unificación y encadenamiento hacia adelante en LPO
# Inteligencia Artificial (CDC-2411) · Unidad 3
# Equipo: Rosas Bautista Diego Rubén · Reyes García Yair
#
# Representación de términos:
#   - variable: cadena que empieza con minúscula ("x", "y0")
#   - constante: cadena que empieza con mayúscula ("West", "M1")
#   - compuesto/átomo: tupla (functor, arg1, arg2, ...), p. ej. ("Conoce", "Juan", "x")
import itertools


def es_var(t):
    """Una variable es una cadena que empieza con minúscula."""
    return isinstance(t, str) and t[:1].islower()


def sustituir(t, s):
    """Aplica la sustitución s al término t (siguiendo cadenas x -> y -> ...)."""
    if es_var(t) and t in s:
        return sustituir(s[t], s)
    if isinstance(t, tuple):
        return tuple(sustituir(a, s) for a in t)
    return t


def ocurre(v, t, s):
    """Verificación de ocurrencia: ¿la variable v aparece dentro de t?"""
    t = sustituir(t, s)
    if t == v:
        return True
    if isinstance(t, tuple):
        return any(ocurre(v, a, s) for a in t)
    return False


def unificar(x, y, s=None):
    """Devuelve el UMG como diccionario, o None si no unifican."""
    if s is None:
        s = {}
    x, y = sustituir(x, s), sustituir(y, s)
    if x == y:
        return s
    if es_var(x):                                   # caso x variable
        if ocurre(x, y, s):
            return None                             # falla por ocurrencia
        return {**s, x: y}
    if es_var(y):                                   # caso y variable
        if ocurre(y, x, s):
            return None
        return {**s, y: x}
    if isinstance(x, tuple) and isinstance(y, tuple) and len(x) == len(y):
        for a, b in zip(x, y):                      # elemento por elemento
            s = unificar(a, b, s)
            if s is None:
                return None
        return s
    return None                                     # constantes o functores distintos


def txt(t):
    """Texto legible de un átomo: ('Vende', 'West', 'M1', 'Nono') -> Vende(West, M1, Nono)."""
    if isinstance(t, tuple):
        return f"{t[0]}(" + ", ".join(txt(a) for a in t[1:]) + ")"
    return t


# ---------------------------------------------------------------------------
# Caso del coronel West
# ---------------------------------------------------------------------------
# Cada regla es (lista de premisas, conclusión)
REGLAS = [
    # R1: Americano(x) ∧ Arma(y) ∧ Vende(x, y, z) ∧ Hostil(z) ⇒ Criminal(x)
    ([("Americano", "x"), ("Arma", "y"), ("Vende", "x", "y", "z"), ("Hostil", "z")],
     ("Criminal", "x")),
    # R2: Misil(x) ∧ Posee(Nono, x) ⇒ Vende(West, x, Nono)
    ([("Misil", "x"), ("Posee", "Nono", "x")], ("Vende", "West", "x", "Nono")),
    # R3: Misil(x) ⇒ Arma(x)
    ([("Misil", "x")], ("Arma", "x")),
    # R4: Enemigo(x, America) ⇒ Hostil(x)
    ([("Enemigo", "x", "America")], ("Hostil", "x")),
]

HECHOS = [
    ("Posee", "Nono", "M1"),
    ("Misil", "M1"),
    ("Americano", "West"),
    ("Enemigo", "Nono", "America"),
]


def renombrar(regla, k):
    """Estandarizar aparte: agrega el número de regla a cada variable (x -> x0, x1, ...)."""
    def ren(t):
        if es_var(t):
            return f"{t}{k}"
        if isinstance(t, tuple):
            return tuple(ren(a) for a in t)
        return t
    premisas, concl = regla
    return [ren(p) for p in premisas], ren(concl)


def fol_fc_ask(hechos, meta):
    """Encadenamiento hacia adelante por rondas hasta derivar la meta o no obtener nada nuevo."""
    kb = set(hechos)
    ronda = 0
    while True:
        ronda += 1
        nuevos = set()
        intentos = 0
        print(f"Ronda {ronda}:")
        for k, regla in enumerate(REGLAS):
            premisas, concl = renombrar(regla, k)
            # todas las combinaciones de hechos, una por premisa
            for combo in itertools.product(sorted(kb), repeat=len(premisas)):
                intentos += 1
                s = {}
                for p, h in zip(premisas, combo):
                    s = unificar(p, h, s)
                    if s is None:
                        break
                if s is None:
                    continue
                q = sustituir(concl, s)
                if q not in kb and q not in nuevos:
                    nuevos.add(q)
                    print(f"  R{k + 1} disparada con θ={ {v: s[v] for v in s} } -> {txt(q)}")
                    s_meta = unificar(q, meta)
                    if s_meta is not None:
                        kb |= nuevos
                        print(f"  Combinaciones probadas en esta ronda: {intentos}")
                        print(f"  ¡Meta alcanzada en la ronda {ronda}!")
                        return s_meta
        print(f"  Combinaciones probadas en esta ronda: {intentos}")
        if not nuevos:
            print("  (sin hechos nuevos)")
            return False
        kb |= nuevos


# Los cinco pares de la Parte A
PARES = [
    (("Conoce", "Juan", "x"), ("Conoce", "Juan", "Juana")),
    (("Conoce", "Juan", "x"), ("Conoce", "y", "Isabel")),
    (("Conoce", "Juan", "x"), ("Conoce", "y", ("Madre", "y"))),
    (("Conoce", "Juan", "x"), ("Conoce", "x", "Isabel")),     # falla: x no puede valer Juan e Isabel
    (("P", "x"), ("P", ("F", "x"))),                          # falla: verificación de ocurrencia
]


def main():
    for a, b in PARES:
        print(f"UNIFICAR({a}, {b}) = {unificar(a, b)}")
    print()
    resultado = fol_fc_ask(HECHOS, ("Criminal", "w"))
    print(f"¿Criminal(West)? {resultado}")


if __name__ == "__main__":
    main()
