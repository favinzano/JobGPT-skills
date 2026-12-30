#!/usr/bin/env python3
"""Revisa largo, pendientes y cifras del texto de LinkedIn contra mi-perfil.md. Sin red.
Uso: python3 revisar_linkedin.py linkedin.md [--profile mi-perfil.md]
Límites usados (headline 220, About 2600) según guías publicadas; LinkedIn muestra el vigente al editar."""
import argparse, re, sys
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# <cifras> (bloque idéntico en check_ats.py y revisar_linkedin.py; tests/run_tests.py lo comprueba)
ANIO = r"(?<![$\d,.])(?:19|20)\d\d(?!\s?(?:%|\+|[km]\b|mil\b|million|millones)|\d|[,.]\d)"
CIFRA = re.compile(r"(?<![\w.,])(?:(?P<usd>us\$|usd|\$)\s?)?(?P<n>\.?\d(?:[\d.,]*\d)?)(?!\d|(?:st|nd|rd|th)\b)(?:\s?(?P<pct>%|percent\b|por ciento\b)|(?P<x>x\b)|(?P<k>k\b)|(?P<m>\s?mm\b|m\b)|(?P<b>bn?\b)|\s?(?P<billon>billions?\b|mil millones\b)|\s?(?P<mil>thousand\b|mil\b)|\s?(?P<millon>million(?:es|s)?\b|mill[oó]n(?:es)?\b))?(?:\s?(?:de\s)?(?P<usd2>d[oó]lares|dollars|usd)\b)?", re.I)
PALABRA = re.compile(r"(?<![\w-])(?:ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|(?:twen|thir|for|fif|six|seven|eigh|nine)ty|hundreds?|thousands?|millions?|billions?|dozens?|doubled|tripled|quadrupled|halved|twice|(?:by|in) half|(?:two|three|four|five|six|seven|eight|nine|ten|hundred)fold)(?![\w-])", re.I)
def sin_contacto(s):
    s = re.sub(r"\S+@\S+|(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|org|net|io|dev|me)(?:/\S*)?", " ", s)
    return re.sub(r"\+\d[\d ().-]{7,}\d|(?<![\d$])(?:1[ .-]?)?(?:\(\d{3}\) ?|\d{3}[ .-])\d{3}[ .-]?\d{4}(?!\d)", " ", s)
_U = "un uno una one/dos two/tres three/cuatro four/cinco five/seis six/siete seven/ocho eight/nueve nine/diez ten/eleven/doce twelve/trece thirteen/catorce fourteen/quince fifteen/dieciseis sixteen/diecisiete seventeen/dieciocho eighteen/diecinueve nineteen/veinte twenty/veintiun veintiuno veintiuna/veintidos/veintitres/veinticuatro/veinticinco/veintiseis/veintisiete/veintiocho/veintinueve"
NUMEROS = {w: n for n, g in enumerate(_U.split("/"), 1) for w in g.split()} | {w: 10 * n for n, g in enumerate("treinta thirty/cuarenta forty/cincuenta fifty/sesenta sixty/setenta seventy/ochenta eighty/noventa ninety".split("/"), 3) for w in g.split()}
CIENTOS = {"cien": 100, "ciento": 100} | {w + f: 100 * n for n, w in {2: "doscient", 3: "trescient", 4: "cuatrocient", 5: "quinient", 6: "seiscient", 7: "setecient", 8: "ochocient", 9: "novecient"}.items() for f in ("os", "as")}
def numeros_en_palabras(s):
    """'treinta y cinco' es 35 (no 30 ni 5), 'ciento veinte' 120 y 'two hundred' 200; 'dos-tres' son dos números. 'once' no se lee: en inglés es otra palabra."""
    s = s.lower().translate(str.maketrans("áéíóú", "aeiou")); out = {}; total = cur = fin = 0; tope = None
    def cierra(resto=""):
        n = total + cur
        if tope is None or n < 2: return
        u = re.match(r"\s+(?:de\s+)?(?:(dolares|dollars)|(por ciento|percent)|(veces|times))\b", resto)
        out[(float(n), "" if not u or u[3] else "$" if u[1] else "%")] = str(n)
        if u and u[3]: out[(float(n), "x")] = str(n)
    for m in re.finditer(r"[^\W\d_]+", s):
        w = m[0]; entre = s[fin:m.start()]; v = NUMEROS.get(w) or CIENTOS.get(w)
        mult = {"hundred": 100, "mil": 1000, "thousand": 1000, "million": 10 ** 6, "millon": 10 ** 6, "millones": 10 ** 6}.get(w)
        if not v and not mult: continue
        if re.search(r"\d\s*$" if mult else r"\bpor\s+$", s[max(0, m.start() - 9):m.start()]): continue  # "3 mil", "por ciento"
        une = tope is not None and (re.fullmatch(r"[ \t]+|-", entre) or tope == 10 and re.fullmatch(r"\s+y\s+", entre) or tope == 100 and re.fullmatch(r"\s+and\s+", entre))
        if not (une and (v and v < tope or w == "hundred" and 0 < cur < 20 or mult and mult > 100 and cur and (not total or mult < total))): cierra(s[fin:]); total = cur = 0
        if v: cur += v; tope = 100 if w in CIENTOS else 10 if v > 19 and v % 10 == 0 else 1
        elif w == "hundred": cur = max(cur, 1) * 100; tope = 100
        else: total += max(cur, 1) * mult; cur = 0; tope = mult
        fin = m.end()
    cierra(s[fin:])
    return out
