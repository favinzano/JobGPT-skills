#!/usr/bin/env python3
"""Mira qué archivos de la búsqueda existen en una carpeta y dice el siguiente paso. Sin red.
Si hay postulaciones/, dice también en qué va cada oferta. Uso: python3 estado.py [carpeta]"""
import sys, pathlib, re, csv
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PASOS = [("mi-perfil.md", "perfil-maestro"), ("direccion.md", "direccion-y-mercado"), ("ofertas.csv", "buscar-vacantes"),
         ("analisis.md", "analizar-oferta"), ("*Resume*.docx", "cv-ats"), ("*Cover*.docx", "carta-y-formularios"),
         ("linkedin.md", "linkedin"), ("candidaturas.csv", "seguimiento")]
POR_OFERTA = {"analizar-oferta", "cv-ats", "carta-y-formularios"}
def leer(f): return f.read_text(encoding="utf-8", errors="replace")
def docs(d): return [x for x in d.glob("*.docx") if not x.name.startswith("~$")]
CERRADO = {"enviada", "respuesta", "entrevista", "oferta", "rechazada", "retirada"}  # 'guardada' aún no se envió
def norma(x): return re.sub(r"\W+", " ", (x or "").lower()).strip()
def registrada(d, candidaturas):
    """El estado de esta oferta en candidaturas.csv. Con enlace en los dos lados decide el enlace; si no, empresa y puesto."""
    datos = dict(re.findall(r"(?m)^(Empresa|Puesto|Enlace): (.*)$", leer(d / "aviso.txt").split("\n\n")[0])); hallado = ""
    enlace = datos.get("Enlace", "").strip().rstrip("/"); enlace = "" if enlace == "sin enlace" else enlace
    for r in candidaturas:
        otro = (r.get("enlace") or "").strip().rstrip("/")
        igual = otro == enlace if otro and enlace else norma(r.get("empresa")) != "" and all(norma(r.get(k.lower())) == norma(datos.get(k)) for k in ("Empresa", "Puesto"))
        if igual: hallado = (r.get("estado") or "").strip().lower()
    return hallado if hallado in CERRADO else ""
def oferta(d, perfil, candidaturas):
    """El siguiente paso de una oferta. Un archivo más viejo que lo que revisa no cuenta."""
    if not (d / "aviso.txt").exists(): return "falta aviso.txt"
    if e := registrada(d, candidaturas): return f"{e.upper()} según candidaturas.csv"
    if not (d / "analisis.md").exists(): return "analizar"
    if not (d / "decision.md").exists(): return "ESPERA TU DECISIÓN: ¿postular o no?"
    decision = leer(d / "decision.md").strip().lower().splitlines()[:1]
    if decision == ["no postular"]: return "descartada por ti"
    if decision != ["postular"]: return "decision.md no se entiende: la primera línea debe ser 'postular' o 'no postular'"
    if not list(d.glob("*Resume*.docx")): return "redactar el resume"
    ver, rev = d / "verificacion.txt", d / "revision.md"
    if not ver.exists() or any(x.stat().st_mtime > ver.stat().st_mtime for x in docs(d)): return "verificar con check_ats.py (no hay verificación o es anterior al documento)"
    if perfil.exists() and perfil.stat().st_mtime > ver.stat().st_mtime: return "verificar otra vez con check_ats.py (mi-perfil.md cambió después de la verificación)"
    if leer(ver).count("=== TEXTO EXTRAÍDO ===") < len(docs(d)): return "verificar cada documento (verificacion.txt no trae la salida de todos)"
    if re.search(r"(?m)^FAIL\b", leer(ver)): return "corregir los FAIL de verificacion.txt"
    if not rev.exists() or ver.stat().st_mtime > rev.stat().st_mtime: return "pasar por el revisor (no hay revisión o es anterior a la verificación)"
    if "NO LISTO" in leer(rev): return "corregir lo que señaló el revisor"
    if "LISTO PARA QUE LO REVISE LA PERSONA" not in leer(rev): return "revision.md no trae veredicto: repetir la revisión"
    return "LISTA PARA QUE LA REVISES Y ENVÍES TÚ" + ("" if list(d.glob("*Cover*.docx")) else " (sin carta)")
d = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
if not d.is_dir(): sys.exit(f"No existe la carpeta {d}")
lotes = sorted(x for x in (d / "postulaciones").glob("*") if x.is_dir() and not x.name.startswith("."))
perfil = d / "mi-perfil.md"; falta = None
candidaturas = list(csv.DictReader(leer(d / "candidaturas.csv").lstrip("\ufeff").splitlines())) if (d / "candidaturas.csv").exists() else []
for patron, skill in PASOS:
    hay = sorted(x.name for x in d.glob(patron))
    if skill in POR_OFERTA and not hay: hay = [x.relative_to(d).as_posix() for l in lotes for x in sorted(l.glob(patron))]
    print(f"{'HECHO ' if hay else 'FALTA '} {skill:22} {', '.join(hay) or patron}")
    if not hay and not falta and not (lotes and skill in POR_OFERTA): falta = skill
if lotes:
    print("\nPor oferta:")
    for l in lotes: print(f"- {l.name}: {oferta(l, perfil, candidaturas)}")
print("\nSiguiente paso sugerido:", falta or ("lo que diga cada oferta de arriba" if lotes else "entrevistas u ofertas-y-negociacion, según lo que haya llegado"))
print("Esto solo mira archivos; la persona puede saltar al paso que necesite.")
