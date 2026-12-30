#!/usr/bin/env python3
"""Recoge vacantes desde fuentes públicas, comprueba que sigan publicadas y las ordena según el perfil.
Solo biblioteca estándar. Solo lee APIs públicas documentadas: nunca LinkedIn ni Indeed (sus términos prohíben la extracción automática).

Uso:
  python3 recoger_vacantes.py --titulos "customer support,support specialist" --lugar "remote,tampa" \\
      --perfil mi-perfil.md --empresas empresas.txt --remotive -o ofertas.csv
  Remotive y USAJOBS se consultan una vez por cada título.
  --urls                 solo imprime las direcciones a consultar (si aquí no hay internet)
  --desde-archivos *.json  procesa esas respuestas guardadas (nombre: fuente__empresa.json)
empresas.txt: una por línea: 'greenhouse:token', 'lever:slug', 'ashby:nombre', 'smartrecruiters:id' o el enlace de un aviso o página de empleo de esos sistemas.
USAJOBS (--usajobs): necesita clave gratuita en las variables USAJOBS_API_KEY y USAJOBS_EMAIL (https://developer.usajobs.gov).
"""
import argparse, csv, datetime as dt, html, ipaddress, json, os, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

UA = {"User-Agent": "JobGPT-skills/2.0 (personal job search)", "Accept": "application/json"}
API = {"greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
       "lever": "https://api.lever.co/v0/postings/{}?mode=json",
       "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true",
       "smartrecruiters": "https://api.smartrecruiters.com/v1/companies/{}/postings?limit=100",
       "remotive": "https://remotive.com/api/remote-jobs?search={}"}
DOMINIOS = [("greenhouse", r"(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board\?for=)?([\w.-]+)"), ("greenhouse", r"boards-api\.greenhouse\.io/v1/boards/([\w.-]+)"),
            ("lever", r"jobs\.lever\.co/([\w.-]+)"), ("ashby", r"jobs\.ashbyhq\.com/([\w.%-]+)"), ("smartrecruiters", r"(?:jobs|careers)\.smartrecruiters\.com/([\w.-]+)")]
