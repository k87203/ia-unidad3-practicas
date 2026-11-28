# Práctica 2 · Demostración por resolución
# Inteligencia Artificial (CDC-2411) · Unidad 3
# Alumno: Reyes García Yair (241120360)
#
# Cada literal es una cadena: "P" o "~P". Cada cláusula es un frozenset de literales.
# pl_resolution() demuestra KB |= α por refutación: agrega ¬α y busca la cláusula vacía.


def neg(l):
    """Complemento de un literal: P <-> ~P."""
    return l[1:] if l.startswith("~") else "~" + l


def fmt(c):
    """Texto de una cláusula con sus literales ordenados; la vacía se muestra como □."""
    return "{" + ", ".join(sorted(c)) + "}" if c else "□"


def es_tautologia(c):
    """Una cláusula con X y ~X siempre es verdadera: no aporta nada."""
    return any(neg(l) in c for l in c)


def resolver(ci, cj):
    """Devuelve la lista de resolventes de dos cláusulas."""
    res = []
    for l in ci:
        if neg(l) in cj:
            # (ci sin l) ∪ (cj sin ¬l)
            nueva = frozenset((ci - {l}) | (cj - {neg(l)}))
            if not es_tautologia(nueva):      # descartar tautologías
                res.append(nueva)
    return res


def pl_resolution(clausulas, meta_negada, verbose=True):
    """True si de clausulas ∪ meta_negada se deriva la cláusula vacía.
    Devuelve (resultado, número de resolventes nuevos generados)."""
    C = {frozenset(c) for c in clausulas} | {frozenset(c) for c in meta_negada}
    generados = 0
    ronda = 0
    while True:
        ronda += 1
        nuevas = set()
        lista = sorted(C, key=fmt)                 # orden fijo: salida reproducible
        for i, a in enumerate(lista):
            for b in lista[i + 1:]:
                for r in resolver(a, b):
                    if r not in C and r not in nuevas:
                        generados += 1
                        if verbose:
                            print(f"  [r{ronda}] {fmt(a)} + {fmt(b)} -> {fmt(r)}")
                    if not r:                      # cláusula vacía: contradicción
                        return True, generados
                    nuevas.add(r)
        if nuevas <= C:                            # nada nuevo: no es consecuencia
            return False, generados
        C |= nuevas


# Ejercicios ya convertidos a FNC (la conversión a mano está en el reporte)
EJERCICIOS = [
    ("A", "KB = {¬B11, B11 ⇔ (P12 ∨ P21)}  ¿KB |= ¬P12?",
     [{"~B11"}, {"~B11", "P12", "P21"}, {"~P12", "B11"}, {"~P21", "B11"}],
     [{"P12"}]),                                   # negación de ¬P12
    ("B", "KB = {P ⇒ Q, Q ⇒ R, R ⇒ S, P}  ¿KB |= S?",
     [{"~P", "Q"}, {"~Q", "R"}, {"~R", "S"}, {"P"}],
     [{"~S"}]),                                    # negación de S
    ("C", "KB = {P ∨ Q, P ⇒ R}  ¿KB |= R?",
     [{"P", "Q"}, {"~P", "R"}],
     [{"~R"}]),                                    # negación de R
]


def main():
    for i, (nombre, titulo, kb, meta_negada) in enumerate(EJERCICIOS):
        if i:
            print()
        print(f"Ejercicio {nombre}: {titulo}")
        resultado, generados = pl_resolution(kb, meta_negada)
        print(f"{nombre}: {resultado}  (resolventes nuevos: {generados})")


if __name__ == "__main__":
    main()
