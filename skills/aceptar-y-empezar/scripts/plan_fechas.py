#!/usr/bin/env python3
"""Calcula fechas clave desde el primer día de trabajo. No descuenta feriados. Sin red.
Uso: python3 plan_fechas.py AAAA-MM-DD"""
import sys
from datetime import date, timedelta as td
if len(sys.argv) != 2: sys.exit("Uso: python3 plan_fechas.py AAAA-MM-DD")
try: d = date.fromisoformat(sys.argv[1])
except ValueError: sys.exit("Fecha no válida: usa AAAA-MM-DD")
x, n = d, 0
while n < 3:
    x += td(1); n += x.weekday() < 5
for nombre, f in [("Aviso a tu empleo actual (2 semanas, costumbre, no ley general)", d - td(14)), ("Form I-9 Sección 1, a más tardar", d),
                  ("Form I-9 Sección 2 la completa el empleador, a más tardar", x), ("Revisión día 30", d + td(30)), ("Revisión día 60", d + td(60)), ("Revisión día 90", d + td(90))]:
    print(f"{f.isoformat()} {['lun','mar','mié','jue','vie','sáb','dom'][f.weekday()]}  {nombre}")
print("I-9: https://www.uscis.gov/i-9-central . COBRA: al menos 60 días para elegirlo, https://www.dol.gov/agencies/ebsa")
