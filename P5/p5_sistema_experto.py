# Práctica 5 · Sistema experto «Asesor de técnicas de IA»
# Inteligencia Artificial (CDC-2411) · Unidad 3
# Equipo: Rosas Bautista Diego Rubén · Reyes García Yair
#
# Uso:
#   python p5_sistema_experto.py          -> modo conversacional (pregunta al usuario)
#   python p5_sistema_experto.py --demo   -> ejecuta los 5 casos de validación con respuestas fijas
#
# Componentes:
#   Base de conocimiento  -> lista REGLAS (separada del motor)
#   Memoria de trabajo    -> self.mt: (atributo, valor) -> FC
#   Motor de inferencia   -> agenda() y ejecutar(): ciclo reconocer–actuar
#   Factores de certeza   -> combinar() (MYCIN) y FC(regla) × mín(FC de condiciones)
#   Explicación           -> como() y self.traza
#   Interfaz              -> interfaz() y el diccionario PREGUNTAS
import sys
import unicodedata

# ---------------------------------------------------------------------------
# Base de conocimiento: (id, condiciones, conclusión, FC de la regla, prioridad)
# Prioridad 10 = clasificación, 5 = técnica principal, 4 = alternativa.
# La condición de familia va primero en cada regla: así el motor no pregunta de más.
# ---------------------------------------------------------------------------
REGLAS = [
    ("R1", [("tipo", "camino")], ("familia", "busqueda"), 1.0, 10),
    ("R2", [("tipo", "asignacion")], ("familia", "csp"), 1.0, 10),
    ("R3", [("tipo", "optimizacion")], ("familia", "local"), 1.0, 10),
    ("R4", [("tipo", "juego")], ("familia", "adversarial"), 1.0, 10),

    ("R5", [("familia", "busqueda"), ("heuristica", "si")],
     ("tecnica", "A* con heurística admisible"), 0.9, 5),
    ("R6", [("familia", "busqueda"), ("heuristica", "no"), ("costos_iguales", "si")],
     ("tecnica", "Búsqueda en anchura (BFS)"), 0.85, 5),
    ("R7", [("familia", "busqueda"), ("heuristica", "no"), ("costos_iguales", "no")],
     ("tecnica", "Costo uniforme (Dijkstra)"), 0.9, 5),
    ("R8", [("familia", "busqueda"), ("heuristica", "si"), ("tamano", "grande")],
     ("tecnica", "Búsqueda voraz primero el mejor"), 0.6, 4),
    ("R9", [("familia", "busqueda"), ("heuristica", "no"), ("tamano", "grande")],
     ("tecnica", "Profundización iterativa (IDS)"), 0.7, 4),

    ("R10", [("familia", "csp")],
     ("tecnica", "Backtracking con MRV y forward checking"), 0.9, 5),
    ("R11", [("familia", "csp"), ("tamano", "grande")],
     ("tecnica", "Min-conflictos"), 0.7, 4),

    ("R12", [("familia", "local"), ("espacio", "discreto")],
     ("tecnica", "Recocido simulado"), 0.8, 5),
    ("R13", [("familia", "local"), ("espacio", "continuo")],
     ("tecnica", "Algoritmo genético"), 0.75, 5),
    ("R14", [("familia", "local"), ("espacio", "discreto"), ("tamano", "pequeno")],
     ("tecnica", "Ascenso de colina con reinicios"), 0.7, 4),
    ("R15", [("familia", "local"), ("espacio", "continuo"), ("tamano", "grande")],
     ("tecnica", "Algoritmo genético"), 0.6, 4),       # apoya la misma conclusión que R13

    ("R16", [("familia", "adversarial"), ("tamano", "pequeno")],
     ("tecnica", "Minimax completo"), 0.95, 5),
    ("R17", [("familia", "adversarial"), ("tamano", "grande")],
     ("tecnica", "Minimax con poda alfa-beta"), 0.9, 5),
    ("R18", [("familia", "adversarial"), ("tamano", "grande")],
     ("tecnica", "Monte Carlo en árbol (MCTS)"), 0.7, 4),
]

# Atributos que se le preguntan al usuario: texto y opciones válidas
PREGUNTAS = {
    "tipo": ("¿Qué tipo de problema es?", ["camino", "asignacion", "optimizacion", "juego"]),
    "heuristica": ("¿Dispones de una estimación de la distancia a la meta?", ["si", "no"]),
    "costos_iguales": ("¿Todas las acciones cuestan lo mismo?", ["si", "no"]),
    "espacio": ("¿Las variables son discretas o continuas?", ["discreto", "continuo"]),
    "tamano": ("¿El espacio de estados es pequeño o grande?", ["pequeno", "grande"]),
}


def combinar(fc1, fc2):
    """Combinación MYCIN de dos evidencias positivas: FC1 + FC2 (1 − FC1). Nunca supera 1."""
    return fc1 + fc2 * (1 - fc1)


