#!/usr/bin/env python3
"""Revisa un mensaje de networking antes de enviarlo. Sin red.
Uso: python3 revisar_mensaje.py mensaje.txt [--tipo nota|correo] [--limite N]
'nota' (invitación de LinkedIn) usa 200 caracteres por defecto: el límite cambia según la cuenta."""
import argparse, re, sys
ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--tipo", default="correo", choices=["nota", "correo"]); ap.add_argument("--limite", type=int); a = ap.parse_args()
t = open(a.file, encoding="utf-8").read().strip(); fail = []
if re.search(r"\[[^\]]*\]|\{[^}]*\}|<[A-Za-z][^<>@\n]{0,60}>|_{3,}", t): fail.append("quedan marcadores por completar")
if a.tipo == "nota" and len(t) > (a.limite or 200): fail.append(f"{len(t)} caracteres (límite {a.limite or 200})")
if a.tipo == "correo" and len(t.split()) > (a.limite or 150): fail.append(f"{len(t.split())} palabras (máximo {a.limite or 150})")
if "?" not in t: fail.append("no hay una pregunta o petición clara")
for x in fail: print("FAIL ", x)
print(f"{len(fail)} FAIL · {len(t)} caracteres, {len(t.split())} palabras")
sys.exit(1 if fail else 0)