# Lista orientativa, no completa: lo que no reconoce se queda en los resultados para que la persona lo mire
PAIS = r"\b(?:india|philippines|europe|emea|apac|latam|latin america|south america|central america|asia|africa|middle east|united kingdom|uk|england|scotland|wales|ireland|canada|british columbia|quebec|mexico|méxico|costa rica|guatemala|honduras|el salvador|nicaragua|panama|panamá|cuba|dominican republic|república dominicana|colombia|venezuela|ecuador|peru|perú|bolivia|chile|argentina|uruguay|paraguay|brazil|brasil|germany|france|spain|españa|portugal|italy|netherlands|belgium|switzerland|austria|poland|czechia|czech republic|hungary|romania|bulgaria|serbia|croatia|greece|ukraine|russia|turkey|sweden|norway|denmark|finland|estonia|latvia|lithuania|israel|egypt|morocco|nigeria|kenya|ghana|south africa|united arab emirates|uae|saudi arabia|qatar|pakistan|bangladesh|sri lanka|nepal|china|hong kong|taiwan|japan|south korea|korea|singapore|malaysia|indonesia|thailand|vietnam|australia|new zealand|luxembourg|jamaica|eu|european union)\b"
CIUDAD = r"\b(?:london|toronto|ontario|vancouver|montr[eé]al|calgary|berlin|munich|paris|madrid|barcelona|dublin|milan|amsterdam|lisbon|warsaw|bogot[aá]|medell[ií]n|lima|buenos aires|s[aã]o paulo|santiago|guadalajara|monterrey|tijuana|manila|bengaluru|bangalore|hyderabad|mumbai|delhi|sydney|melbourne|tokyo)\b"
ESTADOS = "alabama|alaska|arizona|arkansas|(?<!baja )california|colorado|connecticut|delaware|florida|georgia|hawaii|idaho|illinois|indiana|iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|nebraska|nevada|new hampshire|new jersey|new mexico|new york|north carolina|north dakota|ohio|oklahoma|oregon|pennsylvania|puerto rico|rhode island|south carolina|south dakota|tennessee|texas|utah|vermont|virginia|washington|west virginia|wisconsin|wyoming"
EEUU = rf"\b(?:united states|estados unidos|usa|us|u\.s\.a|u\.s|{ESTADOS})(?!\w)"
CIUDAD_EEUU = r"\b(?:nyc|san francisco|los angeles|san diego|san jose, ca|seattle|boston|chicago|austin|dallas|houston|denver|atlanta|miami|tampa|orlando|phoenix|philadelphia)\b"
SIGLAS = "(?:" + "|".join("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA PR RI SC SD TN TX UT VT VA WA WV WI WY".split()) + r")\b"  # los 50 estados, DC y Puerto Rico
# Lugares que también existen en EE.UU.: "Ontario, CA", "Paris, TX". No si la sigla es la del otro país: "Berlin, DE", "Toronto, CA"
TOCAYOS = rf"(?!(?i:berlin),? DE\b|(?i:toronto|vancouver|montr[eé]al|calgary),? CA\b|(?i:bogot[aá]),? CO\b|(?i:delhi),? (?:IN|DE)\b)\b(?i:(?<!new )delhi|london|ontario|vancouver|toronto|calgary|paris|berlin|madrid|dublin|milan|melbourne|manila|lima|bogota|peru|mexico|panama|cuba|poland|jamaica|england|ireland|norway|sweden|denmark)(?i: city)?,?\s+{SIGLAS}(?!,?\s*(?i:{PAIS}))"
def fuera(ub):
    if re.search(r"\(país: ", ub): return True
    ub = re.sub(r"(?i)\b(?:not|non|outside|excluding|except|fuera de)\b[\s-]*(?:the\s+)?(?:united states|usa|us|u\.s\.a?\.?|ee\.? ?uu\.?)(?!\w)|\b(?:contact|about|join) us\b", " ", ub)
    # "Philippines (US hours)" habla del horario, no del lugar; solo si antes ya se nombró otro país
    if m := re.search(rf"{PAIS}|{CIUDAD}", ub, re.I):
        ub = ub[:m.end()] + re.sub(r"(?i)(?<!\bor )\b(?:usa?|u\.s\.)[\s-]*(?:\w+[\s-]){0,2}?(?:hours?|time ?zones?|time|company|clients?|customers?|shift)\b", " ", ub[m.end():])
    if re.search(EEUU, ub, re.I) or re.search(CIUDAD_EEUU, ub, re.I) or re.search(TOCAYOS, ub): return False
    for m in re.finditer(r",\s*" + SIGLAS, ub):  # "Tampa, FL" es EE.UU.; "India, IN", "Toronto, ON, CA" y "Perth, WA, Australia" no
        if not re.search(rf"(?:(?i:{PAIS}|{CIUDAD})|\b(?:ON|QC|BC|AB|MB|NS|SK|NB))\s*$", ub[:m.start()]) and not re.match(rf"[\s,(-]*(?i:{PAIS})", ub[m.end():]): return False
    return bool(re.search(PAIS, ub, re.I) or re.search(CIUDAD, ub, re.I))
def pais(codigo):
    """SmartRecruiters da el código de país; solo EE.UU. y sus territorios se conservan."""
    c = (codigo or "").strip().upper()
    return "US" if c in ("US", "USA", "PR", "GU", "VI") else f"(país: {c})" if c else ""

def fuente(linea):
    linea = linea.strip()
    if not linea or linea.startswith("#"): return None
    m = re.fullmatch(r"(greenhouse|lever|ashby|smartrecruiters):([\w.%-]+)", linea)
    if m: return m[1], m[2]
    if re.search(r"linkedin\.com|indeed\.com", linea, re.I):
        print(f"OMITIDA (LinkedIn/Indeed no permiten extracción automática): {linea}", file=sys.stderr); return None
    for ats, pat in DOMINIOS:
        m = re.search(pat, linea)
        if m and m[1] not in ("v1", "embed"): return ats, m[1]
    print(f"OMITIDA (no reconozco el sistema; revísala a mano): {linea}", file=sys.stderr); return None