class SistemaExperto:
    def __init__(self, preguntar):
        self.preguntar = preguntar      # función atributo -> respuesta (usuario o demo)
        self.mt = {}                    # memoria de trabajo: (atributo, valor) -> FC
        self.traza = {}                 # (atributo, valor) -> [(regla o "usuario", FC aportado)]
        self.preguntados = set()
        self.log_preguntas = []
        self.disparadas = set()         # refracción: cada regla se dispara una sola vez

    def valor(self, atr, val):
        """Devuelve el FC de (atr, val). Si atr es preguntable y aún no se pregunta, pregunta UNA vez."""
        if atr in PREGUNTAS and atr not in self.preguntados:
            self.preguntados.add(atr)
            resp = self.preguntar(atr)
            self.log_preguntas.append((atr, resp))
            self.mt[(atr, resp)] = 1.0          # las respuestas del usuario son seguras
            self.traza[(atr, resp)] = [("usuario", 1.0)]
        return self.mt.get((atr, val), 0.0)

    def agenda(self):
        """Reglas no disparadas cuyas condiciones se cumplen, ordenadas por prioridad.
        FC de la conclusión = FC(regla) × mín(FC de las condiciones)."""
        ag = []
        for rid, conds, concl, fc_r, prio in REGLAS:
            if rid in self.disparadas:
                continue
            fcs = []
            for atr, val in conds:          # evaluación perezosa: si una falla, no pregunta lo demás
                fc = self.valor(atr, val)
                if fc <= 0:
                    break
                fcs.append(fc)
            else:
                ag.append((prio, fc_r * min(fcs), rid, concl))
        ag.sort(key=lambda r: (-r[0], -r[1]))   # resolución de conflictos: prioridad, luego FC
        return ag

    def ejecutar(self):
        """Ciclo reconocer–actuar: dispara la regla de mayor prioridad hasta vaciar la agenda."""
        while True:
            ag = self.agenda()                  # reconocer
            if not ag:
                break
            prio, fc, rid, concl = ag[0]        # resolver conflicto
            self.disparadas.add(rid)            # actuar
            previo = self.mt.get(concl, 0.0)
            self.mt[concl] = combinar(previo, fc) if previo else fc
            self.traza.setdefault(concl, []).append((rid, fc))
        tecnicas = [(v, fc) for (a, v), fc in self.mt.items() if a == "tecnica"]
        return sorted(tecnicas, key=lambda t: -t[1])

    def como(self, hecho):
        """Módulo de explicación: lista las reglas que concluyeron el hecho y sus condiciones."""
        lineas = []
        for rid, fc in self.traza.get(hecho, []):
            if rid == "usuario":
                lineas.append(f"  {hecho[0]} = {hecho[1]}: respuesta del usuario")
                continue
            regla = next(r for r in REGLAS if r[0] == rid)
            conds = " Y ".join(f"{a}={v} (FC {self.mt[(a, v)]:.2f})" for a, v in regla[1])
            lineas.append(f"  {rid}: SI {conds} ENTONCES {hecho[0]}={hecho[1]} "
                          f"[FC regla {regla[3]} -> aporta {fc:.2f}]")
            for a, v in regla[1]:               # explica también las premisas derivadas
                if a not in PREGUNTAS:
                    lineas += ["  " + l for l in self.como((a, v))]
        return lineas


def normalizar(texto):
    """Minúsculas y sin acentos ni espacios extra: «Sí» -> «si», «Pequeño» -> «pequeno»."""
    sin_acentos = unicodedata.normalize("NFD", texto.strip().lower())
    return "".join(c for c in sin_acentos if unicodedata.category(c) != "Mn")


def preguntar_usuario(atr):
    """Pregunta por consola y repite hasta recibir una opción válida."""
    texto, opciones = PREGUNTAS[atr]
    while True:
        resp = normalizar(input(f"  ? {texto} ({'/'.join(opciones)}): "))
        if resp in opciones:
            return resp
        print(f"    Respuesta no válida. Opciones: {', '.join(opciones)}")


def preguntar_fijo(respuestas):
    """Para el modo --demo: responde desde un diccionario y muestra la pregunta."""
    def preguntar(atr):
        resp = respuestas[atr]
        print(f"  ? {PREGUNTAS[atr][0]} -> {resp}")
        return resp
    return preguntar


def interfaz(preguntar):
    se = SistemaExperto(preguntar)
    recomendaciones = se.ejecutar()
    if not recomendaciones:
        print("No hay una técnica recomendada para esas respuestas.")
    for tecnica, fc in recomendaciones:
        print(f"Recomendación: {tecnica} (FC = {fc:.2f})")
        for linea in se.como(("tecnica", tecnica)):
            print(linea)
    preguntas = [a for a, _ in se.log_preguntas]
    print(f"  Preguntas hechas: {len(preguntas)} -> {preguntas}")
    return se


# Los 5 casos de validación. Se incluyen respuestas que el sistema no debería
# necesitar (p. ej. el espacio en un problema de rutas) para comprobar que no las pregunta.
CASOS = [
    ("1. Rutas de reparto con coordenadas",
     {"tipo": "camino", "heuristica": "si", "costos_iguales": "no",
      "espacio": "discreto", "tamano": "grande"}),
    ("2. Horario de laboratorios",
     {"tipo": "asignacion", "heuristica": "no", "costos_iguales": "si",
      "espacio": "discreto", "tamano": "pequeno"}),
    ("3. Ajuste de 12 parámetros reales",
     {"tipo": "optimizacion", "heuristica": "no", "costos_iguales": "si",
      "espacio": "continuo", "tamano": "grande"}),
    ("4. El gato (tic-tac-toe)",
     {"tipo": "juego", "heuristica": "no", "costos_iguales": "si",
      "espacio": "discreto", "tamano": "pequeno"}),
    ("5. Caso propio: laberinto sin heurística, pasos de costo 1",
     {"tipo": "camino", "heuristica": "no", "costos_iguales": "si",
      "espacio": "discreto", "tamano": "pequeno"}),
]


def main():
    if "--demo" in sys.argv:
        for nombre, respuestas in CASOS:
            print(f"\n=== {nombre} ===")
            interfaz(preguntar_fijo(respuestas))
    else:
        print("Asesor de técnicas de IA · responde con una de las opciones entre paréntesis.")
        try:
            interfaz(preguntar_usuario)
        except (EOFError, KeyboardInterrupt):   # Ctrl+C, Ctrl+Z o fin de la entrada
            print("\nSesión terminada sin completar las preguntas.")
            sys.exit(1)


if __name__ == "__main__":
    main()
