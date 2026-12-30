#!/usr/bin/env python3
"""Verifica un resume .docx o .pdf frente a las causas de mala lectura que documentan los ATS (ver references/checklist-ats.md).
Uso: python3 check_ats.py resume.docx [--profile mi-perfil.md] [--letter]
Sale con código 1 si hay algún FAIL.
Los controles de idioma y de perfil comparan texto: no garantizan que un dato sea verdad. Un dato falso en el perfil también pasa.
El perfil puede estar en español: los meses se entienden en los dos idiomas y un cargo traducido da WARN, no FAIL.
No calcula un "puntaje ATS": no existe uno universal. Sin red."""
import argparse, os, re, sys, unicodedata, zipfile
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from xml.etree import ElementTree as ET

MES = {m: i for i, g in enumerate(("jan january ene enero", "feb february febrero", "mar march marzo", "apr april abr abril", "may mayo", "jun june junio", "jul july julio", "aug august ago agosto", "sep sept september septiembre", "oct october octubre", "nov november noviembre", "dec december dic diciembre"), 1) for m in g.split()}
MESES = "|".join(sorted(MES, key=len, reverse=True))
FECHA = re.compile(rf"\b(?P<mes>{MESES})\b\.?,?\s+(?:de\s+|del\s+)?(?P<a1>(?:19|20)\d\d)\b|(?<![\d/])(?P<m2>0?[1-9]|1[0-2])/(?P<a2>(?:19|20)\d\d)\b|(?<![\d$.,/])(?P<a3>(?:19|20)\d\d)(?![\d%]|[.,]\d)|\b(?P<hoy>present|current|actualidad|actualmente|actual|presente|today|hoy|ahora|now|ongoing|en curso|vigente|la fecha)\b")
RANGO = re.compile(rf"(?:\b(?:{MESES})\b\.?\s+|(?<![\d/])\d\d?/)?(?<!\d)(?:19|20)\d\d\s*(?:-|–|—|\bto\b)\s*(?:(?:\b(?:{MESES})\b\.?\s+|\d\d?/)?(?:19|20)\d\d|present|current|today|now|ongoing)\W*$")
ENCABEZADOS = {"summary", "professional summary", "profile", "skills", "technical skills", "professional experience", "work experience", "experience", "earlier experience", "projects", "education", "certifications", "languages", "volunteer", "volunteer experience", "awards", "publications", "licenses"}
SSN = r"\b\d{3}([ -])\d{2}\1\d{4}\b|(?:\bssn\b|social security|seguro social|seguridad social)\D{0,25}\d{3}[ .-]?\d{2}[ .-]?\d{4}\b"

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

def fold(x): return re.sub(r"\s+", " ", "".join("'" if c in "’‘`" else c for c in unicodedata.normalize("NFKD", x) if not unicodedata.combining(c)).lower()).strip()
def contiene(term, donde): return bool(fold(term)) and re.search(r"(?<![a-z0-9])" + re.escape(fold(term)) + r"(?![a-z0-9])", donde) is not None
def nombre(x):
    """Nombre de empresa sin puntuación ni forma legal: 'Acme, Inc.' = 'Acme Inc' = 'Acme'; '&' = 'and'."""
    x = re.sub(r"\s+", " ", re.sub(r"[^\w ]", " ", re.sub(r"['.]", "", fold(x)).replace("&", " and "))).strip()
    x = re.sub(r"\b(?:(?:por )?cuenta propia|freelancer?|independent contractor|trabajadora? independiente|self employed)\b", "autonomo", x)
    return re.sub(r"(?<=\w) (?:inc|llc|corp|corporation|ltd|co)$", "", x)
def orden(b): return [nombre(re.sub(r"^[\s*#-]*(?:empresa|company|cargo|puesto|title|lugar)\W*:", "", x)) for x in re.split(r"[,|()\n\t–—·:]| - | at | en |\*\*|\. ", b)]
def trozos(b): return set(orden(b))
def fechas(s):
    """Fechas en orden: (año, mes), (año, None) o 'hoy'. Vale en español e inglés: ene 2018 = enero de 2018 = Jan 2018 = 01/2018."""
    out = []
    for m in FECHA.finditer(fold(s)):
        out.append("hoy" if m["hoy"] else (int(m["a1"]), MES[m["mes"]]) if m["a1"] else (int(m["a2"]), int(m["m2"])) if m["a2"] else (int(m["a3"]), None))
    return out
def periodo(s, desde=False):
    f = fechas(s)
    while f and f[0] == "hoy": f.pop(0)
    if desde and len(f) == 1 and re.search(r"\b(?:desde|since)\b", fold(s)): f.append("hoy")
    return tuple(f[:2]) if len(f) > 1 else None
