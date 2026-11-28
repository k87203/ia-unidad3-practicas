# Práctica 4 · Ontología de la retícula de Ingeniería en Ciencia de Datos
# Inteligencia Artificial (CDC-2411) · Unidad 3
# Equipo: Rosas Bautista Diego Rubén · Reyes García Yair
#
# Requiere: pip install rdflib
# Construye la ontología con rdflib, la guarda en reticula_icd.ttl (para abrirla en
# Protégé con HermiT) y compara consultas SPARQL antes y después de razonar.
from pathlib import Path

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import OWL, RDF, RDFS

EX = Namespace("http://example.org/reticula-icd#")
AQUI = Path(__file__).resolve().parent


def construir():
    g = Graph()
    g.bind("icd", EX)
    g.bind("owl", OWL)

    # ---------------- TBox: clases ----------------
    for c in ["Asignatura", "AsignaturaBasica", "AsignaturaEspecialidad",
              "Competencia", "Docente", "Unidad"]:
        g.add((EX[c], RDF.type, OWL.Class))
    g.add((EX.AsignaturaBasica, RDFS.subClassOf, EX.Asignatura))
    g.add((EX.AsignaturaEspecialidad, RDFS.subClassOf, EX.Asignatura))

    # ---------------- TBox: propiedades (dominio y rango) ----------------
    propiedades = [
        ("tienePrerrequisito", "Asignatura", "Asignatura"),
        ("desarrolla", "Asignatura", "Competencia"),
        ("imparte", "Docente", "Asignatura"),
        ("tieneUnidad", "Asignatura", "Unidad"),
    ]
    for p, dom, ran in propiedades:
        g.add((EX[p], RDF.type, OWL.ObjectProperty))
        g.add((EX[p], RDFS.domain, EX[dom]))
        g.add((EX[p], RDFS.range, EX[ran]))
    # La seriación es transitiva: si A requiere B y B requiere C, A requiere C
    g.add((EX.tienePrerrequisito, RDF.type, OWL.TransitiveProperty))

    # ---------------- ABox: asignaturas ----------------
    # Solo se tipan con la subclase; que son Asignatura lo debe deducir el razonador
    basicas = ["FundamentosProgramacion", "CalculoDiferencial", "CalculoIntegral",
               "AlgebraLineal", "ProbabilidadEstadistica"]
    especialidad = ["EstructurasDatos", "AdquisicionDatos", "InteligenciaArtificial",
                    "AprendizajeAutomatico", "AprendizajeProfundo"]
    for a in basicas:
        g.add((EX[a], RDF.type, EX.AsignaturaBasica))
    for a in especialidad:
        g.add((EX[a], RDF.type, EX.AsignaturaEspecialidad))

    # Seriación (solo la relación directa; la transitividad deduce el resto)
    pre = [("CalculoIntegral", "CalculoDiferencial"),
           ("ProbabilidadEstadistica", "CalculoIntegral"),
           ("EstructurasDatos", "FundamentosProgramacion"),
           ("InteligenciaArtificial", "EstructurasDatos"),
           ("AprendizajeAutomatico", "ProbabilidadEstadistica"),
           ("AprendizajeAutomatico", "AlgebraLineal"),
           ("AprendizajeProfundo", "AprendizajeAutomatico")]
    for a, b in pre:
        g.add((EX[a], EX.tienePrerrequisito, EX[b]))

    # Competencias (no se tipan: el rango de 'desarrolla' las hará Competencia)
    g.add((EX.InteligenciaArtificial, EX.desarrolla, EX.RepresentarConocimientoLPO))
    g.add((EX.AprendizajeAutomatico, EX.desarrolla, EX.EntrenarModelosPredictivos))
    g.add((EX.AprendizajeProfundo, EX.desarrolla, EX.DisenarRedesNeuronales))
    g.add((EX.AdquisicionDatos, EX.desarrolla, EX.IntegrarFuentesDatos))

    # Docentes (no se tipan: el dominio de 'imparte' los hará Docente)
    g.add((EX.JoseIsraelCampero, EX.imparte, EX.InteligenciaArtificial))
    g.add((EX.JoseIsraelCampero, RDFS.label, Literal("José Israel Campero Domínguez")))
    g.add((EX.DocenteAprendizajeProfundo, EX.imparte, EX.AprendizajeProfundo))

    # Unidad (no se tipa: el rango de 'tieneUnidad' la hará Unidad)
    g.add((EX.InteligenciaArtificial, EX.tieneUnidad, EX.Unidad3RepresentacionConocimiento))
    g.add((EX.Unidad3RepresentacionConocimiento, RDFS.label,
           Literal("Unidad 3 · Representación del conocimiento y razonamiento")))
    return g


