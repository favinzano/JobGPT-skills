#!/usr/bin/env python3
"""Cruza el Connections.csv exportado de LinkedIn con una lista de empresas.

Uso:
  python3 cruce_contactos.py --csv Connections.csv --empresas "Grupo Andino Digital, BBVA" \
      [--alias alias.json] [--area "datos,analytics"] [--json]
  python3 cruce_contactos.py --csv Connections.csv --empresas-archivo empresas.txt --alias alias.json

alias.json (solo alias que el usuario confirmo):
  {"Grupo Andino Digital": ["GAD2"], "Mercado Libre": ["MELI"]}

Resultado en dos grupos separados:
  CONFIRMADOS   -> coincidencia "exacta" (mismo nombre normalizado, con o sin espacios)
                   o "alias verificado" (aparece en alias.json)
  PARA REVISAR  -> no cuentan como contactos hasta que el usuario los confirme:
                   "contiene nombre" (ej. "BBVA Research" para "BBVA")
                   "posible sigla"   (ej. "GAD2" o "GAD" para "Grupo Andino Digital")
                   Si el usuario confirma uno, se añade a alias.json para la proxima vez.

Relevancia del contacto: RRHH (Recursos Humanos / Talent / Recruiting) o Area (cargo con --area).
"""
import argparse
import csv
import io
import json
import re
import sys
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicodedata
from pathlib import Path

SUFIJOS = {
    "inc", "llc", "ltd", "ltda", "limited", "corp", "corporation", "co", "company", "gmbh", "ag",
    "sa", "sas", "sl", "slu", "srl", "spa", "sac", "saa", "plc", "bv", "nv", "pty",
}
VACIAS = {"de", "del", "la", "las", "los", "el", "y", "e", "and", "of", "the", "for", "en"}
RRHH = ["recursos humanos", "rrhh", "talent", "talento", "recruit", "reclut", "human resources",
        "hr ", "people", "seleccion", "headhunt", "sourcer", "adquisicion de talento"]


def sin_acentos(t: str) -> str:
    t = unicodedata.normalize("NFKD", t)
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def normalizar_empresa(nombre: str) -> str:
    t = sin_acentos(nombre or "")
    t = t.replace("&", " and ")
    t = re.sub(r"(?<=\b\w)\.(?=\w\b)", "", t)  # s.a. -> sa, c.v. -> cv
    t = t.replace(".", "")
    # Se descartan los signos, no las palabras entre paréntesis.
    t = re.sub(r"[^\w\s()]", " ", t)
    partes = re.sub(r"([()])", r" \1 ", t).split()
    # Solo sufijos al final y fuera de paréntesis; "Group" puede ser parte del nombre.
    while len(partes) > 1:
        if len(partes) > 3 and partes[-3:] == ["sa", "de", "cv"]:
            del partes[-3:]
        elif partes[-1] in SUFIJOS:
            partes.pop()
        else:
            break
    return " ".join(p for p in partes if p not in {"(", ")"})


def compacto(n: str) -> str:
    return n.replace(" ", "")


def iniciales(nombre_norm: str) -> str:
    return "".join(p[0] for p in nombre_norm.split() if p not in VACIAS and p[0].isalpha())


def contiene_palabras(a: str, b: str) -> bool:
    if not a or not b:
        return False
    corto, largo = (a, b) if len(a) <= len(b) else (b, a)
    if len(corto) < 3:
        return False
    return re.search(r"(?<!\w)" + re.escape(corto) + r"(?!\w)", largo) is not None


def posible_sigla(candidato_norm: str, objetivo_norm: str) -> bool:
    """'gad2' o 'gad' frente a 'grupo andino digital' (iniciales 'gad').

    Solo nombres de una palabra y hasta 6 caracteres; se ignoran los digitos.
    Debe coincidir con las iniciales completas o con un prefijo de al menos 2 letras.
    """
    if " " in candidato_norm or len(candidato_norm) > 6:
        return False
    letras = re.sub(r"\d", "", candidato_norm)
    ini = iniciales(objetivo_norm)
    if len(letras) < 2 or len(ini) < 2:
        return False
    return ini.startswith(letras) or letras == ini


def cargar_alias(ruta):
    if not ruta:
        return {}
    datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    alias = {}
    for empresa, lista in datos.items():
        clave = compacto(normalizar_empresa(empresa))
        alias.setdefault(clave, set()).update(compacto(normalizar_empresa(a)) for a in lista if a)
    return alias


