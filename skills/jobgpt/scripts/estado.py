#!/usr/bin/env python3
"""Mira qué archivos de la búsqueda existen en una carpeta y dice el siguiente paso. Sin red.
Uso: python3 estado.py [carpeta]"""
import sys, pathlib
PASOS = [("mi-perfil.md", "perfil-maestro"), ("direccion.md", "direccion-y-mercado"), ("ofertas.csv", "buscar-vacantes"),
         ("analisis.md", "analizar-oferta"), ("*Resume*.docx", "cv-ats"), ("*Cover*.docx", "carta-y-formularios"),
         ("linkedin.md", "linkedin"), ("candidaturas.csv", "seguimiento")]
d = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
if not d.is_dir(): sys.exit(f"No existe la carpeta {d}")
falta = None
for patron, skill in PASOS:
    hay = sorted(x.name for x in d.glob(patron))
    print(f"{'HECHO ' if hay else 'FALTA '} {skill:22} {', '.join(hay) or patron}")
    if not hay and not falta: falta = skill
print("\nSiguiente paso sugerido:", falta or "entrevistas u ofertas-y-negociacion, según lo que haya llegado")
print("Esto solo mira nombres de archivo; la persona puede saltar al paso que necesite.")