def repartir(s):
    """'95 a 98%' es '95% a 98%' y '$10-20K' es '$10K-$20K'; de '8:00' queda '8'."""
    def f(m):
        usd = "$" if m[1] else ""
        return f"{usd}{m[2]}{m[5]} {m[3]} {usd}{m[4]}{m[5]}"
    s = re.sub(r"\b(\d\d?):[0-5]\d\b", r"\1", s)
    return re.sub(r"(?i)(?<![\w.,$])(\$\s?)?(\d[\d.,]*)\s?(-|–|to|a)\s?\$?(\d[\d.,]*)(\s?(?:%|k\b|mm?\b|mil\b|percent\b|por ciento\b|million\b|millones\b))", f, s)
H_ = r"(?:[01]?\d|2[0-3])"; AMPM = r"\s?[ap](?:\.\s?)?m\b\.?"
HORA = rf"(?i)(?<![\w.,$:/])(?P<h>{H_})(?::(?P<min>[0-5]\d)(?!\d)(?:{AMPM})?|{AMPM}|(?=\s?(?:-|–|—|to|a|until|hasta)\s?{H_}(?::[0-5]\d)?{AMPM}))"
def cifras(s, perfil=False):
    """{(valor, unidad): texto}. En el perfil, '2.000' y '2,5' se leen también a la manera española."""
    out = {}
    def hora(m): out[((int(m["h"]) % 12) * 60 + int(m["min"] or 0), "hora")] = m[0].strip(); return " "
    s = re.sub(HORA, hora, s)  # "9am-6pm" es un horario: no respalda "6 teammates"
    if perfil:  # "2000 huéspedes" en el perfil permite "2,000 guests"
        for y in re.findall(ANIO, s, re.I): out[(float(y), "")] = y
        out.update(numeros_en_palabras(s))  # "tres cajeros" permite "3 cashiers"
    s = re.sub(ANIO, " ", repartir(s), flags=re.I)
    for m in CIFRA.finditer(s):
        n = m["n"]; vals = {n.replace(",", "")}
        if perfil:  # a la española: punto de miles solo con 3 dígitos detrás ("2.000"), coma decimal solo con 1 o 2 ("12,5")
            if re.fullmatch(r"\d+,\d{1,2}", n) or m["pct"] and re.fullmatch(r"\d+,\d+", n): vals = {n.replace(",", ".")}
            elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", n): vals |= {n.replace(".", "").replace(",", ".")}
        mult = 1e3 if m["k"] or m["mil"] else 1e6 if m["m"] or m["millon"] else 1e9 if m["b"] or m["billon"] else 1
        uni = "$" if m["usd"] or m["usd2"] else "%" if m["pct"] else "x" if m["x"] else ""
        for v in vals:
            try: out[(round(float(v) * mult, 4), uni)] = m[0].strip()
            except ValueError: out.setdefault((n, uni), m[0].strip())
            else:
                if perfil and re.match(r"\s?(?:veces|times)\b", s[m.end():]): out[(round(float(v) * mult, 4), "x")] = m[0].strip()
                if perfil and not uni and mult == 1 and float(v) in range(24): out.setdefault((int(float(v)) % 12 * 60, "hora"), m[0].strip())  # "turno de 8 a 5" permite "8am to 5pm"
    return out
def en_palabras(s, perfil):
    return sorted({m[0].lower() for m in PALABRA.finditer(s) if not re.search(r"\d\s*$", s[:m.start()])} - {m[0].lower() for m in PALABRA.finditer(perfil)})
# </cifras>

ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--profile"); a = ap.parse_args()
t = open(a.file, encoding="utf-8").read(); fail = []
h = re.search(r"\*\*Headline:\*\*\s*(.+)", t); ab = re.search(r"\*\*About:\*\*\s*\n?(.*?)(?=\n\*\*|\Z)", t, re.S)
if not h: fail.append("falta '**Headline:**'")
elif len(h[1].strip()) > 220: fail.append(f"headline de {len(h[1].strip())} caracteres (máx. 220)")
if not ab: fail.append("falta '**About:**'")
elif len(ab[1].strip()) > 2600: fail.append(f"About de {len(ab[1].strip())} caracteres (máx. 2600)")
if re.search(r"\[[^\]]*\]|<[A-Za-z][^<>@\n]{0,60}>|_{3,}|\bTBD\b|\bXX\b", t): fail.append("quedan marcadores por completar")
if a.profile:
    perfil = open(a.profile, encoding="utf-8").read(); texto = sin_contacto(t); limpio = sin_contacto(perfil)
    years = sorted(set(re.findall(ANIO, texto, re.I)) - set(re.findall(r"\d{4}", limpio)))
    if years: print("WARN  años que no están en el perfil (si son cifras, confírmalas): " + ", ".join(years))
    conocidas = cifras(limpio, perfil=True); extra = sorted({x for k, x in cifras(texto).items() if k not in conocidas})
    if extra: fail.append("cifras que no están en el perfil (se compara también la unidad): " + ", ".join(extra))
    palabras = en_palabras(texto, perfil)
    if palabras: print("WARN  cifras escritas en palabras (no se comparan; confírmalas): " + ", ".join(palabras))
else: print("WARN  no se comparó ningún dato: usa --profile mi-perfil.md")
for x in fail: print("FAIL ", x)
print(f"{len(fail)} FAIL. Comparar texto no prueba que un dato sea verdad: confirma cada línea con la persona.")
sys.exit(1 if fail else 0)