def limpio(x):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(str(x or ""))))).strip()

def fecha(x):
    if isinstance(x, (int, float)): return dt.datetime.fromtimestamp(x / 1000, dt.timezone.utc).date().isoformat()
    return str(x or "")[:10]

def leer(ats, emp, d):
    """Normaliza la respuesta de cada API."""
    if ats == "greenhouse":
        return [dict(empresa=j.get("company_name") or emp, puesto=j["title"], ubicacion=(j.get("location") or {}).get("name", ""), url=j["absolute_url"], texto=limpio(j.get("content")), publicada=fecha(j.get("first_published") or j.get("updated_at")), sueldo="") for j in d["jobs"]]
    if ats == "lever":
        return [dict(empresa=emp, puesto=j["text"], ubicacion=" ".join(filter(None, [(j.get("categories") or {}).get("location"), j.get("workplaceType")])), url=j["hostedUrl"], texto=limpio(j.get("descriptionPlain", "") + " " + " ".join(l.get("content", "") for l in j.get("lists", []))), publicada=fecha(j.get("createdAt")), sueldo=limpio(j.get("salaryDescriptionPlain"))[:80]) for j in d]
    if ats == "ashby":
        return [dict(empresa=emp, puesto=j["title"], ubicacion=" ".join(filter(None, [j.get("location"), "remote" if j.get("isRemote") else ""])), url=j["jobUrl"], texto=limpio(j.get("descriptionPlain") or j.get("descriptionHtml")), publicada=fecha(j.get("publishedAt")), sueldo=(j.get("compensation") or {}).get("compensationTierSummary") or "") for j in d["jobs"] if j.get("isListed", True)]
    if ats == "smartrecruiters":
        return [dict(empresa=(j.get("company") or {}).get("name", emp), puesto=j["name"], ubicacion=" ".join(filter(None, [(j.get("location") or {}).get("city"), (j.get("location") or {}).get("region"), pais((j.get("location") or {}).get("country")), "remote" if (j.get("location") or {}).get("remote") else ""])), url=f"https://jobs.smartrecruiters.com/{emp}/{j['id']}", texto="", publicada=fecha(j.get("releasedDate")), sueldo="") for j in d["content"]]
    if ats == "remotive":
        return [dict(empresa=j["company_name"], puesto=j["title"], ubicacion="remote " + j.get("candidate_required_location", ""), url=j["url"], texto=limpio(j.get("description")), publicada=fecha(j.get("publication_date")), sueldo=j.get("salary") or "") for j in d["jobs"]]
    if ats == "usajobs":
        out = []
        for it in d["SearchResult"]["SearchResultItems"]:
            j = it["MatchedObjectDescriptor"]; r = (j.get("PositionRemuneration") or [{}])[0]
            out.append(dict(empresa=j.get("OrganizationName", "USAJOBS"), puesto=j["PositionTitle"], ubicacion=j.get("PositionLocationDisplay", ""), url=j["PositionURI"], texto=limpio(j.get("QualificationSummary")), publicada=fecha(j.get("PublicationStartDate")), sueldo=f"{r.get('MinimumRange','')}-{r.get('MaximumRange','')} {r.get('RateIntervalCode','')}".strip(" -")))
        return out
    raise ValueError("fuente desconocida " + ats)

