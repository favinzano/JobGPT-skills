#!/usr/bin/env python3
"""Calcula la compensación del primer año con las cifras de cada oferta. No estima ni inventa. Sin red.
Uso: python3 comparar_ofertas.py ofertas.json  (ver assets/ofertas.example.json). Antes de impuestos."""
import json, sys
if len(sys.argv) != 2: sys.exit("Uso: python3 comparar_ofertas.py ofertas.json")
ofertas = json.load(open(sys.argv[1], encoding="utf-8"))
if not isinstance(ofertas, list) or not all(isinstance(o, dict) for o in ofertas): sys.exit("El archivo debe ser una lista de ofertas entre [ ] (ver assets/ofertas.example.json)")
for o in ofertas:
    falta = [k for k in ("base", "bonus_pct", "signing", "match_401k_pct", "prima_salud_mensual") if o.get(k) is None]
    for k in ("base", "bonus_pct", "signing", "match_401k_pct", "prima_salud_mensual"):
        v = o.get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
            sys.exit(f"{o.get('empresa','?')}: '{k}' debe ser un número de 0 en adelante, sin comas, $ ni % (por ejemplo 52000), o null si no lo sabes. Recibí: {v!r}")
    base = o.get("base")
    if base is None: print(f"{o.get('empresa','?')}: falta el salario base, no se calcula"); continue
    g = lambda k: o.get(k) or 0
    garantizado = base + g("signing") + base * g("match_401k_pct") / 100 - 12 * g("prima_salud_mensual")
    variable = base * g("bonus_pct") / 100
    print(f"{o.get('empresa','?')}: garantizado año 1 ${garantizado:,.0f} · bonus objetivo (no garantizado) ${variable:,.0f}"
          + (f" · SIN DATO (contado como 0): {', '.join(falta)}" if falta else ""))
print("No incluye impuestos, equity ni costo de vida. El match supone que aportas lo necesario y que se adquiere (vesting).")
