#!/usr/bin/env python3
"""No deja salir una referencia sin permiso o con datos incompletos. Sin red.
Uso: python3 revisar_referencias.py referencias.csv   (nombre,relacion,cargo,empresa,email,telefono,permiso)"""
import csv, sys
if len(sys.argv) != 2: sys.exit("Uso: python3 revisar_referencias.py referencias.csv")
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig"))); mal = 0
if not rows: sys.exit("FAIL no hay referencias")
for r in rows:
    p = []
    if (r.get("permiso") or "").strip().lower() not in ("si", "sí", "yes"): p.append("sin permiso confirmado")
    p += [f"falta {k}" for k in ("nombre", "relacion") if not (r.get(k) or "").strip()]
    if not ((r.get("email") or "").strip() or (r.get("telefono") or "").strip()): p.append("sin forma de contacto")
    mal += bool(p)
    print(f"{'FAIL' if p else 'PASS'}  {r.get('nombre') or '?'}{': ' + ', '.join(p) if p else ''}")
if len(rows) < 3: print("WARN  muchos empleadores piden 3")
sys.exit(1 if mal else 0)