def leer_conexiones(ruta: Path):
    texto = ruta.read_text(encoding="utf-8-sig", errors="ignore")
    lineas = texto.splitlines()
    inicio = next((i for i, l in enumerate(lineas) if "first name" in l.lower() and "company" in l.lower()), None)
    if inicio is None:
        sys.exit("No encontre la fila de encabezados (First Name, ..., Company). ¿Es el Connections.csv de LinkedIn?")
    filas = []
    for r in csv.DictReader(io.StringIO("\n".join(lineas[inicio:]))):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        filas.append({
            "nombre": f"{r.get('first name', '')} {r.get('last name', '')}".strip(),
            "empresa": r.get("company", ""),
            "cargo": r.get("position", ""),
            "url": r.get("url", ""),
            "conectados_desde": r.get("connected on", ""),
        })
    return filas


def relevancia(cargo: str, area_terms):
    c = sin_acentos(cargo) + " "
    etiquetas = []
    if any(t in c for t in RRHH):
        etiquetas.append("RRHH")
    if area_terms and any(sin_acentos(t) in c for t in area_terms):
        etiquetas.append("Area")
    return etiquetas


def clasificar(n: str, objetivo: str, alias_obj: set):
    if n == objetivo or compacto(n) == compacto(objetivo):
        return "confirmado", "exacta"
    if compacto(n) in alias_obj:
        return "confirmado", "alias verificado"
    if contiene_palabras(n, objetivo):
        return "revisar", "contiene nombre"
    if posible_sigla(n, objetivo):
        return "revisar", "posible sigla"
    return None, None


def cruzar(conexiones, empresas, area_terms, alias):
    resultado = []
    for emp in empresas:
        objetivo = normalizar_empresa(emp)
        alias_obj = alias.get(compacto(objetivo), set())
        confirmados, revisar = [], []
        for c in conexiones:
            n = normalizar_empresa(c["empresa"])
            if not n:
                continue
            grupo, tipo = clasificar(n, objetivo, alias_obj)
            if not grupo:
                continue
            item = {**c, "coincidencia": tipo, "relevancia": relevancia(c["cargo"], area_terms)}
            (confirmados if grupo == "confirmado" else revisar).append(item)
        clave = lambda x: ("Area" not in x["relevancia"], "RRHH" not in x["relevancia"], x["nombre"])
        confirmados.sort(key=clave)
        revisar.sort(key=clave)
        resultado.append({"empresa": emp, "confirmados": confirmados, "para_revisar": revisar})
    return resultado


def tabla(contactos):
    out = ["| Contacto | Cargo | Empresa en LinkedIn | Coincidencia | Relevancia | Conectados desde |",
           "|---|---|---|---|---|---|"]
    for c in contactos:
        out.append(f"| {c['nombre']} | {c['cargo']} | {c['empresa']} | {c['coincidencia']} | "
                   f"{', '.join(c['relevancia']) or '-'} | {c['conectados_desde']} |")
    return out


def a_markdown(resultado, total_conexiones) -> str:
    con = sum(1 for r in resultado if r["confirmados"])
    pend = sum(len(r["para_revisar"]) for r in resultado)
    out = [f"Conexiones leidas: {total_conexiones}",
           f"Empresas con contactos confirmados: {con} de {len(resultado)}",
           f"Coincidencias pendientes de revision: {pend}", "", "## Contactos confirmados"]
    for r in resultado:
        out += ["", f"### {r['empresa']} ({len(r['confirmados'])})"]
        out += tabla(r["confirmados"]) if r["confirmados"] else ["Sin contactos confirmados."]
    if pend:
        out += ["", "## Para revisar (NO son contactos confirmados)",
                "Confirma con el usuario si cada empresa es la misma. Si lo es, añade el nombre a alias.json."]
        for r in resultado:
            if r["para_revisar"]:
                out += ["", f"### ¿Es {r['empresa']}?"] + tabla(r["para_revisar"])
    out += ["", "Nota: el archivo solo incluye conexiones de primer grado y la empresa que cada una tiene "
                "en su perfil; puede estar desactualizado."]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", required=True, type=Path)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--empresas", help="lista separada por comas")
    g.add_argument("--empresas-archivo", type=Path, help="una empresa por linea")
    ap.add_argument("--alias", type=Path, help="JSON con alias verificados por el usuario")
    ap.add_argument("--area", default="", help="palabras del area del puesto, separadas por comas")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.empresas:
        empresas = [e.strip() for e in a.empresas.split(",") if e.strip()]
    else:
        empresas = [l.strip() for l in a.empresas_archivo.read_text(encoding="utf-8").splitlines() if l.strip()]
    area_terms = [t.strip() for t in a.area.split(",") if t.strip()]
    conexiones = leer_conexiones(a.csv)
    resultado = cruzar(conexiones, empresas, area_terms, cargar_alias(a.alias))
    if a.json:
        print(json.dumps({"conexiones_leidas": len(conexiones), "resultado": resultado}, ensure_ascii=False, indent=2))
    else:
        print(a_markdown(resultado, len(conexiones)))


if __name__ == "__main__":
    main()