def coincide(a, b): return a == b or (a != "hoy" and b != "hoy" and a[0] == b[0] and None in (a[1], b[1]))
def seccion(perfil, nombres):
    m = re.search(rf"(?mis)^(#+)[ \t]*(?:{nombres})[^\n]*\n(.*?)(?=^#{{1,2}}[ \t]|\Z)", perfil)
    return m[2] if m else ""
def empleos_perfil(perfil):
    """Cada empleo es un encabezado ### o una viñeta sin sangría, con sus líneas de abajo; también vale una línea en negrita o empezar por
    'Empresa:' o 'Cargo:'. Devuelve [(texto, [periodos], {trozos}, [periodos de la cabecera], [trozos en orden])]."""
    s = seccion(perfil, "experiencia|(?:professional |work )?experience|historial laboral")
    niveles = [len(x) for x in re.findall(r"(?m)^(#{3,})[ \t]", s)]
    etiqueta = re.search(r"(?mi)^[ \t]*[-*]?[ \t]*\**(empresa|company|cargo|puesto|title)\**:", s)
    ini = rf"^#{{{min(niveles)}}}[ \t]" if niveles else rf"(?i:^[ \t]*[-*]?[ \t]*\**(?={etiqueta[1]}\**:))" if etiqueta else r"^(?=\*\*\S)" if re.search(r"(?m)^\*\*\S", s) else r"^[-*][ \t]" if re.search(r"(?m)^[-*][ \t]", s) else r"^(?=\S)"
    bloques = re.split(r"(?m)" + ini, s)
    def cabeza(b):  # empresa y cargo se buscan antes de las viñetas de logros, salvo que las fechas estén en ellas
        h = re.split(r"\n\s*[-*•]\s", b)[0]
        if periodo(h, True): return h
        return h + "\n" + "\n".join(l for l in b[len(h):].splitlines() if periodo(l) or re.match(r"(?i)\W*(?:empresa|company|cargo|puesto|title|lugar|ciudad|fechas?|per[ií]odo|dates|inicio|fin)\b[^:\n]{0,15}:", l))
    out = []
    for b in bloques:
        c = cabeza(b); p = [x for x in map(periodo, b.splitlines()) if x] + [x for x in (periodo(l, True) for l in c.splitlines()) if x] or [x for x in [periodo(c, True) or periodo(b)] if x]
        if p: out.append((fold(c), p, trozos(c), [x for x in (periodo(l, True) for l in c.splitlines()) if x], [x for x in orden(c) if x]))
    return out
