#!/usr/bin/env python3
"""Coincidencia deterministica de palabras clave entre un CV y una oferta.

El agente extrae las palabras clave de la oferta (con sus sinonimos) y este script
comprueba, siempre de la misma forma, cuales aparecen en el CV.

Uso:
  python3 coincidencia_keywords.py --cv cv.txt --keywords keywords.json [--json]

Formatos aceptados para --cv: .txt, .md, .pdf (requiere pypdf), .docx (sin dependencias).

keywords.json: lista de objetos
  [{"keyword": "Power BI", "sinonimos": ["PowerBI"], "obligatoria": true}, ...]
o una lista simple de cadenas: ["SQL", "Power BI"].

Resultado por palabra clave:
  Si       -> el termino exacto de la oferta aparece en el CV
  Parcial  -> solo aparece un sinonimo (muchos ATS no lo reconocen)
  No       -> no aparece
"""
import argparse
import json
import re
import sys
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicodedata
from pathlib import Path


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = texto.lower()
    texto = re.sub(r"[^\w+#./ -]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def leer_cv(ruta: Path) -> str:
    ext = ruta.suffix.lower()
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            sys.exit("Falta pypdf: pip install pypdf (o convierte el CV a .txt)")
        return "\n".join((p.extract_text() or "") for p in PdfReader(str(ruta)).pages)
    if ext == ".docx":
        import zipfile
        from xml.etree import ElementTree as ET
        W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        root = ET.fromstring(zipfile.ZipFile(ruta).read("word/document.xml"))
        return "\n".join("".join(t.text or "" for t in p.iter(W + "t")) for p in root.iter(W + "p"))
    return ruta.read_text(encoding="utf-8", errors="ignore")


def aparece(termino: str, texto_norm: str) -> int:
    t = normalizar(termino)
    if not t:
        return 0
    patron = r"(?<![\w])" + re.escape(t) + r"(?![\w])"
    return len(re.findall(patron, texto_norm))


def cargar_keywords(ruta: Path):
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    salida = []
    for item in datos:
        if isinstance(item, str):
            salida.append({"keyword": item, "sinonimos": [], "obligatoria": False})
        else:
            salida.append({
                "keyword": item["keyword"],
                "sinonimos": item.get("sinonimos", []) or [],
                "obligatoria": bool(item.get("obligatoria", False)),
            })
    return salida


def analizar(cv_texto: str, keywords):
    cv_norm = normalizar(cv_texto)
    filas = []
    for k in keywords:
        exactas = aparece(k["keyword"], cv_norm)
        sin_encontrados = [s for s in k["sinonimos"] if aparece(s, cv_norm)]
        if exactas:
            estado = "Si"
        elif sin_encontrados:
            estado = "Parcial"
        else:
            estado = "No"
        filas.append({
            "keyword": k["keyword"],
            "obligatoria": k["obligatoria"],
            "estado": estado,
            "veces": exactas,
            "sinonimos_encontrados": sin_encontrados,
        })
    total = len(filas)
    si = sum(f["estado"] == "Si" for f in filas)
    parcial = sum(f["estado"] == "Parcial" for f in filas)
    oblig = [f for f in filas if f["obligatoria"]]
    resumen = {
        "total": total,
        "si": si,
        "parcial": parcial,
        "no": total - si - parcial,
        "pct_exacto": round(100 * si / total, 1) if total else 0.0,
        "pct_con_sinonimos": round(100 * (si + parcial) / total, 1) if total else 0.0,
        "obligatorias_total": len(oblig),
        "obligatorias_cubiertas": sum(f["estado"] != "No" for f in oblig),
    }
    return resumen, filas


def a_markdown(resumen, filas) -> str:
    lineas = [
        f"Palabras clave: {resumen['si']} de {resumen['total']} exactas "
        f"({resumen['pct_exacto']}%), {resumen['si'] + resumen['parcial']} contando sinonimos "
        f"({resumen['pct_con_sinonimos']}%)",
    ]
    if resumen["obligatorias_total"]:
        lineas.append(
            f"Obligatorias cubiertas: {resumen['obligatorias_cubiertas']} de {resumen['obligatorias_total']}"
        )
    lineas += ["", "| Palabra clave | Obligatoria | En el CV | Detalle |", "|---|---|---|---|"]
    orden = {"No": 0, "Parcial": 1, "Si": 2}
    for f in sorted(filas, key=lambda x: (not x["obligatoria"], orden[x["estado"]])):
        if f["estado"] == "Si":
            detalle = f"{f['veces']} " + ("vez" if f["veces"] == 1 else "veces")
        elif f["estado"] == "Parcial":
            detalle = "solo sinonimo: " + ", ".join(f["sinonimos_encontrados"])
        else:
            detalle = "-"
        lineas.append(
            f"| {f['keyword']} | {'Si' if f['obligatoria'] else 'No'} | {f['estado']} | {detalle} |"
        )
    return "\n".join(lineas)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cv", required=True, type=Path)
    ap.add_argument("--keywords", required=True, type=Path)
    ap.add_argument("--json", action="store_true", help="salida en JSON en lugar de Markdown")
    a = ap.parse_args()
    resumen, filas = analizar(leer_cv(a.cv), cargar_keywords(a.keywords))
    if a.json:
        print(json.dumps({"resumen": resumen, "filas": filas}, ensure_ascii=False, indent=2))
    else:
        print(a_markdown(resumen, filas))


if __name__ == "__main__":
    main()