def materializar(g):
    """Razonador mínimo: aplica rdfs9 (subclase), rdfs2 (dominio), rdfs3 (rango)
    y la transitividad hasta que no aparezcan tripletas nuevas. Devuelve cuántas agregó."""
    total = 0
    while True:
        nuevas = {}                        # dict como conjunto ordenado: salida reproducible
        # rdfs9: (x a C) ∧ (C subClassOf D) -> (x a D)
        for c, d in g.subject_objects(RDFS.subClassOf):
            for x in g.subjects(RDF.type, c):
                nuevas[(x, RDF.type, d)] = None
        # rdfs2: (p domain C) ∧ (x p y) -> (x a C)
        for p, c in g.subject_objects(RDFS.domain):
            for x, _ in g.subject_objects(p):
                nuevas[(x, RDF.type, c)] = None
        # rdfs3: (p range C) ∧ (x p y) -> (y a C)
        for p, c in g.subject_objects(RDFS.range):
            for _, y in g.subject_objects(p):
                nuevas[(y, RDF.type, c)] = None
        # owl:TransitiveProperty: (x p y) ∧ (y p z) -> (x p z)
        for p in g.subjects(RDF.type, OWL.TransitiveProperty):
            for x, y in sorted(g.subject_objects(p)):
                for z in sorted(g.objects(y, p)):
                    nuevas[(x, p, z)] = None
        nuevas = [t for t in nuevas if t not in g]
        if not nuevas:                     # punto fijo: nada nuevo
            return total
        for t in nuevas:
            g.add(t)
        total += len(nuevas)


PREFIJOS = "PREFIX icd: <http://example.org/reticula-icd#>\n"

# Preguntas de competencia 1, 2 y 3
CONSULTAS = [
    # 1. ¿Qué asignaturas hay que aprobar antes de Aprendizaje Profundo?
    "SELECT ?materia WHERE { icd:AprendizajeProfundo icd:tienePrerrequisito ?materia }",
    # 2. ¿Quiénes son docentes?
    "SELECT ?x WHERE { ?x a icd:Docente }",
    # 3. ¿Cuántas asignaturas tiene la retícula modelada?
    "SELECT (COUNT(?a) AS ?n) WHERE { ?a a icd:Asignatura }",
]

# Pregunta de competencia 4: competencias de los prerrequisitos de Aprendizaje Profundo
EXTRA = """SELECT ?materia ?competencia WHERE {
  icd:AprendizajeProfundo icd:tienePrerrequisito ?materia .
  ?materia icd:desarrolla ?competencia }"""


def consultar(g, q):
    """Ejecuta la consulta y devuelve las filas como tuplas de texto (icd:Nombre o valor)."""
    filas = []
    for fila in g.query(PREFIJOS + q):
        filas.append(tuple(t.n3(g.namespace_manager) if not isinstance(t, Literal) else str(t)
                           for t in fila))
    return filas


def main():
    g = construir()
    print(f"Tripletas explícitas: {len(g)}")
    explicito = Graph()                  # copia sin inferencias para Protégé
    for prefijo, ns in g.namespaces():
        explicito.bind(prefijo, ns)
    for t in g:
        explicito.add(t)

    for q in CONSULTAS:
        print("ANTES:", consultar(g, q))
    print(f"Tripletas inferidas: {materializar(g)}")
    for q in CONSULTAS:
        print("DESPUÉS:", consultar(g, q))
    print("EXTRA:", consultar(g, EXTRA))

    explicito.serialize(AQUI / "reticula_icd.ttl", format="turtle")
    print("Ontología guardada en reticula_icd.ttl")


if __name__ == "__main__":
    main()