VINETAS = set()  # líneas con estilo de viñeta en el .docx: son logros, no la cabecera de un empleo
ST = r", [A-Z]{2}\b"
TITULO = r"(?i)\b(?:representative|manager|agent|associate|director|assistant|clerk|cashier|server|cook|chef|driver|engineer|developer|specialist|coordinator|supervisor|technician|nurse|teacher|lead|helper|cleaner|housekeeper|receptionist|analyst|accountant|bookkeeper|operator|carpenter|electrician|president|officer|consultant|intern|administrator|designer|worker|attendant|caregiver|tutor|instructor|recruiter|owner|founder|freelancer?)\b"
def es_frase(x): return len([w for w in re.findall(r"[^\W\d_]+", x) if w[0].islower() and w not in ("of", "and", "the", "at", "in", "for", "de", "del", "la", "y", "from", "to", "during", "between")]) > 1
def empleos_resume(lines, base=()):
    """Formato esperado: línea del cargo y debajo 'Empresa, Ciudad, ST | Mar 2021 - Present'. También lee las fechas junto al cargo,
    en su propia línea, o todo en una línea. Devuelve [(cargo, empresa y lugar, línea de las fechas)], las líneas que parecen un empleo
    y no pudo comparar, las viñetas o frases que terminan en un rango de fechas, y los índices de los empleos cuyo texto está completo en uno del perfil."""
    out, sueltas, rangos, iguales, usadas, ocupadas, dentro, proyecto = [], [], [], set(), set(), set(), False, False
    cab = lambda x: x.lower().rstrip(":") in ENCABEZADOS
    vineta = lambda x: x in VINETAS or x[:1] in "•▪◦●*-–"
    corta = lambda j: "" if not 0 <= j < len(lines) or j in ocupadas or cab(lines[j]) or vineta(lines[j]) or re.search(r"[.!?]$", lines[j]) else lines[j]
    cargo_ = lambda x: re.search(TITULO, x.split(",")[0]) is not None
    for i, l in enumerate(lines):
        if cab(l): k = l.lower().rstrip(":"); dentro = "experience" in k and "volunteer" not in k; proyecto = k == "projects"; continue
        m = RANGO.search(fold(l)) if dentro else None
        # Parece un empleo pero no se puede comparar: sin rango de fechas o dentro de Projects
        if not m and (dentro or proyecto) and len(l.split()) <= 14 and not re.search(r"[.!?]$", l) and (re.search(ST + r"(?:\s*\||$)|\||\b(?:19|20)\d\d$", l) or dentro and len(l.split()) <= 4 and all(w[0].isupper() for w in l.split()) and not re.match(r"\w+ed\b", l)): sueltas.append(l)
        if not m: continue
        corte = re.search(rf"(?i)[\s|,.(–—-]*(?:\b(?:from|between|in|during|since)\s+)?(?:\b(?:{MESES})\b\.?\s+|\d\d?/)?(?:19|20)\d\d\s*(?:-|–|—|\bto\b).*$", l)
        org = l[:corte.start()].strip(" |,") if corte else l
        if vineta(l) or len(l.split()) > 25 or es_frase(org) and not re.search(ST + r"|\|", l):
            rangos.append((l, vineta(l) and not es_frase(org))); continue
        prev = corta(i - 1); prev2 = corta(i - 2) if prev else ""; sig = corta(i + 1); ocupadas.add(i)
        # Sea cual sea el orden, si cada trozo del bloque está en el mismo empleo del perfil, con esas fechas, no hay nada que adivinar
        per = periodo(m[0]); hay = [x for x in (prev2, prev, org) if x]; igual = None
        for b in base:
            if any(coincide(per[0], p[0]) and coincide(per[1], p[1]) for p in b[1]):
                for grupo in (hay, [*hay, sig]):
                    t = set().union(*map(trozos, grupo)) - {""}
                    if t and t <= b[2] and set(b[4][:2]) <= t and not igual: igual = [*hay, sig] if trozos(sig) <= b[2] and not trozos(sig) & t else grupo
        if igual:
            t = [x.strip() for g in igual for x in re.split(r"[,|\t]| [-–—] | at ", g) if x.strip()]; c = next((x for x in t if cargo_(x)), t[0])
            if hay and not cargo_(c) and org and prev: c = prev
            iguales.add(len(out)); out.append((c, ", ".join(x for x in t if x != c), l)); usadas |= {*igual, l}; ocupadas |= {i - 1, i - 2} | ({i + 1} if sig in igual else set()); continue
        coma = lambda x: re.sub(r"\s*[|\t]\s*|\s(?:at|[–—-])\s", ", ", x)  # "Cargo | Empresa | Ciudad"
        org = coma(org)
        if not org and not prev2:  # fechas solas, con una sola línea arriba
            if re.search(ST, sig) and not re.search(ST, prev): out.append((prev, coma(sig), l)); usadas |= {prev, sig, l}; ocupadas.add(i + 1); continue
            if len(trozos(prev)) < 2: sueltas.append(f"{prev} {l}".strip()); usadas.add(prev); continue
            usadas.add(prev); org, prev = coma(prev), ""
        if org and not re.search(ST, org) and re.fullmatch(r"[^,|]+, [A-Z]{2}", sig): usadas.add(sig); ocupadas.add(i + 1); org += ", " + sig; sig = ""  # la ciudad va debajo
        p = [x.strip() for x in org.split(",")]
        if not org: cargo, org = (prev, prev2) if cargo_(prev) and not cargo_(prev2) or cargo_(prev) == cargo_(prev2) and re.search(ST, prev2) and not re.search(ST, prev) else (prev2, prev)
        elif not re.search(ST, org) and re.search(ST + "$", sig) and (cargo_(org) or not prev): cargo, org = org, sig
        elif len(p) > 1 and cargo_(p[0]) and not cargo_(prev) and not (prev and re.fullmatch("[A-Z]{2}", p[-1]) and len(p) < 4) and not re.fullmatch("[A-Z]{2}", p[1]): cargo, org = p[0], ", ".join(p[1:])
        elif not prev and len(p) > 3 and re.fullmatch("[A-Z]{2}", p[3]) and nombre("x " + p[1]) != "x": cargo, org = p[0], ", ".join(p[1:])
        elif not prev and len(p) == 2 and not re.fullmatch("[A-Z]{2}", p[1]): cargo, org = p[::-1] if cargo_(p[1]) and not cargo_(p[0]) else p
        elif prev and not cargo_(prev) and (cargo_(org) or not re.search(ST, org) and re.search(ST + "$", prev)): cargo, org = org, prev
        else: cargo = prev
        out.append((cargo, org, l)); usadas |= {cargo, org, l}
    return out, [l for l in sueltas if l not in usadas], rangos, iguales

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
results = []
def check(ok, label, level="FAIL", detail=""):
    results.append(("PASS" if ok else level, label + (f": {detail}" if detail and not ok else "")))

