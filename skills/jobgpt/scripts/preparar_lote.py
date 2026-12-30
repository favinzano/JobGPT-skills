#!/usr/bin/env python3
"""Crea una carpeta por oferta para trabajar varias a la vez sin que un archivo pise a otro. Sin red.
Uso: python3 preparar_lote.py ofertas.csv                 lista las ofertas con su número
     python3 preparar_lote.py ofertas.csv --filas 1,3,4   crea postulaciones/empresa-puesto/aviso.txt para esas"""
import argparse, csv, pathlib, re, sys, unicodedata
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
def slug(x):
    x = unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().lower()
    x = re.sub(r"[^a-z0-9]+", "-", x).strip("-")
    if len(x) > 60: x = x[:61].rsplit("-", 1)[0][:60]  # sin cortar una palabra a la mitad
    return x or "oferta"
def campo(r, k): return " ".join((r.get(k) or "").split())
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv"); ap.add_argument("--filas", default=""); ap.add_argument("--carpeta", default="postulaciones")
    ap.add_argument("--max", type=int, default=5, help="ofertas por lote (5): cada una gasta su propio análisis")
    a = ap.parse_args()
    with open(a.csv, encoding="utf-8-sig", newline="") as fh:
        lector = csv.DictReader(fh); columnas = set(lector.fieldnames or []); filas = list(lector)
    if faltan := {"empresa", "puesto", "texto"} - columnas: sys.exit(f"Faltan las columnas {', '.join(sorted(faltan))}")
    if not a.filas:
        for i, r in enumerate(filas, 1): print(f"{i:3}  {campo(r, 'empresa')} - {campo(r, 'puesto')}  {campo(r, 'url') or 'sin enlace'}{'' if campo(r, 'texto') else '  (sin texto)'}")
        return
    try: nums = list(dict.fromkeys(int(x) for x in a.filas.split(",")))
    except ValueError: sys.exit("--filas lleva números separados por comas, por ejemplo 1,3,4")
    if malas := [n for n in nums if not 1 <= n <= len(filas)]: sys.exit(f"No existen las filas {malas}: hay {len(filas)}")
    if len(nums) > a.max: sys.exit(f"Son {len(nums)} ofertas y el lote admite {a.max}. Elige menos o sube --max")
    fallo = False
    for n in nums:
        r = filas[n - 1]; nombre = f"{campo(r, 'empresa')} - {campo(r, 'puesto')}"
        if not campo(r, "texto"): print(f"FALTA   {nombre}: sin texto del aviso no hay nada que analizar"); fallo = True; continue
        enlace = f"Enlace: {campo(r, 'url') or 'sin enlace'}"
        aviso = f"Empresa: {campo(r, 'empresa')}\nPuesto: {campo(r, 'puesto')}\nLugar: {campo(r, 'ubicacion')}\n{enlace}\n\n{r['texto'].strip()}\n"
        base = slug(f"{r['empresa']} {r['puesto']}"); k = 1
        while True:
            d = pathlib.Path(a.carpeta) / (base if k == 1 else f"{base}-{k}"); f = d / "aviso.txt"
            if not f.exists():
                d.mkdir(parents=True, exist_ok=True); f.write_text(aviso, encoding="utf-8"); print(f"CREADA  {d.as_posix()}"); break
            viejo = f.read_text(encoding="utf-8")
            if viejo == aviso or campo(r, "url") and enlace in viejo.splitlines()[:4]: print(f"YA ESTÁ {d.as_posix()} (no la toqué)"); break
            k += 1  # misma empresa y puesto, otro aviso
    sys.exit(1 if fallo else 0)
if __name__ == "__main__": main()
