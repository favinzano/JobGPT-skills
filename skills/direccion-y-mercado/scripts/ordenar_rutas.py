#!/usr/bin/env python3
"""Ordena rutas de carrera con los pesos y notas de la persona; marca datos de mercado sin fuente. Sin red.
Uso: python3 ordenar_rutas.py rutas.json"""
import json, sys
if len(sys.argv) != 2: sys.exit("Uso: python3 ordenar_rutas.py rutas.json (ver assets/rutas.example.json)")
d = json.load(open(sys.argv[1], encoding="utf-8"))
if not isinstance(d, dict) or not isinstance(d.get("pesos"), dict) or not isinstance(d.get("rutas"), list) or any(not isinstance(r, dict) or not r.get("titulo") or not isinstance(r.get("notas"), dict) for r in d["rutas"]):
    sys.exit("El archivo necesita 'pesos' y una lista 'rutas', cada una con 'titulo' y 'notas' (ver assets/rutas.example.json)")
pesos = d["pesos"]; filas = []
if not pesos or any(isinstance(p, bool) or not isinstance(p, (int, float)) or p < 0 for p in pesos.values()) or sum(pesos.values()) <= 0:
    sys.exit("Los pesos deben ser números de 0 en adelante y sumar más de 0")
for r in d["rutas"]:
    falta = [k for k in pesos if k not in r["notas"]]
    if falta: sys.exit(f"{r['titulo']}: falta nota de {', '.join(falta)}")
    if any(isinstance(n := r["notas"][k], bool) or not isinstance(n, (int, float)) or not 1 <= n <= 5 for k in pesos): sys.exit(f"{r['titulo']}: las notas van de 1 a 5, sin comillas")
    total = sum(r["notas"][k] * p for k, p in pesos.items()) / sum(pesos.values())
    filas.append((total, r["titulo"], r.get("fuente") or "SIN FUENTE de mercado"))
for total, titulo, fuente in sorted(filas, key=lambda x: (-x[0], x[1])):
    print(f"{total:.2f}  {titulo}  [{fuente}]")
print("El orden refleja los pesos que diste; no predice contratación.")