def read_docx(path):
    z = zipfile.ZipFile(path)
    names = z.namelist()
    root = ET.fromstring(z.read("word/document.xml"))
    tags = [e.tag for e in root.iter()]
    check(W + "tbl" not in tags, "Sin tablas")
    check(W + "txbxContent" not in tags, "Sin cuadros de texto")
    check(not any(n.startswith("word/media/") for n in names) and W + "drawing" not in tags and W + "pict" not in tags, "Sin imágenes, fotos ni gráficos")
    cols = [int(c.get(W + "num", "1")) for c in root.iter(W + "cols")]
    check(all(c <= 1 for c in cols), "Una sola columna")
    hf = []
    for n in names:
        if re.match(r"word/(header|footer)\d*\.xml", n):
            hf += [t.text for t in ET.fromstring(z.read(n)).iter(W + "t") if t.text and t.text.strip()]
    check(not hf, "Nada en encabezado ni pie de página")
    parts = [root] + ([ET.fromstring(z.read("word/styles.xml"))] if "word/styles.xml" in names else [])
    def tapado(x):
        val = x.get(W + "val", "").lower()
        if x.tag == W + "vanish": return val not in ("0", "false", "off")
        if x.tag != W + "color": return False
        if x.get(W + "themeColor") in ("background1", "light1") and not x.get(W + "themeShade"): return True
        return re.fullmatch(r"(?:f[0-9a-f]){3}", val) is not None
    hidden = any(tapado(x) for r in parts for x in r.iter())
    check(not hidden, "Sin texto oculto o blanco")
    small = [int(x.get(W + "val")) / 2 for r in parts for x in r.iter(W + "sz") if int(x.get(W + "val", "22")) < 18]
    check(not small, "Ningún texto menor de 9 pt")
    paras = ["".join((t.text or "") if t.tag == W + "t" else " " for t in p.iter() if t.tag in (W + "t", W + "tab", W + "br")) for p in root.iter(W + "p")]
    for p, x in zip(root.iter(W + "p"), paras):
        if p.find(f"{W}pPr/{W}numPr") is not None or any(re.match("list(?:bullet|number)", s.get(W + "val", "").lower()) for s in p.iter(W + "pStyle")): VINETAS.add(x.strip())
    return "\n".join(paras)

def read_pdf(path):
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.exit("Para revisar PDF hace falta pypdf. Revisa el .docx o instala pypdf.")
    r = PdfReader(path)
    imgs = 0
    for pg in r.pages:
        xo = pg.get("/Resources", {}).get("/XObject", {})
        imgs += sum(1 for o in xo.values() if o.get_object().get("/Subtype") == "/Image")
    check(imgs == 0, "Sin imágenes, fotos ni gráficos")
    check(len(r.pages) <= 2, "2 páginas o menos", "WARN", f"{len(r.pages)} páginas")
    check(False, "PDF: tablas, columnas y texto oculto no se comprueban", "WARN", "lee el texto extraído y busca palabras que no se ven en la página")
    return "\n".join(pg.extract_text() or "" for pg in r.pages)

