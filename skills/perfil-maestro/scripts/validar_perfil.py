#!/usr/bin/env python3
"""Revisa que mi-perfil.md esté completo antes de usarlo; no comprueba que sus datos sean verdad. Sin red. Uso: python3 validar_perfil.py mi-perfil.md"""
import re, sys
if len(sys.argv) != 2: sys.exit("Uso: python3 validar_perfil.py mi-perfil.md")
t = open(sys.argv[1], encoding="utf-8").read()
fail, warn = [], []
for sec in ("Experiencia", "Educación", "Skills (English)"):
    if not re.search(r"(?mi)^#+\s*" + re.escape(sec), t): fail.append(f"falta la sección '{sec}'")
for sec in ("Experiencia", "Educación", "Skills (English)"):
    m = re.search(r"(?mis)^(#+)\s*" + re.escape(sec) + r"[^\n]*\n(.*?)(?=^#{1,2}\s|\Z)", t)
    body = re.sub(r"(?m)^#+.*$|\[[^\]]*\]|[-*|:]", "", m[2]).strip() if m else ""
    if m and not body: fail.append(f"la sección '{sec}' está vacía")
if not re.search(r"[\w.+-]+@[\w-]+\.\w+", t): fail.append("falta un email de contacto")
if re.search(r"(?i)\b\d{3}([ -])\d{2}\1\d{4}\b|(?:\bssn\b|social security|seguro social|seguridad social)\D{0,25}\d{3}[ .-]?\d{2}[ .-]?\d{4}\b", t): fail.append("parece haber un SSN: bórralo")
if re.search(r"(?i)fecha (de )?nacimiento|date of birth|\bDOB\b|\bborn (in|on)\b|\bnacid[oa] (en|el) \d|estado civil|marital status", t): fail.append("hay fecha de nacimiento o estado civil: bórralo")
if not re.search(r"(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|ene|abr|ago|dic)[a-z]*\.? (de )?(19|20)\d\d\b|\b(0?[1-9]|1[0-2])/(19|20)\d\d\b", t): warn.append("no hay fechas con mes y año, como 'mar 2021' o 'Mar 2021'")
pend = re.findall(r"(?i)\[(?:pendiente|pending)[^\]]*\]", t)
if pend: warn.append(f"{len(pend)} dato(s) pendientes por confirmar")
for x in fail: print("FAIL ", x)
for x in warn: print("WARN ", x)
print(f"{len(fail)} FAIL, {len(warn)} WARN. Esto mira que el perfil esté completo; que cada dato sea verdad lo confirma la persona.")
sys.exit(1 if fail else 0)
