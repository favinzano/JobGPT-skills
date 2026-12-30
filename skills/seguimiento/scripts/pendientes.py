#!/usr/bin/env python3
"""Muestra qué toca hacer hoy en candidaturas.csv. Solo biblioteca estándar, sin red.

Uso: python3 pendientes.py candidaturas.csv [--hoy AAAA-MM-DD] [--dias 7]
"""
import argparse
import csv
from datetime import date
import sys
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CERRADOS = {"rechazada", "retirada"}
ESTADOS = {"guardada", "enviada", "respuesta", "entrevista", "oferta"} | CERRADOS
ERRORES = ("fecha no válida", "estado no reconocido", "falta fecha_envio")


def fecha(texto):
    try:
        return date.fromisoformat((texto or "").strip())
    except ValueError:
        return None


def pendientes(filas, hoy, dias):
    salida = []
    for f in filas:
        estado = (f.get("estado") or "").strip().lower()
        if estado in CERRADOS:
            continue
        nombre = f"{f.get('empresa', '?')} - {f.get('puesto', '?')}"
        if estado not in ESTADOS:
            salida.append(f"{nombre}: estado no reconocido '{estado}', usa {', '.join(sorted(ESTADOS))}")
        if estado == "enviada" and not (f.get("fecha_envio") or "").strip():
            salida.append(f"{nombre}: falta fecha_envio, no puedo calcular el recordatorio")
        prox, envio = fecha(f.get("fecha_proximo")), fecha(f.get("fecha_envio"))
        for col, val in (("fecha_envio", envio), ("fecha_proximo", prox)):
            if (f.get(col) or "").strip() and not val:
                salida.append(f"{nombre}: fecha no válida en {col}, usa AAAA-MM-DD")
        if prox:
            if prox <= hoy:
                salida.append(f"{nombre}: {f.get('proximo_paso') or 'revisar'} (para el {prox})")
        elif estado == "enviada" and envio and (hoy - envio).days >= dias:
            salida.append(f"{nombre}: {(hoy - envio).days} días sin novedad, valorar un recordatorio")
    return salida


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv")
    ap.add_argument("--hoy", type=date.fromisoformat, default=date.today())
    ap.add_argument("--dias", type=int, default=7)
    a = ap.parse_args()
    with open(a.csv, encoding="utf-8-sig", newline="") as fh:
        lector = csv.DictReader(fh); columnas = set(lector.fieldnames or []); filas = [f for f in lector if any(isinstance(v, str) and v.strip() for v in f.values())]
    faltan = {"empresa", "puesto", "estado", "fecha_envio"} - columnas
    if faltan: raise SystemExit(f"Faltan las columnas {', '.join(sorted(faltan))}. Escríbelas en minúscula y separa con comas, no con punto y coma")
    lista = pendientes(filas, a.hoy, a.dias)
    print("\n".join(f"- {x}" for x in lista) if lista else "Nada pendiente para hoy.")
    if any(e in x for x in lista for e in ERRORES):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