PARENTESIS = set("formerly acquired assigned contract contractor temp temporary now the through via agency part full time remote client and for seasonal of to in by at on".split())
def comparar(lines, top, text, prof, fprof, trabajos, sueltas, rangos, iguales, carta):
    """Solo compara texto. Si el perfil está en español, lo que se traduce (cargo, títulos) da WARN; empresa, fechas, contacto y cifras dan FAIL."""
    correos = lambda s: {x.lower().rstrip(".") for x in re.findall(r"[\w.+-]+@[\w-]+(?:\.\w+)+", s)}
    tels = lambda s: {re.sub(r"\D", "", x)[-10:] for x in re.findall(r"(?<![\d$])(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}(?!\d)", s)}
    red = lambda s: {x.lower() for x in re.findall(r"(?i)linkedin\.com/in/([\w%-]+)", s)}
    ajenos = sorted((correos(top) - correos(prof)) | (tels(top) - tels(prof)) | (red(text) - red(prof) if red(prof) else set()))
    check(not ajenos, "Email, teléfono y LinkedIn iguales a los del perfil", detail=", ".join(ajenos))

    sin_mes = []  # el resume da un mes y el perfil solo el año
    # Empleos: empresa y fechas deben salir del mismo empleo del perfil
    # Una viñeta o frase con rango de fechas solo pasa en silencio si ese rango es de un logro del perfil, no de un empleo
    de_empleo = [p for b in empleos_perfil(prof) for p in b[3]]; sin_estudios = re.sub(r"(?mis)^#+[ \t]*(?:educaci[oó]n|education|formaci[oó]n|estudios|certifica)[^\n]*\n.*?(?=^#{1,2}[ \t]|\Z)", "", prof)
    logros = [p for l in sin_estudios.splitlines() if (p := periodo(l, True)) and p not in de_empleo]
    for l, breve in rangos:
        per = periodo(RANGO.search(fold(l))[0]); org = re.split(r"\d", l)[0]
        empresa = breve and not any(contiene(x, fprof) for x in [re.sub(rf"(?i)[\s,(–—-]*(?:\b(?:{MESES})\b\.?\s*)?$", "", org)]) and not re.search(r"\b[a-z]{4,}", org)
        if empresa or not any(coincide(per[0], p[0]) and coincide(per[1], p[1]) for p in logros): sueltas.append(l)
    if not carta: check(not sueltas, "Empleos del resume con fechas que se puedan comparar", "WARN", " | ".join(sueltas) + " (no se compararon; escribe 'Empresa, Ciudad, ST | Mar 2021 - Present' en la sección de experiencia)")
    if not carta and trabajos:
        base = empleos_perfil(prof); mal, cargos, lugares, trozo = [], [], [], []
        check(bool(base), "Empleos comparables con el perfil", "WARN", "no pude leer empleos con fechas en '## Experiencia'; no se compararon (formato: '- Cargo, Empresa, Ciudad, ST. Mar 2021 - Present')")
        for j, (cargo, org, linea) in enumerate(trabajos if base else []):
            partes = [x.strip() for x in org.split(",") if x.strip()]; per = periodo(RANGO.search(fold(linea))[0])
            emp = nombre(re.sub(r"\(.*?\)", " ", partes[0])) if partes else ""  # "Randstad (assigned to DHL)" se busca como Randstad
            suyos = [b for b in base if emp and re.search(rf"\b{re.escape(emp)}\b", nombre(b[0]))]
            if j in iguales:
                if not any(per == p for b in base for p in b[1]): sin_mes.append(linea)
                continue
            # La empresa está en el bloque, en otra posición, y las fechas son las suyas: lo que no coincide es el cargo
            if not suyos and any(coincide(per[0], p[0]) and coincide(per[1], p[1]) and len(b[4]) > 1 and not re.search(TITULO, b[4][1]) and not re.fullmatch("[a-z]{2}", (b[4] + ["", ""])[2]) and b[4][1] in trozos(f"{cargo}, {org}") for b in base for p in b[1]): cargos.append(linea); continue
            if not suyos: mal.append(f"'{partes[0] if partes else linea}' no es la empresa de ningún empleo que pude leer en el perfil"); continue
            exactos = [b for b in suyos if any(coincide(per[0], p[0]) and coincide(per[1], p[1]) for p in b[1])]
            if not exactos: mal.append(f"{linea}: esas fechas no son las de ese empleo en el perfil"); continue
            if not any(per == p for b in exactos for p in b[1]): sin_mes.append(linea)
            if not cargo or not any(all(contiene(x, b[0]) for x in cargo.split(",") if x.strip()) for b in exactos): cargos.append(cargo or f"{linea} (sin cargo)")
            if not any(emp in b[2] for b in exactos) or partes[0] in partes[1:] or any(not contiene(x, fprof) for y in re.findall(r"\((.*?)\)", partes[0]) for x in re.findall(r"[\w&-]{2,}", y) if x.lower() not in PARENTESIS): trozo.append(partes[0])
            if len(partes) == 2 and re.fullmatch("[A-Z]{2}", partes[1]): lugares.append(f"{org} (¿falta la empresa?)")
            lugares += [x for x in partes[1:] if not any(contiene(x, b[0]) for b in exactos)]
        check(not mal, "Empresa y fechas de cada empleo corresponden al mismo empleo del perfil", detail=" | ".join(mal) + " (si es correcto, revisa que el perfil diga '- Cargo, Empresa, Ciudad, ST. Mar 2021 - Present')")
        check(not trozo, "Nombre de cada empresa completo, como en el perfil", "WARN", ", ".join(trozo))
        check(not cargos, "Cargo de cada empleo escrito igual en el perfil", "WARN", ", ".join(cargos) + " (puede ser una traducción: confirma que sea el cargo real)")
        check(not lugares, "Lugar de cada empleo escrito igual en el perfil", "WARN", ", ".join(lugares))
    elif not carta:
        check(False, "Empleos comparables con el perfil", "WARN", "no encontré en el resume líneas 'Empresa, Ciudad, ST | Mar 2021 - Present'; no se compararon")

    # Fechas y cifras. En una carta no salen del perfil la fecha, la dirección (solo se omiten antes del saludo) ni el número de vacante
    if carta:
        ls = text.splitlines(); fin = next((i for i, l in enumerate(ls) if re.match(r"(?i)\s*(?:dear|hello|hi|to whom|good (?:morning|afternoon))\b", l)), 0)
        unidad = r"(?!\d|[.,]\d|\s?(?:%|percent|[kmbx]\b|mm\b|thousand|million|billion))"
        ls[:fin] = [l if RANGO.search(fold(l)) or es_frase(sin_contacto(l)) else re.sub(rf"(?i)\b(?:{MESES})\b\.?,? (?:19|20)\d\d\b|(?<![\d$.,])(?<!\$ )\d+(?:st|nd|rd|th)?\b" + unidad, " ", l) for l in ls[:fin]]
        text = "\n".join(ls)
        vacante = r"(?:job|position|requisition|req|posting|vacancy|opening|application|announcement|reference|ref)\b\.?"
        text = re.sub(rf"(?i)\b(?:{vacante}(?: (?:requisition|req|ref)\b\.?)?\s?(?:(?:id|number|code|no\.)\s?[:#]?|#)|(?:requisition|req|ref)\b\.?:?)\s?#?(?=[a-z-]{{0,12}}\d)[a-z\d][a-z\d-]{{2,30}}(?![\w%]|[.,]\d|\s?%)", " ", text)
    cuerpo = sin_contacto(text)
    cuerpo = re.sub(rf"(?i)\b(?:{MESES})\b \d{{1,2}}, (?:19|20)\d\d", " ", cuerpo)  # fecha de la carta
    con_mes = re.compile(rf"(?i)\b(?:{MESES})\b\.?,?\s+(?:de\s+|del\s+)?(?:19|20)\d\d\b|(?<![\d/])(?:0?[1-9]|1[0-2])/(?:19|20)\d\d\b")
    del_perfil = [f for f in fechas(prof) if f != "hoy"]
    otras = [m[0] for l in cuerpo.splitlines() if l.strip() not in {x[2] for x in trabajos} for m in con_mes.finditer(l)]
    otras = sorted({f for f in otras if not any(coincide(fechas(f)[0], p) for p in del_perfil)})
    check(not otras, "Cada fecha con mes aparece en el perfil", detail=", ".join(otras))
    sin_mes += [f for f in [m[0] for l in cuerpo.splitlines() if l.strip() not in {x[2] for x in trabajos} for m in con_mes.finditer(l)] if f not in otras and fechas(f)[0] not in del_perfil]
    check(not sin_mes, "Mes de cada fecha escrito en el perfil", "WARN", " | ".join(sin_mes) + " (el perfil o el resume solo da el año: confírmalo)")
    sin_fechas = lambda s: con_mes.sub(" ", s)
    cuerpo = re.sub(SSN, " ", sin_fechas(cuerpo), flags=re.I); limpio = sin_fechas(sin_contacto(prof))
    years = sorted(set(re.findall(ANIO, cuerpo, re.I)) - {str(f[0]) for f in del_perfil} - set(re.findall(r"\d{4}", limpio)))
    check(not years, "Cada año aparece en el perfil (si es una cifra, confírmala)", "WARN", ", ".join(years))
    conocidas = cifras(limpio, perfil=True)
    faltan = sorted({t for k, t in cifras(cuerpo).items() if k not in conocidas and t not in tels(prof)})
    check(not faltan, "Cada cifra aparece en el perfil con la misma unidad", detail=", ".join(faltan))
    palabras = en_palabras(cuerpo, prof)
    check(not palabras, "Cifras escritas en palabras (no se comparan; confírmalas)", "WARN", ", ".join(palabras))

    if not carta:
        ingles = seccion(prof, r"skills \(english\)"); fing = fold(ingles)
        check(bool(ingles.strip()), "Habilidades comparables con el perfil", "WARN", "falta la sección '## Skills (English)'; no se compararon")
        faltan, nivel, titulos, idiomas, sec = [], [], [], [], ""
        frases = [fold(x) for x in re.split(r"\n|;|\.\s+(?=[A-ZÁÉÍÓÚÑ])", prof)]
        traduccion = {"english": "ingles", "spanish": "espanol", "french": "frances", "portuguese": "portugues", "german": "aleman", "italian": "italiano"}
        for l in lines:
            k = l.lower().rstrip(":")
            if k in ENCABEZADOS: sec = k; continue
            if sec in ("skills", "technical skills", "languages") and ingles.strip():
                for x in re.split(r"[,;|](?![^()]*\))", re.sub(r"^[^:]{1,30}:", "", l)):
                    x = x.strip(" ."); solo = re.sub(r"\(.*?\)", "", x).strip()
                    if not solo: continue
                    if not contiene(solo, fing):
                        if sec != "languages": faltan.append(solo)
                        elif not contiene(solo, fprof) and not contiene(traduccion.get(fold(solo), ""), fprof): idiomas.append(solo)
                        continue
                    suyo = re.search(r"(?<![a-z0-9])" + re.escape(fold(solo)) + r"\s*(\([^)]*\))?", fing)[1] or ""
                    dice = " ".join(re.findall(r"\(.*?\)", x))
                    if (dice and fold(dice) != suyo) or (not dice and re.search(r"basic|learn|beginner|aprend|b[aá]sic", suyo)): nivel.append(f"{x} (en el perfil: {suyo or 'sin nivel'})")
            elif sec in ("education", "certifications", "licenses"):
                partes = [x.strip() for x in re.split(r"[,;|](?![^()]*\))| - ", l) if x.strip()]; malas = [x for x in partes if not contiene(x, fprof)]
                titulos += malas
                if not malas:  # el año debe estar en la misma frase del perfil que el título
                    suyas = [x for x in frases if contiene(partes[0], x)]
                    titulos += [f"{y} en '{partes[0]}'" for y in re.findall(r"\b(?:19|20)\d\d\b", l) if suyas and not any(y in x for x in suyas)]
        check(not faltan, "Cada habilidad listada está en '## Skills (English)' del perfil", detail=", ".join(faltan))
        check(not idiomas, "Cada idioma está en el perfil", "WARN", ", ".join(idiomas))
        check(not nivel, "Nivel de cada habilidad igual al del perfil", "WARN", ", ".join(nivel))
        check(not titulos, "Educación y certificaciones escritas igual en el perfil", "WARN", ", ".join(titulos) + " (puede ser una traducción: confirma que sea real)")
    vistos = {x for t in trabajos for x in t[:1] + t[2:]}
    terms = {m[0] for l in lines if l not in vistos for m in re.finditer(r"(?<=[a-z,] )(?:[A-ZÁÉÍÓÚÑ][\w+#.]*[\w+#])", l)}
    unknown = sorted(t for t in terms if not contiene(t, fprof) and t.lower() not in MES and t not in ("English", "Spanish", "Present", "Hiring", "Manager", "Experience"))
    check(not unknown, "Nombres y herramientas en el texto que no están en el perfil (confírmalos)", "WARN", ", ".join(unknown))

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file"); ap.add_argument("--profile"); ap.add_argument("--letter", action="store_true", help="revisar una cover letter")
    a = ap.parse_args()
    ext = os.path.splitext(a.file)[1].lower()
    check(ext in (".docx", ".pdf"), "Formato .docx o .pdf", detail=ext)
    if ext not in (".docx", ".pdf"): return report("")
    check(os.path.getsize(a.file) <= 2.5 * 1024 * 1024, "Menos de 2.5 MB (límite de lectura de Greenhouse)")
    try:
        text = read_docx(a.file) if ext == ".docx" else read_pdf(a.file)
    except SystemExit:
        raise
    except Exception as e:
        check(False, "El archivo se puede abrir y leer", detail=f"dañado o no válido ({type(e).__name__}); suele ser un carácter raro copiado de un PDF")
        return report("")
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    check(len(text.split()) >= (100 if a.letter else 150), "Texto seleccionable y extraíble", detail=f"{len(text.split())} palabras")
    top = "\n".join(lines[:6])
    check(re.search(r"[\w.+-]+@[\w-]+\.\w+", top) is not None, "Email en las primeras líneas del cuerpo")
    check(re.search(r"(\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}", top) is not None, "Teléfono en las primeras líneas del cuerpo")
    check(not re.search(r"(?m)^(?:[A-Za-z] ){4,}[A-Za-z]$", text), "Sin letras espaciadas")
    check(not re.search(r"\[[^\]]*\]|\{[^}]*\}|<[a-z][^<>@\n]{0,60}>|_{3,}|\bXX+\b|\bTBD\b|lorem ipsum", text, re.I), "Sin marcadores pendientes")
    prof = open(a.profile, encoding="utf-8").read() if a.profile else ""
    fprof = fold(prof); (trabajos, sueltas, rangos, iguales) = empleos_resume(lines, empleos_perfil(prof))
    # Español. Una empresa o un título pueden llamarse en español: ahí es WARN si el nombre está en el perfil (o no hay perfil con qué comparar).
    strong = r"(?<![\w-])(representante|gerente|gerencia|ventas|atenci[oó]n|clientes?|encargad[oa]|asistente|responsable|experiencia|habilidades|educaci[oó]n|enero|febrero|marzo|abril|junio|agosto|septiembre|octubre|noviembre|diciembre|actualidad|desde|hasta|logros|equipo|gesti[oó]n|apoyo|manejo|licenciatura|ingenier[oa]|ingeniería|jef[ea]|coordinadora?|vendedora?|cajer[oa]|meser[oa]|cociner[oa]|emplead[oa]|limpieza|idiomas|atendí|resolví|capacité|escribí|lideré|logré|trabajé|vendí|ayudé|organicé|supervisé|manejé)(?![\w-])|(?<![\w-])(mayo|julio) (de )?(19|20)\d\d"
    enlace = r"(?<![\w-])(de|del|en|el|la|los|las|una|un|y|con|por|para|que|su|sus|al)(?![\w-])"
    def espanol(l): return re.search(strong, l, re.I) or len(set(re.findall(enlace, l))) > 1 or re.search(r"(?<![\w-])(para|los|las|una)(?![\w-])", l)
    empresas = [org.split(",")[0].strip() for _, org, _ in trabajos if not prof or contiene(org.split(",")[0], fprof)]
    titulos_empleo = {c for c, _, _ in trabajos}; lineas_org = {l for _, _, l in trabajos}; spanish, propios, sec = [], [], ""
    for l in lines:
        k = l.lower().rstrip(":")
        if k in ENCABEZADOS: sec = k; continue
        if not espanol(l): continue
        resto = l
        for e in empresas: resto = re.sub(re.escape(e), " ", resto, flags=re.I)
        if sec in ("education", "certifications", "licenses", "awards", "volunteer", "publications") and l not in lineas_org:
            for x in re.split(r"[,;|()]| - ", l):
                if x.strip() and (not prof or contiene(x, fprof)): resto = resto.replace(x, " ")
        if l not in titulos_empleo:  # nombres propios que están en el perfil, menos los cargos: "Encargado de Tienda" sí es un error
            for x in re.findall(r"[A-ZÁÉÍÓÚÑ]\w+(?:\s+(?:(?:de|del|la|las|los|el|en|y)\s+)*[A-ZÁÉÍÓÚÑ]\w+)+", l):
                if contiene(x, fprof) and not re.search(strong, x, re.I): resto = resto.replace(x, " ")
        (spanish if espanol(resto) else propios).append(l)
    check(not spanish, "Sin líneas en español (lista de palabras; revisa también a ojo)", detail=" | ".join(spanish[:5]))
    check(not propios, "Nombres propios en español (confirma que sean el nombre oficial)", "WARN", " | ".join(propios[:5]))
    accented = [l for l in lines if re.search(r"\b[a-z]*[áéíóúñ¿¡][a-z]*\b", l)]
    check(not accented, "Palabras con acentos (confirma que sean nombres propios)", "WARN", " | ".join(accented[:5]))
    check(not re.search(SSN + r"|date of birth|\bDOB\b|\bborn\b[^.\n]{0,20}(?:19|20)\d\d|\bmarital status\b|\bmarried\b(?! (?:couples?|clients?|customers?|parents?|people|women|men|students?|filers?|filing|taxpayers?|individuals?|(?:and|or) single))|\bsingle,? (?:(?:with|without|and) )?(?:no )?(?:children|kids)\b|nationality:", text, re.I), "Sin SSN, fecha de nacimiento, estado civil ni nacionalidad")
    if not a.letter:
        low = [l.lower().rstrip(":") for l in lines]
        for label, names in (("Experience", ("professional experience", "work experience", "experience")), ("Education", ("education",)), ("Skills", ("skills", "technical skills"))):
            check(any(x in low for x in names), f"Encabezado estándar '{label}'")
        check(not re.search(r"\b(0?[1-9]|1[0-2])/(19|20)\d\d\b", text) or not re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (19|20)\d\d", text), "Fechas en un solo formato", "WARN")
        check(len(text.split()) <= 1100, "Largo razonable (máximo 2 páginas)", "WARN", f"{len(text.split())} palabras")
    check(bool(prof.strip()), "Datos comparados con el perfil", "WARN", "no se comparó ningún dato; usa --profile mi-perfil.md")
    if prof.strip(): comparar(lines, top, text, prof, fprof, trabajos, sueltas, rangos, iguales, a.letter)
    if a.letter:
        start = next((i for i, l in enumerate(lines) if l.startswith("Dear")), -1)
        end = next((i for i, l in enumerate(lines) if l.rstrip(",") in ("Sincerely", "Best regards", "Regards")), len(lines))
        n = len(" ".join(lines[start + 1:end]).split())
        check(250 <= n <= 350, "Cover letter de 250 a 350 palabras", detail=f"{n} palabras")
    report(text)

def report(text):
    print("=== TEXTO EXTRAÍDO ===\n" + text + "\n=== VERIFICACIÓN ===")
    for r, label in results: print(f"{r}  {label}")
    fails = sum(r == "FAIL" for r, _ in results)
    print(f"\n{fails} FAIL, {sum(r == 'WARN' for r, _ in results)} WARN. Esto comprueba formato y coherencia; no garantiza pasar ningún filtro.")
    print("Comparar texto no prueba que un dato sea verdad: un dato falso en el perfil, o una cifra real usada para otra cosa, también pasa. Confirma cada línea con la persona.")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
