# Práctica 1 · Agente lógico del Wumpus
# Inteligencia Artificial (CDC-2411) · Unidad 3
# Alumno: Reyes García Yair (241120360)
#
# El agente visitó [1,1] y [2,1]: no percibió brisa en [1,1] y sí en [2,1].
# Con comprobación de modelos (TT-ENTAILS) decide qué casillas son seguras.
import itertools

# Siete símbolos proposicionales: 2^7 = 128 modelos posibles
SIMBOLOS = ["B11", "B21", "P11", "P12", "P21", "P22", "P31"]
POZOS = ["P11", "P12", "P21", "P22", "P31"]


def iff(a, b):
    """Bicondicional: verdadero cuando ambos lados tienen el mismo valor."""
    return a == b


def modelos():
    """Genera los 2^n modelos como diccionarios símbolo -> bool."""
    for valores in itertools.product([False, True], repeat=len(SIMBOLOS)):
        yield dict(zip(SIMBOLOS, valores))


def KB(m):
    """Devuelve True si el modelo m (dict símbolo -> bool) satisface R1 a R5."""
    r1 = not m["P11"]                                         # R1: ¬P11
    r2 = iff(m["B11"], m["P12"] or m["P21"])                  # R2: B11 ⇔ (P12 ∨ P21)
    r3 = iff(m["B21"], m["P11"] or m["P22"] or m["P31"])      # R3: B21 ⇔ (P11 ∨ P22 ∨ P31)
    r4 = not m["B11"]                                         # R4: ¬B11
    r5 = m["B21"]                                             # R5: B21
    return r1 and r2 and r3 and r4 and r5


def tt_entails(alfa):
    """KB |= alfa si alfa es verdadera en TODO modelo donde KB es verdadera."""
    for m in modelos():
        if KB(m) and not alfa(m):
            return False          # contraejemplo: la KB se cumple pero alfa no
    return True                   # no hubo contraejemplo


# Consultas: nombre que se imprime y función que evalúa α en un modelo
CONSULTAS = [
    ("¬P12", lambda m: not m["P12"]),
    ("P22", lambda m: m["P22"]),
    ("¬P22", lambda m: not m["P22"]),
    ("P22 ∨ P31", lambda m: m["P22"] or m["P31"]),
]


def main():
    todos = list(modelos())
    de_kb = [m for m in todos if KB(m)]
    print(f"Modelos totales: {len(todos)} | modelos de la KB: {len(de_kb)}")
    print()
    print("Modelos de la KB (valores de los pozos):")
    print("  #  " + "".join(f"{p:<7}" for p in POZOS).rstrip())
    for i, m in enumerate(de_kb, 1):
        print(f"  {i}  " + "".join(f"{str(m[p]):<7}" for p in POZOS).rstrip())
    print()
    ancho = max(len(nombre) for nombre, _ in CONSULTAS)
    for nombre, alfa in CONSULTAS:
        print(f"KB |= {nombre:<{ancho}} : {tt_entails(alfa)}")


if __name__ == "__main__":
    main()
