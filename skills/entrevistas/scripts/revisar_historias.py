#!/usr/bin/env python3
"""Comprueba que cada historia tenga S, T, A, R sin pendientes y estima su duración. Sin red.
Uso: python3 revisar_historias.py historias.md   (cada historia: '## título' y líneas 'S:', 'T:', 'A:', 'R:')"""
import re, sys
if len(sys.argv) != 2: sys.exit("Uso: python3 revisar_historias.py historias.md")
t = open(sys.argv[1], encoding="utf-8-sig").read()
bloques = re.split(r"(?m)^## +", t)[1:]
if not bloques: sys.exit("FAIL no hay historias con encabezado '## título'")
mal = 0
for b in bloques:
    titulo = b.split("\n")[0].strip()
    trozos = re.split(r"(?m)^(?:[-*] )?\**([STAR])(?::\**|\**:)", b)  # cada parte llega hasta la siguiente letra, aunque ocupe varias líneas
    fin = r"(?mi)^(?:#+ |\**(?:notas?|habilidades|preguntas?)\b[^\n]*:)"  # lo que sigue ya no es parte de la historia
    partes = {k: re.split(fin, v)[0].strip() for k, v in zip(trozos[1::2], trozos[2::2])}
    vacio = r"(?i)(?:pendiente|por completar|completar|n/?a|todo|tbd|no s[eé]|ningun[oa])\W*|(?-i:TODO|TBD):.*"
    falta = [k for k in "STAR" if not re.search(r"\w", partes.get(k, "")) or re.fullmatch(vacio, partes[k], re.S) or re.search(r"\[[^\]]*\](?!\()|<[^<>\n]+>|_{3,}", partes[k])]
    seg = round(len(" ".join(partes.values()).split()) / 140 * 60)
    if falta: mal += 1; print(f"FAIL  {titulo}: incompleta ({', '.join(falta)})")
    else: print(f"{'PASS' if 30 <= seg <= 120 else 'WARN'}  {titulo}: ~{seg} s hablados (ideal 60-90, estimado a 140 palabras/min)")
print("Esto mira que la historia esté completa; que sea verdad lo confirma la persona.")
sys.exit(1 if mal else 0)