class Redirecciones(urllib.request.HTTPRedirectHandler):
    """Sigue una redirección solo si el destino también es https y público."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not publica(newurl): raise urllib.error.URLError("redirección a un sitio no permitido")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def bajar(url, headers=None):
    with urllib.request.build_opener(Redirecciones).open(urllib.request.Request(url, headers=headers or UA), timeout=25) as r:
        return r.read(15_000_000), r.geturl()

def puntuar(j, titulos, lugares, skills, excluir=()):
    t = j["puesto"].lower(); ub = j["ubicacion"].lower()
    tit = [x for x in titulos if re.search(r"\b" + r"\W+".join(map(re.escape, x.split())) + r"\b", t)]
    if not tit or any(re.search(r"\b" + re.escape(x) + r"\b", t) for x in excluir): return None
    lug = [l for l in lugares if re.search(r"\b" + re.escape(l) + r"\b", ub)]
    if lugares and not lug: return None
    cuerpo = (t + " " + j["texto"]).lower()
    hits = [s for s in skills if re.search(r"(?<![a-z0-9])" + re.escape(s.lower()) + r"(?![a-z0-9])", cuerpo)]
    pts = 60 + round(30 * min(len(hits), 5) / 5) + (10 if lug or not lugares else 0)
    return pts, f"título: {tit[0]}; lugar: {', '.join(lug) or 'sin filtro'}; habilidades: {', '.join(hits) or 'ninguna'}"

def habilidades(ruta):
    if not ruta: return []
    t = open(ruta, encoding="utf-8").read()
    m = re.search(r"(?mi)^#+\s*Skills \(English\)\s*\n(.*?)(?=^#|\Z)", t, re.S | re.M)
    if not m: print("AVISO: el perfil no tiene '## Skills (English)'; ordeno solo por título y lugar.", file=sys.stderr); return []
    return [s for s in (re.sub(r"\(.*?\)", "", x).strip(" -.") for x in re.split(r"[,;\n|]", m[1])) if s]

def publica(url):
    """Only https links to public hosts."""
    u = urllib.parse.urlsplit(url or "")
    h = u.hostname or ""
    if u.scheme != "https" or "." not in h or h.endswith((".local", ".internal", "localhost")): return False
    try: return ipaddress.ip_address(h).is_global
    except ValueError: return not re.fullmatch(r"0x[0-9a-f]*|\d+", h.rstrip(".").rsplit(".", 1)[-1])  # 127.1 y 0x7f.1 también son direcciones IP

def comprobar(j):
    if not publica(j.get("url")): return "SIN COMPROBAR"
    try:
        _, final = bajar(j["url"], {"User-Agent": UA["User-Agent"]})
        if "error=true" in final: return "CERRADA"
        return "publicada en la API y el enlace responde"
    except urllib.error.HTTPError as e:
        return "CERRADA" if e.code in (404, 410) else f"publicada en la API; enlace sin comprobar (HTTP {e.code})"
    except Exception:
        return "publicada en la API; enlace sin comprobar (sin acceso)"

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--titulos", required=True); ap.add_argument("--lugar", default=""); ap.add_argument("--perfil"); ap.add_argument("--excluir", default="", help="palabras de título a descartar, p. ej. senior,manager")
    ap.add_argument("--empresas"); ap.add_argument("--remotive", action="store_true"); ap.add_argument("--usajobs", action="store_true")
    ap.add_argument("--max-dias", type=int, default=45); ap.add_argument("--max", type=int, default=25)
    ap.add_argument("--urls", action="store_true"); ap.add_argument("--desde-archivos", nargs="+"); ap.add_argument("-o", "--out", default="ofertas.csv")
    a = ap.parse_args()
    titulos = [x.strip().lower() for x in a.titulos.split(",") if x.strip()]
    lugares = [x.strip().lower() for x in a.lugar.split(",") if x.strip()]
    fuentes = []
    if a.empresas: fuentes += [f for f in map(fuente, open(a.empresas, encoding="utf-8")) if f]
    if a.remotive: fuentes += [("remotive", urllib.parse.quote(x)) for x in titulos]
    if a.usajobs: fuentes += [("usajobs", x) for x in titulos]
    fuentes = list(dict.fromkeys(fuentes))
    if a.urls:
        for ats, emp in fuentes:
            if ats in API: print(f"{ats}__{emp}.json\t{API[ats].format(emp)}")
        return 0
    jobs, ok, fallos = [], 0, []
    if a.desde_archivos:
        for p in a.desde_archivos:
            try:
                ats, emp = pathlib.Path(p).stem.split("__", 1)
                jobs += [dict(j, fuente=ats, verificada="guardada a mano: ábrela para confirmar que sigue abierta") for j in leer(ats, emp, json.loads(pathlib.Path(p).read_text(encoding="utf-8")))]; ok += 1
            except Exception as e: fallos.append(f"{p}: {type(e).__name__}")
    else:
        if not fuentes: ap.error("indica --empresas, --remotive, --usajobs o --desde-archivos")
        for ats, emp in fuentes:
            try:
                if ats == "usajobs":
                    key, mail = os.environ.get("USAJOBS_API_KEY"), os.environ.get("USAJOBS_EMAIL")
                    if not key or not mail: fallos.append("usajobs: faltan USAJOBS_API_KEY y USAJOBS_EMAIL"); continue
                    url = "https://data.usajobs.gov/api/search?" + urllib.parse.urlencode({"Keyword": emp, "ResultsPerPage": 100})
                    raw, _ = bajar(url, {"User-Agent": mail, "Authorization-Key": key, "Host": "data.usajobs.gov"})
                else:
                    raw, _ = bajar(API[ats].format(emp))
                nuevos = [dict(j, fuente=ats) for j in leer(ats, emp, json.loads(raw))]; jobs += nuevos; ok += 1
                print(f"{ats}:{emp}: {len(nuevos)} avisos", file=sys.stderr)
            except Exception as e:
                fallos.append(f"{ats}:{emp}: {type(e).__name__} {getattr(e, 'code', getattr(e, 'reason', ''))}")
            time.sleep(0.5)
    for f in fallos: print("FALLÓ " + f, file=sys.stderr)
    if not ok:
        print("Ninguna fuente respondió. Si el error es de conexión, este entorno no tiene acceso a esos sitios: activa internet en los ajustes o usa --urls y --desde-archivos.", file=sys.stderr)
        return 2
    skills, vistos, sel = habilidades(a.perfil), set(), []
    limite = (dt.date.today() - dt.timedelta(days=a.max_dias)).isoformat()
    descartados = []
    for j in jobs:
        r = puntuar(j, titulos, lugares, skills, [x.strip().lower() for x in a.excluir.split(",") if x.strip()])
        clave = tuple(re.sub(r"\W+", "", j[k].lower()) for k in ("empresa", "puesto", "ubicacion"))
        if not r or clave in vistos or (j["publicada"] and j["publicada"] < limite): continue
        vistos.add(clave)
        if fuera(j["ubicacion"]): descartados.append(j["ubicacion"]); continue
        j["puntaje"], j["por_que"] = r; sel.append(j)
    sel.sort(key=lambda j: j["publicada"], reverse=True); sel.sort(key=lambda j: -j["puntaje"])
    final = []
    for j in sel:
        if len(final) >= a.max: break
        if not a.desde_archivos: j["verificada"] = comprobar(j); time.sleep(0.3)
        if j.get("verificada") != "CERRADA": final.append(j)
    cols = ["empresa", "puesto", "ubicacion", "url", "puntaje", "por_que", "publicada", "sueldo", "fuente", "verificada", "texto"]
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols); w.writeheader()
        for j in final:
            # una celda que empieza con = + - @ se ejecutaría como fórmula al abrir el CSV en una hoja de cálculo
            w.writerow({k: ("'" + v if isinstance(v := j.get(k, ""), str) and v.startswith(("=", "+", "-", "@")) else v) for k in cols})
    print(f"\n{len(jobs)} avisos leídos · {len(final)} coinciden · guardados en {a.out}")
    if descartados: print(f"{len(descartados)} descartados por estar fuera de EE.UU.: {'; '.join((lugares_fuera := sorted(set(descartados)))[:10])}{f' y {len(lugares_fuera) - 10} lugares más' if len(lugares_fuera) > 10 else ''}. Si alguno es de EE.UU., búscalo a mano.")
    for j in final: print(f"{j['puntaje']:3}  {j['empresa']} | {j['puesto']} | {j['ubicacion']} | {j['publicada']}\n     {j['url']}\n     {j['por_que']} | {j['verificada']}")
    if any(j["fuente"] == "remotive" for j in final): print("Fuente de algunos avisos: Remotive (https://remotive.com), con hasta 24 h de retraso.")
    print("El puntaje ordena coincidencias de texto; no es probabilidad de contratación. El filtro de país es una lista incompleta: confirma el lugar en el aviso.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
