#!/usr/bin/env python3
"""Pruebas de los scripts. Sin red. Un test por control: el documento es correcto salvo un solo defecto y se busca la línea exacta.
Uso: python3 tests/run_tests.py [--solo TEXTO]   (tests/anular_controles.py comprueba que cada test falla si se quita su control)"""
import copy, json, os, pathlib, random, re, shutil, subprocess, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
R = pathlib.Path(__file__).resolve().parent.parent
E, K = R / "ejemplo", R / "skills"
TMP = pathlib.Path(tempfile.mkdtemp())
SOLO = sys.argv[sys.argv.index("--solo") + 1] if "--solo" in sys.argv else ""
CASOS = []
def s(skill, name): return str(K / skill / "scripts" / name)
def A(skill, name): return str(K / skill / "assets" / name)
def run(args, cwd, env=None, entrada=None):
    r = subprocess.run([sys.executable, "-B", "-S", *map(str, args)], capture_output=True, text=True, encoding="utf-8", cwd=cwd, **({"input": entrada} if entrada else {"stdin": subprocess.DEVNULL}), env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(cwd), **(env or {})})
    return r.returncode, r.stdout + r.stderr
def caso(nombre, fn): CASOS.append((nombre, fn))

def t(skill, label, args, code=0, contains=None, lacks=None, files=None):
    """Ejecuta un script y mira el código de salida y el texto. files: {nombre: contenido} que se crean antes."""
    def fn(d):
        for n, x in (files or {}).items():
            p = d / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(x, encoding="utf-8")
        c, o = run(args, d)
        return c == code and (contains is None or contains in o) and (lacks is None or lacks not in o), f"código {c}\n{o[-700:]}"
    caso(f"{skill}: {label}", fn)

# ---------- Documentos ----------
PERFIL = (E / "01-mi-perfil.md").read_text(encoding="utf-8")
PERFIL_ES = """# mi-perfil
Dana Morales · Tampa, FL · (813) 555-0187 · dana.morales@example.com · linkedin.com/in/dana-morales-example
## Experiencia
- Representante de atención al cliente, Sunbay Home Services, Tampa, FL. marzo de 2021 - actualidad.
  - Atiende unos 40 contactos al día por teléfono, email y chat con Zendesk.
  - Escribió 25 artículos que usa un equipo de 8.
  - Entrenó a 6 personas nuevas desde 2023.
- Recepcionista, Palm Court Hotel, Orlando, FL. ene 2018 - feb 2021.
  - Reservas, cobros y quejas en inglés y español.
## Skills (English)
Customer support, Knowledge base writing, Onboarding new teammates, Zendesk, Salesforce (basic lookups), Microsoft Excel, Microsoft 365, English (fluent), Spanish (fluent)
## Educación
Título asociado en Administración de Empresas, Hillsborough Community College, 2018.
## Certificaciones
HDI Customer Service Representative (HDI-CSR), 2024
"""
BASE = json.loads((E / "05-resume.json").read_text(encoding="utf-8"))
CARTA = json.loads((E / "06-cover.json").read_text(encoding="utf-8"))
def xml_docx(ruta, cambio, parte="word/document.xml", extra=None):
    with zipfile.ZipFile(ruta) as z: items = {n: z.read(n) for n in z.namelist()}
    if cambio: items[parte] = cambio(items[parte].decode()).encode()
    items.update(extra or {})
    with zipfile.ZipFile(ruta, "w") as z:
        for n, b in items.items(): z.writestr(n, b)
def documento(d, mut=None, xml=None, extra=None, base=BASE, nombre="Dana_Resume.docx"):
    x = copy.deepcopy(base)
    if mut: mut(x)
    (d / "datos.json").write_text(json.dumps(x), encoding="utf-8")
    ruta = d / nombre; ruta.parent.mkdir(parents=True, exist_ok=True)
    c, o = run([s("cv-ats", "build_resume.py"), "datos.json", "-o", ruta], d)
    if c: raise RuntimeError(o)
    if xml or extra: xml_docx(ruta, xml, extra=extra)
    return ruta
def avisos(o): return [l for l in o.splitlines() if l.startswith(("FAIL  ", "WARN  "))]
def cv(desc, linea, mut=None, xml=None, extra=None, perfil=PERFIL, carta=False, detalle="", hacer=None):
    """linea: 'FAIL  Etiqueta' o 'WARN  Etiqueta'. Con FAIL debe ser el único FAIL; con WARN no debe haber ninguno."""
    def fn(d):
        ruta = hacer(d) if hacer else documento(d, mut, xml, extra, CARTA if carta else BASE)
        args = [s("cv-ats", "check_ats.py"), ruta]
        if perfil is not None: (d / "p.md").write_text(perfil, encoding="utf-8"); args += ["--profile", "p.md"]
        c, o = run(args + (["--letter"] if carta else []), d); a = avisos(o)
        fails = [l for l in a if l.startswith("FAIL")]; malo = linea.startswith("FAIL")
        ok = any(l.startswith(linea) and detalle in l for l in a) and len(fails) == malo and c == int(malo)
        return ok, "\n".join(a) or o[-500:]
    caso(f"cv-ats: [{linea[6:]}] {desc}", fn)
def pasa(desc, mut=None, xml=None, perfil=PERFIL, carta=False, sin="", con=""):
    """Documento correcto: 0 FAIL. sin: texto que no debe salir en los avisos; con: el que sí."""
    def fn(d):
        (d / "p.md").write_text(perfil, encoding="utf-8")
        c, o = run([s("cv-ats", "check_ats.py"), documento(d, mut, xml, base=CARTA if carta else BASE), "--profile", "p.md"] + (["--letter"] if carta else []), d)
        a = avisos(o)
        return c == 0 and not (sin and any(sin in l for l in a)) and (not con or any(con in l for l in a)), "\n".join(a) or o[-500:]
    caso(f"cv-ats: correcto, {desc}", fn)
def vin(x): return lambda d: d["experience"][0]["bullets"].append(x)
def emp(i, **k): return lambda d: d["experience"][i].update(k)
def pon(**k): return lambda d: d.update(k)
def hab(x): return lambda d: d["skills"][1]["items"].append(x)
def oculto(rpr): return lambda x: x.replace("<w:sectPr>", f"<w:p><w:r><w:rPr>{rpr}</w:rPr><w:t>extra words here</w:t></w:r></w:p><w:sectPr>", 1)
def cuerpo(frag): return lambda x: x.replace("<w:sectPr>", frag + "<w:sectPr>", 1)

# ---------- check_ats.py: formato ----------
def escribe(nombre, datos):
    def h(d): p = d / nombre; p.write_bytes(datos); return p
    return h
cv("un .txt no vale", "FAIL  Formato .docx o .pdf", hacer=escribe("cv.txt", b"x"))
cv("archivo dañado", "FAIL  El archivo se puede abrir y leer", hacer=escribe("cv.docx", b"no es un zip"))
cv("3 MB", "FAIL  Menos de 2.5 MB", extra={"docProps/x.bin": random.Random(1).randbytes(3 * 1024 * 1024)})
cv("tabla", "FAIL  Sin tablas", xml=cuerpo("<w:tbl><w:tr><w:tc><w:p/></w:tc></w:tr></w:tbl>"))
cv("cuadro de texto", "FAIL  Sin cuadros de texto", xml=cuerpo("<w:p><w:r><w:txbxContent><w:p/></w:txbxContent></w:r></w:p>"))
cv("foto", "FAIL  Sin imágenes, fotos ni gráficos", extra={"word/media/foto.png": b"x"})
for x in ("drawing", "pict"): cv(x, "FAIL  Sin imágenes, fotos ni gráficos", xml=cuerpo(f"<w:p><w:r><w:{x}/></w:r></w:p>"))
cv("dos columnas", "FAIL  Una sola columna", xml=lambda x: x.replace("</w:sectPr>", '<w:cols w:num="2"/></w:sectPr>'))
cv("contacto en el encabezado", "FAIL  Nada en encabezado ni pie de página", extra={"word/header1.xml": b'<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>Dana</w:t></w:r></w:p></w:hdr>'})
cv("texto en el pie", "FAIL  Nada en encabezado ni pie de página", extra={"word/footer1.xml": b'<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>Dana</w:t></w:r></w:p></w:ftr>'})
O = "FAIL  Sin texto oculto o blanco"
cv("blanco FFFFFF", O, xml=oculto('<w:color w:val="FFFFFF"/>'))
cv("casi blanco FEFEFE", O, xml=oculto('<w:color w:val="FEFEFE"/>'))
cv("color de fondo del tema", O, xml=oculto('<w:color w:val="auto" w:themeColor="background1"/>'))
cv("vanish", O, xml=oculto("<w:vanish/>"))
pasa("vanish desactivado es texto visible", xml=oculto('<w:vanish w:val="0"/>'))
def estilos(d):
    p_ = documento(d); xml_docx(p_, lambda x: x.replace("</w:styles>", '<w:style w:styleId="Z"><w:rPr><w:vanish/></w:rPr></w:style></w:styles>'), "word/styles.xml"); return p_
cv("oculto en un estilo", O, hacer=estilos)
cv("color light1", O, xml=oculto('<w:color w:val="auto" w:themeColor="light1"/>'))
pasa("gris del tema es visible", xml=oculto('<w:color w:val="808080" w:themeColor="background1" w:themeShade="80"/>'))
cv("texto de 5 pt", "FAIL  Ningún texto menor de 9 pt", xml=oculto('<w:sz w:val="10"/>'))
def corto(d): d["summary"] = "Bilingual customer support."; d["experience"][0]["bullets"] = []
cv("casi vacío", "FAIL  Texto seleccionable y extraíble", corto)
cv("sin email", "FAIL  Email en las primeras líneas del cuerpo", pon(email=""))
cv("sin teléfono", "FAIL  Teléfono en las primeras líneas del cuerpo", pon(phone=""))
cv("letras espaciadas", "FAIL  Sin letras espaciadas", vin("S U M M A R Y"))
M = "FAIL  Sin marcadores pendientes"
for x in ("Worked with [Company].", "Worked with {team}.", "Worked with <Company Name>.", "Worked with ____.", "Worked with the team, TBD.", "Worked with XX.", "Lorem ipsum dolor."): cv(x, M, vin(x))
pasa("signos < y > en una comparación", vin("Kept replies short (tone < formal, warmth > speed)."))
caso("cv-ats: la salida dice que comparar texto no prueba la verdad", lambda d: (lambda o: ("no prueba que un dato sea verdad" in o, o[-300:]))(run([s("cv-ats", "check_ats.py"), documento(d)], d)[1]))
for h, k in (("Experience", "experience"), ("Education", "education"), ("Skills", "skills")):
    cv(f"falta {k}", f"FAIL  Encabezado estándar '{h}'", lambda d, k=k: d.update({k: []}, summary=d["summary"] + " Known for clear notes, calm calls and steady follow up with customers who need one more answer before they decide." * 4))
cv("03/2021 junto a Mar 2021", "WARN  Fechas en un solo formato", vin("Moved to the evening team in 03/2021."))
cv("1.200 palabras", "WARN  Largo razonable", vin("word " * 1200))
cv("carta corta", "FAIL  Cover letter de 250 a 350 palabras", lambda d: d["paragraphs"].__delitem__(slice(3, 5)), carta=True)

def pdf(paginas=1, foto=False):
    """pypdf es opcional: aquí se sustituye por un lector mínimo que devuelve el texto del ejemplo."""
    def h(d):
        texto = (E / "05-verificacion-ats.txt").read_text(encoding="utf-8").split("=== VERIFICACIÓN")[0].split("\n", 1)[1]
        (d / "pypdf.py").write_text(f"""class O:
    def get_object(self): return {{"/Subtype": "/Image"}}
class P(dict):
    def __init__(self, t): self.t = t; self.update({{"/Resources": {{"/XObject": {{"/a": O()}} if {foto} else {{}}}}}})
    def extract_text(self): return self.t
class PdfReader:
    def __init__(self, ruta): self.pages = [P({texto!r})] + [P("")] * {paginas - 1}
""", encoding="utf-8")
        p = d / "cv.pdf"; p.write_bytes(b"%PDF"); return p
    return h
cv("el aviso de PDF nombra el texto oculto", "WARN  PDF: tablas, columnas y texto oculto no se comprueban", hacer=pdf())
cv("PDF de 3 páginas", "WARN  2 páginas o menos", hacer=pdf(3))
cv("PDF con foto", "FAIL  Sin imágenes, fotos ni gráficos", hacer=pdf(foto=True))

# ---------- check_ats.py: idioma y datos personales ----------
I = "FAIL  Sin líneas en español"
cv("cargo en español", I, emp(0, title="Representante de ventas"), perfil=PERFIL + "\nRepresentante de ventas\n")
cv("viñeta en español sin palabras clave", I, vin("Vendedor en tienda de ropa y zapatos."))
cv("frase solo con palabras de enlace", I, vin("Turno de noche en el hotel."))
LIC = "Licenciatura en Administracion (U.S. equivalency: B.A.), 2018"
CON_LIC = PERFIL + "\nLicenciatura en Administración (U.S. equivalency: B.A.), 2018\n"
cv("título original que está en el perfil", "WARN  Nombres propios en español", pon(education=[LIC]), perfil=CON_LIC)
cv("título en español que no está en el perfil", I, pon(education=[LIC]))
CENTRO = PERFIL.replace("Sunbay Home Services", "Centro de Apoyo Familiar")
cv("empresa con nombre en español", "WARN  Nombres propios en español", emp(0, company="Centro de Apoyo Familiar"), perfil=CENTRO)
pasa("la empresa con nombre en español, también en una viñeta", lambda d: (emp(0, company="Centro de Apoyo Familiar")(d), vin("Wrote guides for Centro de Apoyo Familiar.")(d)), perfil=CENTRO)
NOM = "WARN  Nombres propios en español"
for x in ("Santiago de los Caballeros", "Isla de la Juventud"): cv(f"lugar {x}", NOM, emp(0, location=x), perfil=PERFIL.replace("Tampa, FL. Mar", x + ". Mar"))
cv("nombre de la persona", NOM, pon(name="Maria de los Santos"), perfil=PERFIL + "\nMaria de los Santos\n")
cv("voluntariado", NOM, pon(volunteer=["Casa de los Niños, 2018"]), perfil=PERFIL + "\nCasa de los Niños, 2018\n")
cv("premio", NOM, pon(awards=["Empleado del Mes, 2018"]), perfil=PERFIL + "\nEmpleado del Mes, 2018\n")
cv("título y universidad separados por guion", NOM, pon(education=["Bachelor's Degree in Accounting - Universidad Nacional de la Plata, 2018"]), perfil=PERFIL + "\nBachelor's Degree in Accounting, Universidad Nacional de la Plata, 2018\n")
for c in ("Las Vegas, NV", "Los Angeles, CA"): pasa(c, pon(location=c))
cv("acentos", "WARN  Palabras con acentos", vin("Wrote notes for the café."))
P = "FAIL  Sin SSN, fecha de nacimiento, estado civil ni nacionalidad"
for x in ("SSN 123-45-6789", "SSN 123456789", "SSN 123 45 6789", "Date of birth on file.", "Born in 2018.", "Married.", "Nationality: listed.", "Seguro social 123456789", "Seguridad social 123456789", "DOB on file.", "Marital status on file.", "Single, no children."): cv(x, P, vin(x))
pasa("'married couples' es un tipo de cliente", vin("Helped married couples file claims."))
for x in ("Supported single mothers with children in finding services.", "Assisted single and married customers.", "Helped married filers prepare taxes."): pasa(f"no es estado civil: {x[:28]}", vin(x))
pasa("'single point of contact' no es estado civil", vin("Acted as the single point of contact for guests."))

# ---------- check_ats.py: comparación con el perfil ----------
ENE = lambda d: d["experience"][1].update(start="Jan 2018")
cv("sin --profile", "WARN  Datos comparados con el perfil", perfil=None, detalle="no se comparó")
C = "FAIL  Email, teléfono y LinkedIn iguales a los del perfil"
cv("email de otra persona", C, pon(email="otra.persona@example.org"))
cv("teléfono de otra persona", C, pon(phone="(999) 111-2222"))
cv("LinkedIn de otra persona", C, lambda d: d.update(links=["linkedin.com/in/otra-persona"]), detalle="otra-persona")
J = "FAIL  Empresa y fechas de cada empleo corresponden al mismo empleo del perfil"
cv("empresa inventada", J, emp(0, company="Google"), detalle="Google")
cv("una herramienta del perfil no es una empresa", J, lambda d: (ENE(d), emp(0, company="Zendesk")(d)), perfil=PERFIL_ES, detalle="Zendesk")
cv("empleo sin empresa", "WARN  Lugar de cada empleo escrito igual en el perfil", emp(0, company=""), detalle="¿falta la empresa?")
cv("inicio de otro empleo", J, emp(0, start="Jun 2018"), detalle="Jun 2018")
cv("'Present' en un empleo terminado", J, emp(1, end="Present"))
cv("las fechas de un empleo en el otro", J, emp(1, start="Mar 2021", end="Present"))
cv("sin empleos legibles en el perfil", "WARN  Empleos comparables con el perfil", perfil=re.sub(r"(?m)^## Experiencia$", "## Trabajos varios", PERFIL))
cv("cargo que no está en el perfil", "WARN  Cargo de cada empleo escrito igual en el perfil", emp(0, title="Director"), detalle="Director")
cv("ciudad que no es la del empleo", "WARN  Lugar de cada empleo escrito igual en el perfil", emp(0, location="Miami, FL"), detalle="Miami")
# A: un empleo añadido cuyas fechas no se pueden leer no puede pasar en silencio
SF = "WARN  Empleos del resume con fechas que se puedan comparar"
def otro(clave="experience", **k): return lambda d: d.setdefault(clave, []).append({"title": "Director", "company": "Google", "location": "Tampa, FL", "bullets": ["Led support."], **k})
for k in ({"start": "2018"}, {"start": "Jun 2018"}, {}, {"start": "Since 2018"}, {"location": ""}): cv(f"empleo añadido con {k or 'ninguna fecha'}", SF, otro(**k), detalle="Google")
cv("empresa y fechas en Projects", SF, otro("projects", start="Mar 2021", end="Present"), detalle="Google")
pasa("viñetas cortas sin punto no son empleos", lambda d: [vin(x)(d) for x in ("Answered calls daily", "Trained 6 new teammates", "Used Zendesk", "Wrote team guides")], sin="Empleos del resume")
for f in ("Now", "Ongoing"): cv(f"empleo añadido '2018 - {f}'", J, otro(start="2018", end=f), detalle="Google")
NE = "WARN  Nombre de cada empresa completo, como en el perfil"
for x in ("Served on the safety committee from 2022 to 2024.", "Trained new hires (2023 - Present).", "Safety committee lead 2022 - 2024"): pasa(f"viñeta con años: {x}", vin(x), perfil=PERFIL + "\nComité de 2022 a 2024.\n", sin="mpleo")
for x in ("Google, Jun 2018 - Feb 2021", "Google, 2018 - 2021", "Store Manager at Palm Court Hotel, 2018 - 2021", "Google 2022 - 2024", "Led the night shift for the whole region 2015 - 2016"): cv(f"rango de fechas en una viñeta: {x}", SF, vin(x), perfil=PERFIL + "\nComité de 2022 a 2024. Año 2015 y 2016.\n", detalle=x)
cv("un empleo dentro de una viñeta", SF, vin("Google, Tampa, FL | 2018 - 2021"), detalle="Google")
def lineas(*nuevas):
    """Cambia la línea 'Empresa | fechas' del primer empleo y su cargo por estas líneas, sin estilo."""
    def g(x):
        a_ = "Customer Service Representative</w:t></w:r></w:p>"; i = x.index(a_); i = x.rindex("<w:p>", 0, i); j = x.index("</w:p>", x.index("Sunbay Home Services", i)) + 6
        return x[:i] + "".join(f"<w:p><w:r><w:t>{n}</w:t></w:r></w:p>" for n in nuevas) + x[j:]
    return g
pasa("cargo y fechas arriba, empresa abajo", xml=lineas("Customer Service Representative | Mar 2021 - Present", "Sunbay Home Services, Tampa, FL"), sin="mpresa")
cv("cargo y fechas arriba, empresa falsa abajo", J, xml=lineas("Customer Service Representative | Mar 2021 - Present", "Google, Tampa, FL"), detalle="Google")
pasa("fechas en su propia línea", xml=lineas("Customer Service Representative", "Sunbay Home Services, Tampa, FL", "Mar 2021 - Present"), sin="mpresa")
cv("fechas en su propia línea, empresa falsa", J, xml=lineas("Customer Service Representative", "Google, Tampa, FL", "Mar 2021 - Present"), detalle="Google")
pasa("empleo en una sola línea", xml=lineas("Customer Service Representative, Sunbay Home Services, Tampa, FL | Mar 2021 - Present"), sin="Cargo")
CSR, FE = "Customer Service Representative", "Mar 2021 - Present"
def suelto(*n): return lineas(CSR, "Sunbay Home Services, Tampa, FL | " + FE, *n)  # el empleo real y debajo otro
for x in ("Google. Jun 2018 - Feb 2021.", "Sales Manager, Google, from Jun 2018 to Feb 2021", "Google, Tampa, Florida, 2018 - 2021."): cv(f"empleo inventado como frase: {x}", J, xml=suelto(x))
cv("empleo real con cargo inventado, como frase", "WARN  Cargo de cada empleo escrito igual en el perfil", xml=suelto("Sales Manager, Palm Court Hotel, in 2018 - 2021"), detalle="Sales Manager")
cv("cargo y empresa inventada con punto final", J, xml=suelto("Sales Manager", "Google Inc., Jun 2018 - Feb 2021."), detalle="Google")
for n, x in {"ciudad debajo": (CSR, "Google | " + FE, "Tampa, FL"), "ciudad junto al cargo": (CSR + ", Tampa, FL", "Google | " + FE), "una línea sin estado": (CSR + ", Google, Tampa | " + FE,), "una línea con Florida": (CSR + ", Google, Tampa, Florida | " + FE,), "empresa arriba": ("Google", CSR + " | " + FE)}.items():
    cv(f"empresa falsa, {n}", J, xml=lineas(*x), detalle="Google")
    pasa(f"empresa real, {n}", xml=lineas(*[y.replace("Google", "Sunbay Home Services") for y in x]), sin="mpresa")
pasa("cargo en la misma línea sin estado", xml=lineas(CSR + ", Sunbay Home Services, Tampa | " + FE), sin="Cargo")
SB_ = "Sunbay Home Services"
for n, x in {"cargo, empresa y ciudad, y fechas debajo": (f"{CSR}, {SB_}, Tampa, FL", FE), "barras y fechas debajo": (f"{CSR} | {SB_} | Tampa, FL", FE), "guion y fechas debajo": (f"{CSR} – {SB_}", FE), "cargo, fechas, empresa": (CSR, FE, f"{SB_}, Tampa, FL"), "todo con barras": (f"{CSR} | {SB_} | {FE}",), "cargo at empresa": (f"{CSR} at {SB_}, Tampa, FL ({FE})",), "empresa y fechas, cargo debajo": (f"{SB_}, Tampa, FL | {FE}", CSR)}.items():
    pasa(f"empleo real, {n}", xml=lineas(*x), sin="mple")
    pasa(f"cargo traducido, {n}", xml=lineas(*x), perfil=PERFIL.replace(CSR + ", ", "Representante de servicio, "))
    cv(f"empresa falsa y {n}", J, xml=lineas(*[y.replace(SB_, "Google") for y in x]), detalle="Google")
TR = PERFIL.replace(CSR + ", ", "Representante de servicio, ")
for n, x in {"ciudad debajo": (CSR, f"{SB_} | {FE}", "Tampa, FL"), "fechas junto al cargo": (f"{CSR} | {FE}", f"{SB_}, Tampa, FL"), "tres líneas": (CSR, f"{SB_}, Tampa, FL", FE)}.items(): pasa(f"cargo traducido, {n}", xml=lineas(*x), perfil=TR, sin="Empleos del resume")
cv("fechas solas con un cargo y sin empresa", SF, xml=suelto("Front Desk Associate", "Jun 2018 - Feb 2021"), detalle="Front Desk Associate")
cv("cargo inflado en un empleo repetido", "WARN  Cargo de cada empleo escrito igual en el perfil", xml=suelto("Regional Director", f"{SB_}, Tampa, FL | {FE}"), detalle="Regional Director")
for x in ("Walmart cashier and stocker 2014 - 2018", "Cashier and stocker at walmart, 2014 - 2018"): cv(f"empleo inventado con las fechas de los estudios: {x}", SF, xml=suelto(x), perfil=PERFIL.replace("Hillsborough Community College, 2018", "Hillsborough Community College, 2014 - 2018"), detalle=x)
cv("empresa de dos letras entre paréntesis", NE, emp(0, company=SB_ + " (now HP)"), detalle="HP")
def parrafo_lista(x): return lineas(CSR, "Google, Tampa, FL | " + FE)(x).replace("<w:p><w:r><w:t>Google", '<w:p><w:pPr><w:pStyle w:val="ListParagraph"/></w:pPr><w:r><w:t>Google')
cv("empresa falsa con el estilo List Paragraph", J, xml=parrafo_lista, detalle="Google")
cv("cargo inflado después de una coma", "WARN  Cargo de cada empleo escrito igual en el perfil", emp(0, title=CSR + ", Director of Operations"), detalle="Director of Operations")
cv("empresa inventada entre paréntesis, en minúscula", NE, emp(0, company="Sunbay Home Services (formerly google)"), detalle="google")
cv("empleo en una sola línea, cargo poco común y empresa falsa", J, xml=lineas("Barista, Google, Tampa, FL | Mar 2021 - Present"), detalle="'Google'")
cv("empleo en una sola línea, empresa falsa", J, xml=lineas("Customer Service Representative, Google, Tampa, FL | Mar 2021 - Present"), detalle="Google")
for x in ("Home", "Customer Service", "Tampa"): cv(f"empresa '{x}' es solo un trozo del empleo", NE, emp(0, company=x), detalle=x)
def variante(perfil_, resume_): pasa(f"empresa '{resume_}', '{perfil_}' en el perfil", emp(0, company=resume_), perfil=PERFIL.replace("Sunbay Home Services", perfil_), sin="empresa")
for a_, b_ in (("Acme, Inc.", "Acme Inc."), ("Acme", "Acme LLC"), ("Lowe's", "Lowe’s"), ("TJ Maxx", "T.J. Maxx"), ("Johnson & Johnson", "Johnson and Johnson"), ("por cuenta propia", "Self-Employed")): variante(a_, b_)
variante("Randstad (asignada a DHL)", "Randstad (assigned to DHL)")
cv("empresa inventada entre paréntesis", NE, emp(0, company="Sunbay Home Services (acquired by Google)"), detalle="Google")
for x in ("mar 2021 a la fecha", "desde marzo de 2021", "marzo 2021 hasta ahora", "mar 2021 - en curso", "Mar 2021 - Now"): pasa(f"empleo actual escrito '{x}'", perfil=PERFIL.replace("Mar 2021 - Present", x))
cv("'desde 2023' en un logro no es la fecha del empleo", J, emp(0, start="2023"), detalle="2023")
def empleos(x): return PERFIL.split("## Experiencia\n")[0] + "## Experiencia\n" + x + "\nAtiende 40 contactos, 25 artículos, equipo de 8, 6 personas desde 2023.\n## Habilidades" + PERFIL.split("## Habilidades")[1]
for n, x in {
    "etiquetas en viñetas": "- Empresa: Sunbay Home Services, Tampa, FL\n- Cargo: Customer Service Representative\n- Fechas: Mar 2021 - Present\n- Empresa: Palm Court Hotel, Orlando, FL\n- Cargo: Front Desk Associate\n- Fechas: Jun 2018 - Feb 2021",
    "### empresa y #### cargo": "### Sunbay Home Services, Tampa, FL\n#### Customer Service Representative, Mar 2021 - Present\n### Palm Court Hotel, Orlando, FL\n#### Front Desk Associate, Jun 2018 - Feb 2021",
    "negrita y viñeta de fechas": "**Customer Service Representative, Sunbay Home Services, Tampa, FL**\n- Fechas: Mar 2021 - Present\n**Front Desk Associate, Palm Court Hotel, Orlando, FL**\n- Fechas: Jun 2018 - Feb 2021"}.items():
    pasa("perfil con " + n, perfil=empleos(x), sin="mpleo")
pasa("cargo traducido, Randstad entre paréntesis", emp(0, company="Randstad (assigned to DHL)"), perfil=empleos("### Randstad (asignada a DHL), Tampa, FL\n#### Representante, Mar 2021 - Present\n### Palm Court Hotel, Orlando, FL\n#### Front Desk Associate, Jun 2018 - Feb 2021"), sin="Nombre de cada empresa")
cv("orden 'Empresa' arriba y 'Cargo | fechas' abajo, con empresa falsa", J, emp(0, title="Google", company="Customer Service Representative", location=""), detalle="Google")
pasa("orden 'Empresa' arriba y 'Cargo | fechas' abajo", emp(0, title="Sunbay Home Services", company="Customer Service Representative", location=""), sin="mpresa")
cv("el resume solo da el año", "WARN  Mes de cada fecha escrito en el perfil", emp(1, start="2018"), detalle="2018")
Z = "WARN  Educación y certificaciones escritas igual en el perfil"
cv("certificación inventada", Z, lambda d: d["certifications"].append("PMP, 2024"), detalle="PMP")
cv("título inventado", Z, pon(education=["MBA, Hillsborough Community College, 2018"]), detalle="MBA")
cv("año del título cambiado", Z, pon(education=["A.A. in Business Administration, Hillsborough Community College, 2024"]), detalle="2024")
cv("idioma que no está en el perfil", "WARN  Cada idioma está en el perfil", pon(languages=["French (fluent)"]), detalle="French")
pasa("idioma del perfil en su sección", pon(languages=["Spanish (fluent)"]), sin="idioma")
H = "FAIL  Cada habilidad listada está en '## Skills (English)' del perfil"
cv("habilidad que no está", H, hab("Python"), detalle="Python")
cv("habilidad que solo está como 'aprendiendo'", H, hab("SQL"), detalle="SQL")
cv("perfil sin '## Skills (English)'", "WARN  Habilidades comparables con el perfil", perfil=PERFIL.replace("## Skills (English)", "## Otras"))
cv("nivel que el perfil no da", "WARN  Nivel de cada habilidad igual al del perfil", lambda d: d["skills"][1]["items"].__setitem__(1, "Salesforce (certified administrator)"), detalle="certified administrator")
cv("el perfil dice 'basic' y el resume lo omite", "WARN  Nivel de cada habilidad igual al del perfil", lambda d: d["skills"][1]["items"].__setitem__(1, "Salesforce"), detalle="basic lookups")
N = "FAIL  Cada cifra aparece en el perfil con la misma unidad"
for x in ("Served 2,000 customers.", "Resolved 813 tickets.", "Saved $25.", "Saved $40K.", "Grew revenue 25%.", "Grew sales to 8 million.", "Managed a $2500000000 budget.", "Managed 2500000000 records.", "Saved $1950.", "Closed 500tickets."): cv(x, N, vin(x))
pasa("la misma cifra escrita de otra forma", vin("Handled $40K in payments, up 12.5%, for 2,000 guests."), perfil=PERFIL + "\nCobros de 40 mil dólares, 12,5 por ciento más, 2.000 huéspedes.\n")
for x in ("Saved $.9M.", "Reached 40 billion views.", "Worked 8x faster."): cv(x, N, vin(x))
pasa("2,000 cuando el perfil dice 2000", vin("Served 2,000 guests."), perfil=PERFIL + "\nAtendió 2000 huéspedes.\n")
for a_, b_ in (("95 a 98%", "95% to 98%"), ("$10-20K", "$10K to $20K"), ("3 veces más", "3x"), ("$3 MM", "$3MM"), ("9 mil millones", "9 billion"), ("de 8 a 5", "8:00 am to 5:00 pm")): pasa(f"'{b_}', '{a_}' en el perfil", vin(f"Worked with {b_} results."), perfil=PERFIL + f"\nDato: {a_}.\n")
for a_, b_ in (("2.5 millones de dólares", "$25M"), ("3,4 millones de dólares", "$34M"), ("12,5 %", "125%"), ("99.5%", "995%")): cv(f"'{b_}' cuando el perfil dice '{a_}'", N, vin(f"Reached {b_} last year."), perfil=PERFIL + f"\nDato: {a_}.\n")
for a_, b_ in (("2.5 millones de dólares", "$2.5M"), ("1.250.000 visitas", "1,250,000"), ("tres cajeros", "3 cashiers"), ("doce rutas", "12 routes")): pasa(f"'{b_}', '{a_}' en el perfil", vin(f"Worked with {b_} last year."), perfil=PERFIL + f"\nDato: {a_}.\n")
for a_, b_ in (("treinta y cinco cajeros", "30 people"), ("treinta y cinco cajeros", "5 people"), ("cinco mil visitas", "5 guests"), ("I once managed a store", "11 stores"), ("ciento veinte rutas", "20 routes"), ("two hundred guests", "102 guests"), ("two five-star hotels", "7 hotels"), ("cinco mil doscientos", "5,000 stores"), ("cincuenta mil dólares", "50,000 guests")): cv(f"'{b_}' cuando el perfil dice '{a_}'", N, vin(f"Reached {b_} last year."), perfil=PERFIL + f"\nDato: {a_}.\n")
for a_, b_ in (("treinta y cinco cajeros", "35 cashiers"), ("cinco mil visitas", "5,000 visits"), ("99,955%", "99.955%"), ("pacientes y tres auxiliares", "3 aides"), ("two hundred guests", "200 guests"), ("ciento veinte rutas", "120 routes"), ("ventas de 3 mil y cuatro empleados", "4 people"), ("dos-tres personas", "2-3 people"), ("cinco mil dólares", "$5,000"), ("cien por ciento", "100%"), ("tres veces más", "3x")): pasa(f"'{b_}', '{a_}' en el perfil", vin(f"Worked with {b_} last year."), perfil=PERFIL + f"\nDato: {a_}.\n")
pasa("ordinales", vin("Placed 1st and in the 95th percentile."))
pasa("cifra en palabras que también está en el perfil", vin("Doubled sales."), perfil=PERFIL + "\nVentas: doubled.\n", sin="palabras")
W_ = "WARN  Cifras escritas en palabras"
for x in ("Saved two hundred thousand dollars.", "Doubled sales.", "Cut wait time by half.", "Grew sales tenfold."): cv(x, W_, vin(x))
Y = "WARN  Cada año aparece en el perfil"
cv("Served 1950 customers", Y, vin("Served 1950 customers."), detalle="1950")
F = "FAIL  Cada fecha con mes aparece en el perfil"
cv("Apr 2022 en una viñeta", F, vin("Joined the evening team in Apr 2022."), detalle="Apr 2022")
cv("April 2022 en una viñeta", F, vin("Joined the evening team in April 2022."), detalle="April 2022")
cv("herramienta en una viñeta", "WARN  Nombres y herramientas en el texto que no están en el perfil", vin("Built reports in Tableau."), detalle="Tableau")

# ---------- perfil en español, resume en inglés ----------
pasa("perfil en español (ene 2018), resume en inglés", ENE, perfil=PERFIL_ES, sin="Mes de cada")
cv("Feb 2018 no es ene 2018", J, emp(1, start="Feb 2018"), perfil=PERFIL_ES)
cv("el perfil solo da el año", "WARN  Mes de cada fecha escrito en el perfil", ENE, perfil=PERFIL_ES.replace("ene 2018 - feb 2021", "2018 - 2021"), detalle="Jan 2018")
cv("mes en una viñeta y el perfil solo da el año", "WARN  Mes de cada fecha escrito en el perfil", vin("Earned the HDI-CSR in Apr 2024."), detalle="Apr 2024")
for m in ("enero 2018", "enero de 2018", "Ene. 2018", "01/2018"): pasa(f"'{m}' en el perfil es Jan 2018", ENE, perfil=PERFIL_ES.replace("ene 2018", m), sin="Mes de cada")
pasa("'January 2018' y 'ene 2018' son lo mismo", emp(1, start="January 2018", end="February 2021"), perfil=PERFIL_ES)
cv("cargo traducido", "WARN  Cargo de cada empleo escrito igual en el perfil", ENE, perfil=PERFIL_ES, detalle="Customer Service Representative")
cv("perfil en español y fechas de otro empleo", J, lambda d: d["experience"][0].update(start="Jan 2018", end="Feb 2021"), perfil=PERFIL_ES)
cv("perfil en español y mes equivocado", J, lambda d: (ENE(d), d["experience"][1].update(end="Mar 2021")), perfil=PERFIL_ES)
pasa("carta en inglés con perfil en español", perfil=PERFIL_ES.replace("ene 2018", "jun 2018"), carta=True)

pasa("carta con dirección de la empresa y número de vacante", lambda d: (d["recipient"].extend(["1250 W Main St, Suite 400", "Tampa, FL 33602"]) if isinstance(d.get("recipient"), list) else d.update(recipient=["Northwind", "1250 W Main St, Suite 400", "Tampa, FL 33602"]), d["paragraphs"].__setitem__(0, d["paragraphs"][0] + " This is for job ID 48213.")), carta=True)
for x in ("requisition 48213", "Req. #48213", "Position ID 48213", "Job Req 48213", "Ref. 48213", "Requisition ID: 2026-1187"): pasa(f"carta con {x}", lambda d, x=x: d["paragraphs"].__setitem__(0, d["paragraphs"][0] + f" This is for {x}."), carta=True)
cv("cifra inventada antes de Dear", N, lambda d: d.update(recipient=["Hiring Manager", "Re: 98% CSAT"]), carta=True, detalle="98%")
cv("cifra después de 'job number'", N, lambda d: d["paragraphs"].__setitem__(0, d["paragraphs"][0] + " I improved job number 300% faster."), carta=True, detalle="300%")
def en_carta(x): return lambda d: d["paragraphs"].__setitem__(0, d["paragraphs"][0] + " " + x)
for x in ("5 January 2027", "January 2027", "01/05/2027", "2027-01-05"): pasa(f"carta con fecha {x}", lambda d, x=x: d.update(date=x), carta=True)
for x in (["123 Broadway"], ["P.O. Box 1234"], ["100 N Tampa St #2200", "Tampa, Florida 33602"], ["500 Terry A Francois Boulevard, 3rd Floor"]): pasa(f"carta con dirección {x[0]}", lambda d, x=x: d.update(recipient=["Hiring Manager", "Northwind"] + x), carta=True)
for x in ("Job ID: 123", "vacancy #987", "job number 2026-US-1187", "Reference Number: TPA-CS-4821"): pasa(f"carta con {x}", en_carta(f"This is for {x}."), carta=True)
for x, c in (("In that job 1500 customers a month relied on me.", "1500"), ("For reference: 4500 tickets were closed.", "4500"), ("I managed 500 Main Street customers.", "500"), ("I served Tampa, FL 98765 customers.", "98765")): cv(f"cifra inventada en la carta: {x}", N, en_carta(x), carta=True, detalle=c)
cv("carta con cifra inventada", N, lambda d: d["paragraphs"].__setitem__(0, d["paragraphs"][0] + " I served 777 people."), carta=True, detalle="777")

# ---------- cifras: las horas del reloj no son cantidades ----------
SIN6 = PERFIL.replace("6 desde 2023", "4 desde 2023"); assert SIN6 != PERFIL
def con(x): return SIN6 + "\nDisponibilidad: " + x + "\n"
base4 = lambda d: d["experience"][0]["bullets"].__setitem__(slice(None), [b.replace("6 ", "4 ") if "6 " in b else b for b in d["experience"][0]["bullets"]])
for h in ("lunes a viernes, 9am-6pm ET.", "9 a 6 p.m.", "de 9:00 a 18:00", "hasta las 6 pm"): cv(f"una hora no respalda una cantidad: {h}", "FAIL  Cada cifra aparece en el perfil con la misma unidad: 6", perfil=con(h))
def horario(en_perfil, en_cv): return dict(mut=lambda d: (base4(d), vin(en_cv)(d)), perfil=con(en_perfil))
for i, (x, y) in enumerate((("9am-6pm ET", "Available Monday to Friday, 9am-6pm ET."), ("de 9:00 a 18:00", "Available 9 a.m. to 6 p.m."), ("9 a 6", "Available 9am-6pm."), ("9-6 pm", "Available 9:00 AM to 6:00 PM."))): pasa(f"el mismo horario escrito de otra forma {i}", sin="Cada cifra", **horario(x, y))
cv("un horario distinto al del perfil", "FAIL  Cada cifra aparece en el perfil con la misma unidad: 7am", **horario("9am-6pm ET", "Available from 7am."))

# ---------- check_ats.py: copias y generador ----------
def iguales(*rutas): return lambda d: (len({(R / r).read_bytes() for r in rutas}) == 1, "las copias difieren: " + ", ".join(rutas))
caso("copias: check_ats.py idéntico en las tres carpetas", iguales("skills/cv-ats/scripts/check_ats.py", "skills/carta-y-formularios/scripts/check_ats.py", "claude-code/.claude/hooks/check_ats.py"))
caso("copias: build_resume.py idéntico", iguales("skills/cv-ats/scripts/build_resume.py", "skills/carta-y-formularios/scripts/build_resume.py"))
caso("copias: ATS.md idéntico a checklist-ats.md", iguales("ATS.md", "skills/cv-ats/references/checklist-ats.md"))
def bloque(d):
    b = [re.search(r"(?s)# <cifras>.*?# </cifras>", (R / r).read_text(encoding="utf-8")) for r in ("skills/cv-ats/scripts/check_ats.py", "skills/linkedin/scripts/revisar_linkedin.py")]
    return all(b) and b[0][0] == b[1][0], "el bloque <cifras> falta o difiere"
caso("copias: lectura de cifras igual en check_ats.py y revisar_linkedin.py", bloque)
caso("copias: zips y ejemplo/ al día", lambda d: (lambda r: (r[0] == 0, r[1][-600:]))(run([R / "tests" / "regenerar.py", "--comprobar"], d)))

# ---------- El resto de las skills ----------
prof = str(E / "01-mi-perfil.md")
t("jobgpt", "lee la carpeta de ejemplo", [s("jobgpt", "estado.py"), str(E)], contains="Siguiente paso")
t("jobgpt", "carpeta inexistente falla", [s("jobgpt", "estado.py"), "no-existe"], 1)
def nombre_recomendado(d):
    n = re.search(r"\*\*Por oferta:\*\*.*?`([^`]+\.docx)`", (K / "perfil-maestro/references/versiones.md").read_text(encoding="utf-8"))[1]
    (d / n).write_text(""); c, o = run([s("jobgpt", "estado.py"), "."], d)
    return f"HECHO  {'cv-ats':22} {n}" in o, n + "\n" + o
caso("jobgpt: reconoce el nombre de archivo que recomienda versiones.md", nombre_recomendado)

# Varias ofertas: una carpeta por oferta
LOTE, ES = s("jobgpt", "preparar_lote.py"), s("jobgpt", "estado.py")
OFERTAS = "empresa,puesto,ubicacion,url,texto\nAcmé Inc.,Support Rep,Remote,https://e.com/1,Uses Zendesk\nBeta,Clerk,Tampa,https://e.com/2,\nAcme Inc,Support Rep,Tampa,https://e.com/3,Otro aviso\n../../X,..,Tampa,,Texto\n"
L = {"o.csv": OFERTAS}
def lote(label, args, code, contains, existe=(), falta=(), files=L):
    def fn(d):
        for n, x in files.items(): p = d / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(x, encoding="utf-8")
        c, o = run([LOTE, "o.csv", *args], d)
        return c == code and contains in o and all((d / x).exists() for x in existe) and not any((d / x).exists() for x in falta), f"código {c}\n{o}\n{sorted(str(x) for x in d.rglob('*'))}"
    caso("lote: " + label, fn)
lote("sin --filas solo lista", [], 0, "1  Acmé Inc. - Support Rep", falta=["postulaciones"])
lote("crea la carpeta con el aviso", ["--filas", "1"], 0, "CREADA  postulaciones/acme-inc-support-rep", ["postulaciones/acme-inc-support-rep/aviso.txt"])
lote("dos avisos con el mismo nombre no se pisan", ["--filas", "1,3"], 0, "acme-inc-support-rep-2", ["postulaciones/acme-inc-support-rep/aviso.txt", "postulaciones/acme-inc-support-rep-2/aviso.txt"])
lote("sin texto del aviso falla", ["--filas", "2"], 1, "sin texto del aviso", falta=["postulaciones/beta-clerk"])
lote("el nombre de la empresa no saca archivos de la carpeta", ["--filas", "4"], 0, "CREADA  postulaciones/x", ["postulaciones/x/aviso.txt"])
lote("fila inexistente falla", ["--filas", "9"], 1, "No existen las filas [9]", falta=["postulaciones"])
lote("la fila 0 no es la última", ["--filas", "0"], 1, "No existen las filas [0]", falta=["postulaciones"])
lote("más ofertas que el máximo falla", ["--filas", "1,3,4", "--max", "2"], 1, "el lote admite 2", falta=["postulaciones"])
def repetir(d):
    (d / "o.csv").write_text(OFERTAS, encoding="utf-8"); run([LOTE, "o.csv", "--filas", "1"], d); a = d / "postulaciones/acme-inc-support-rep/aviso.txt"
    a.write_text(a.read_text(encoding="utf-8") + "nota mía", encoding="utf-8"); c, o = run([LOTE, "o.csv", "--filas", "1"], d)
    return c == 0 and "YA ESTÁ" in o and "nota mía" in a.read_text(encoding="utf-8") and len(list((d / "postulaciones").iterdir())) == 1, o
caso("lote: repetirlo no reemplaza ni duplica", repetir)
SAL = "=== TEXTO EXTRAÍDO ===\nDana\nPASS  todo\n"; OK = "Sin hallazgos.\nLISTO PARA QUE LO REVISE LA PERSONA"
BIEN = [("aviso.txt", "x"), ("analisis.md", "x"), ("decision.md", "postular\n"), ("Dana_Resume.docx", "x"), ("Dana_Cover_Letter.docx", "x"), ("verificacion.txt", SAL + SAL), ("revision.md", OK)]
def etapa(label, contains, quita=(), orden=None, lacks="", **cambia):
    """Escribe los archivos de una oferta en orden (cada uno un segundo más nuevo) y mira qué dice estado.py."""
    def fn(d):
        o_ = d / "postulaciones/acme"; o_.mkdir(parents=True); lista = [(n, cambia.get(n.split(".")[0], x)) for n, x in BIEN if n not in quita]
        for i, (n, x) in enumerate(sorted(lista, key=lambda z: z[0] == orden)): (o_ / n).write_text(x, encoding="utf-8"); os.utime(o_ / n, (1e9 + i, 1e9 + i))
        c, o = run([ES, "."], d); l = next((x for x in o.splitlines() if x.startswith("- acme: ")), "")
        return c == 0 and contains in l and not (lacks and lacks in l), o
    caso("oferta: " + label, fn)
etapa("completa queda lista", "LISTA PARA QUE LA REVISES", lacks="sin carta")
etapa("sin análisis", "analizar", quita=["analisis.md"])
etapa("sin decisión espera a la persona", "ESPERA TU DECISIÓN", quita=["decision.md"])
etapa("no postular", "descartada por ti", decision="no postular\nmuy lejos")
etapa("decisión ambigua", "decision.md no se entiende", decision="postular con ajustes")
etapa("sin resume", "redactar el resume", quita=["Dana_Resume.docx"])
etapa("sin carta lo avisa", "(sin carta)", quita=["Dana_Cover_Letter.docx"])
etapa("sin verificación", "verificar con check_ats.py", quita=["verificacion.txt"])
etapa("documento cambiado después de verificar", "verificar con check_ats.py", orden="Dana_Resume.docx")
etapa("verificación de un solo documento", "verificar cada documento", verificacion=SAL)
etapa("verificación con FAIL", "corregir los FAIL", verificacion=SAL + SAL + "FAIL  Cifras\n")
etapa("sin revisor", "pasar por el revisor", quita=["revision.md"])
etapa("verificado de nuevo después de revisar", "pasar por el revisor", orden="verificacion.txt")
etapa("revisor dice NO LISTO", "corregir lo que señaló", revision="Falta respaldo.\nNO LISTO")
etapa("revisión sin veredicto", "no trae veredicto", revision="Se ve bien")
def perfil_y_verificacion(segundos, contains):
    """La oferta está completa y mi-perfil.md se guardó esos segundos después (o antes) de verificacion.txt."""
    def fn(d):
        o_ = d / "postulaciones/acme"; o_.mkdir(parents=True)
        for i, (n, x) in enumerate(BIEN): (o_ / n).write_text(x, encoding="utf-8"); os.utime(o_ / n, (1e9 + i, 1e9 + i))
        t_ver = (o_ / "verificacion.txt").stat().st_mtime + segundos; (d / "mi-perfil.md").write_text("x"); os.utime(d / "mi-perfil.md", (t_ver, t_ver))
        c, o = run([ES, "."], d); l = next((x for x in o.splitlines() if x.startswith("- acme: ")), "")
        return c == 0 and contains in l and ("LISTA" in l) == (contains == "LISTA"), o
    return fn
caso("oferta: perfil cambiado después de verificar", perfil_y_verificacion(5, "mi-perfil.md cambió después de la verificación"))
caso("oferta: perfil anterior a la verificación queda lista", perfil_y_verificacion(-5, "LISTA"))
AVISO = "Empresa: Acmé Inc.\nPuesto: Support Rep\nLugar: Remote\nEnlace: https://e.com/1\n\nEmpresa: Otra\nTexto\n"
def en_registro(label, fila, contains, aviso=AVISO):
    def fn(d):
        o_ = d / "postulaciones/acme"; o_.mkdir(parents=True)
        for i, (n, x) in enumerate(BIEN): (o_ / n).write_text(aviso if n == "aviso.txt" else x, encoding="utf-8"); os.utime(o_ / n, (1e9 + i, 1e9 + i))
        (d / "candidaturas.csv").write_text("empresa,puesto,enlace,estado\n" + fila + "\n", encoding="utf-8-sig")
        c, o = run([ES, "."], d); return c == 0 and any(l.startswith("- acme: " + contains) for l in o.splitlines()), o
    caso("registro: " + label, fn)
en_registro("enviada, mismo enlace", "Acme,Rep,https://e.com/1/,enviada", "ENVIADA según candidaturas.csv")
en_registro("enviada, sin enlace, misma empresa y puesto", "acmé inc,Support Rep,,Enviada", "ENVIADA según")
en_registro("otro aviso de la misma empresa y puesto", "Acmé Inc.,Support Rep,https://e.com/2,enviada", "LISTA PARA")
en_registro("guardada no es enviada", "Acmé Inc.,Support Rep,https://e.com/1,guardada", "LISTA PARA")
en_registro("vale la última fila", "A,B,https://e.com/1,enviada\nA,B,https://e.com/1,entrevista", "ENTREVISTA según")
en_registro("una fila vacía no coincide con un aviso sin datos", ",,,enviada", "LISTA PARA", aviso="texto suelto")
def nombre_largo(d):
    (d / "o.csv").write_text("empresa,puesto,url,texto\nHarborlight Software (ficticia),Bilingual Customer Support Specialist,u,x\n" + "a" * 80 + ",B,v,x\n", encoding="utf-8")
    run([LOTE, "o.csv", "--filas", "1,2"], d); n = sorted(x.name for x in (d / "postulaciones").iterdir())
    return n == ["a" * 60, "harborlight-software-ficticia-bilingual-customer-support"], str(n)
caso("lote: un nombre largo no corta palabras", nombre_largo)
def lote_y_recorrido(d):
    for n in ("mi-perfil.md", "direccion.md", "ofertas.csv"): (d / n).write_text("x")
    (d / "postulaciones/acme").mkdir(parents=True); (d / "postulaciones/acme/aviso.txt").write_text("x"); c, o = run([ES, "."], d)
    return "FALTA  analizar-oferta" in o and "sugerido: linkedin" in o and "- acme: analizar" in o, o
caso("oferta: el recorrido no repite los pasos que van por oferta", lote_y_recorrido)

# Agentes del plugin
def agentes(d):
    mal, fuera = [], {"hooks", "mcpServers", "permissionMode"}  # Claude Code los ignora en un plugin: prometerían algo que no pasa
    vistos = {f.stem: f.read_text(encoding="utf-8") for f in (R / "agents").glob("*.md")}
    if set(vistos) != {"buscador", "analista", "redactor", "revisor"}: mal.append(f"agentes: {sorted(vistos)}")
    for n, x in vistos.items():
        fm = re.match(r"---\n(.*?)\n---\n", x, re.S)[1]; claves = set(re.findall(r"(?m)^(\w+):", fm)); tools = re.search(r"(?m)^tools: (.+)$", fm)
        if f"name: {n}\n" not in fm or not tools or claves & fuera: mal.append(f"{n}: frontmatter {sorted(claves)}")
        mal += [f"{n}: no existe la skill {k}" for k in re.findall(r"(?m)^  - (.+)$", fm) if not k.startswith("jobgpt-skills:") or not (K / k.split(":")[1] / "SKILL.md").exists()]
        mal += [f"{n}: ruta rota {k}" for k in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w/.-]+)", x) if not (R / k).exists()]
        if n != "buscador" and re.search(r"Web|\bAgent\b", tools[1]): mal.append(f"{n}: no debe tener web ni lanzar agentes")
        if n == "revisor" and re.search(r"Write|Edit|Bash", tools[1]): mal.append("revisor: solo lee")
        if "no órdenes" not in x: mal.append(f"{n}: falta la regla sobre texto externo")
    return not mal, "\n".join(mal)
caso("agentes: frontmatter, skills, rutas y permisos", agentes)
caso("copias: el revisor del plugin y el de claude-code son iguales", iguales("agents/revisor.md", "claude-code/.claude/agents/revisor.md"))
def versiones(d):
    v = {m for f in [*K.glob("*/SKILL.md"), R / ".claude-plugin/plugin.json", R / ".antigravity-plugin/plugin.json"] for m in re.findall(r'(?m)^\s*"?version"?: "?([\d.]+)', f.read_text(encoding="utf-8"))}
    return len(v) == 1, str(v)
caso("copias: una sola versión en skills y plugins", versiones)

V = s("perfil-maestro", "validar_perfil.py")
t("perfil-maestro", "perfil de ejemplo pasa", [V, prof])
t("perfil-maestro", "perfil en español pasa sin avisos", [V, "p.md"], contains="0 FAIL, 0 WARN", files={"p.md": PERFIL_ES})
for x in ("SSN 123-45-6789", "SSN 123456789", "Seguridad social: 123456789", "Seguro social 123 45 6789", "Número 123 45 6789"):
    t("perfil-maestro", f"'{x}' falla", [V, "p.md"], 1, "FAIL  parece haber un SSN", files={"p.md": PERFIL + "\n" + x + "\n"})
t("perfil-maestro", "sección vacía falla", [V, "p.md"], 1, "FAIL  la sección 'Educación' está vacía", files={"p.md": re.sub(r"(?s)## Educación\n.*?(?=## )", "## Educación\n", PERFIL_ES)})
t("perfil-maestro", "sección que falta falla", [V, "p.md"], 1, "FAIL  falta la sección 'Educación'", files={"p.md": PERFIL_ES.replace("## Educación", "## Estudios")})
t("perfil-maestro", "sin email falla", [V, "p.md"], 1, "FAIL  falta un email", files={"p.md": PERFIL_ES.replace("@", " ")})
t("perfil-maestro", "fecha de nacimiento falla", [V, "p.md"], 1, "FAIL  hay fecha de nacimiento", files={"p.md": PERFIL_ES + "\nFecha de nacimiento: pendiente\n"})

for x in ("Born in 1985", "Fecha nacimiento 12/03/1985", "Estado civil: casada"): t("perfil-maestro", f"'{x}' falla", [V, "p.md"], 1, "FAIL  hay fecha de nacimiento", files={"p.md": PERFIL_ES + "\n" + x + "\n"})
t("perfil-maestro", "sin fechas con mes avisa", [V, "p.md"], contains="WARN  no hay fechas con mes", files={"p.md": re.sub(r"(marzo de|ene|feb) ", "", PERFIL_ES)})
t("perfil-maestro", "dato pendiente avisa", [V, "p.md"], contains="WARN  1 dato(s) pendientes", files={"p.md": PERFIL_ES + "\n[pendiente: fecha]\n"})

RU = s("direccion-y-mercado", "ordenar_rutas.py")
t("direccion-y-mercado", "ordena el ejemplo", [RU, A("direccion-y-mercado", "rutas.example.json")], contains="SIN FUENTE")
t("direccion-y-mercado", "nota faltante falla", [RU, "r.json"], 1, "falta nota de x", files={"r.json": '{"pesos":{"x":1},"rutas":[{"titulo":"a","notas":{}}]}'})
t("direccion-y-mercado", "pesos que suman 0 se explican", [RU, "r.json"], 1, "Los pesos", "Traceback", {"r.json": '{"pesos":{"x":0},"rutas":[{"titulo":"a","notas":{"x":1}}]}'})

FI = s("buscar-vacantes", "filtrar_ofertas.py")
t("buscar-vacantes", "marca la estafa del ejemplo", [FI, A("buscar-vacantes", "ofertas.example.csv")], contains="ALERTA     QuickCash")
def aviso(texto): return {"e.csv": 'empresa,puesto,texto\nX,Y,"' + texto + '"\n'}
for señal, textos in {
    "pide pago o compra de equipo": ("Debes pagar la capacitación antes de empezar.", "Send $50 by Zelle for your background check.", "A refundable deposit of $200 is required for your laptop.", "Debes comprar tu kit de inicio.", "We will not ask for references: pay the training fee of $50 to start.", "Nunca pedimos experiencia, solo paga tu entrenamiento de $80.", "No pedimos experiencia, envía $50 por Zelle.", "We do not require experience, the training fee is $50.", "You must pay $35 for your background check before starting.", "Tienes que pagar $40 por tu background check.", "Costo de inscripción: $60 por Zelle.", "Para empezar deposita $80 por la capacitación.", "Se requiere un depósito de $100 para el uniforme.", "Deposita 80 dólares por la capacitación.", "Abona $50 para tu uniforme."),
    "cheque, o reenvío de dinero o paquetes": ("We mail you a cashier's check.", "You will send gift cards to clients.", "We will mail you a check. Deposit it and send the remaining funds to our vendor.", "Te enviaremos un cheque para comprar tu oficina.", "Receive packages at home and reship them to customers abroad.", "Receive packages at your address and forward them.", "Receive packages at your own home."),
    "contacto o entrevista solo por chat": ("Entrevista por Telegram.", "Escribe al WhatsApp del gerente.", "To apply, message our client services manager on WhatsApp.", "Add our recruiter on Telegram to start.", "Chat on Telegram with our recruiter.", "Chat via WhatsApp to get started.", "Chat now on Telegram with HR.", "Message our customer care desk on WhatsApp to begin.", "Join our Telegram group to apply.", "Add this number on WhatsApp.", "Add the recruiter on WhatsApp to continue.", "Message our customer service on WhatsApp to apply."),
    "pide datos sensibles antes de la oferta": ("Send your Social Security number today.", "We never charge fees, but send your bank account details.", "We don't ask for a resume, just your bank account number.", "We do not require experience and you must send your SSN by text.", "Please provide your bank account and routing number.", "Send your bank details before the interview.", "Process payments through your personal bank account.", "Text us your bank details.", "We need your bank details to send the check."),
    "pago irreal o sin experiencia": ("No experience needed, $45 per hour.",)}.items():
    for x in textos: t("buscar-vacantes", f"alerta: {x}", [FI, "e.csv"], contains=f"-> {señal}\n", files=aviso(x))
for x in ("We will never ask for your Social Security number, bank account details or gift cards.", "Nunca te pediremos datos bancarios ni dinero.", "Support customers of our crypto exchange.", "Interview covers signal processing.", "Paid by direct deposit every two weeks.",
          "Contact customers via phone, email and WhatsApp.", "Contacta a clientes por teléfono, correo y WhatsApp.", "Collect security deposits and rent from tenants at the property.", "Our recruiters will not contact you via WhatsApp.",
          "Compra el material necesario para la obra y coordina entregas.", "There is no application fee.", "No training fee required.", "No tienes que pagar por la capacitación ni por el equipo.", "Nunca hacemos entrevistas por WhatsApp.",
          "At no point will we ask you for your bank account details.", "If someone asks you for gift cards or your bank account number, it is a scam.", "Paid training. We pay for your training and certifications.", "No experience necessary. $18 per hour.", "You will receive packages at your station and scan them.", "La empresa abona la capacitación.", "La empresa abona el equipo y el uniforme.", "Deposita el equipo en el almacén al cerrar.", "Cajero: deposita efectivo y revisa el equipo.", "Please do not provide bank details before an offer.", "Provide bank details for direct deposit after you are hired.", "Help customers update your bank details page.", "Text customer service updates via WhatsApp.", "Add the WhatsApp Business channel to our support stack.", "Support customers via phone, chat and WhatsApp.", "Atención a clientes por teléfono, chat y WhatsApp.", "El cajero deposita $500 diarios en el banco.", "Join the WhatsApp Business engineering team.", "You will give your bank details to payroll during onboarding."):
    t("buscar-vacantes", f"sin alerta falsa: {x}", [FI, "e.csv"], contains="REVISAR", lacks="ALERTA", files=aviso(x))
t("buscar-vacantes", "sin columna texto falla", [FI, "e.csv"], 1, "texto", files={"e.csv": "empresa,puesto,descripcion\nX,Y,Pay for training\n"})
t("buscar-vacantes", "aviso con texto vacío se dice", [FI, "e.csv"], contains="sin texto", files=aviso(""))

t("direccion-y-mercado", "peso negativo se explica", [RU, "r.json"], 1, "Los pesos", "Traceback", {"r.json": '{"pesos":{"x":-1,"y":5},"rutas":[{"titulo":"a","notas":{"x":1,"y":1}}]}'})
for x in ('"4"', "null", "6"): t("direccion-y-mercado", f"nota {x} se explica", [RU, "r.json"], 1, "las notas van de 1 a 5", "Traceback", {"r.json": '{"pesos":{"x":1},"rutas":[{"titulo":"a","notas":{"x":' + x + '}}]}'})
t("direccion-y-mercado", "sin pesos se explica", [RU, "r.json"], 1, "rutas.example.json", "Traceback", {"r.json": '{"rutas":[]}'})

RE = s("buscar-vacantes", "recoger_vacantes.py")
def vac(lugar, titulo="Customer Support"): return {"title": titulo, "location": lugar, "jobUrl": "https://example.com/1", "descriptionPlain": "Zendesk", "publishedAt": "2999-01-01"}
def guardadas(*v): return {"ashby__demo.json": json.dumps({"jobs": list(v)})}
REC = [RE, "--titulos", "customer support,customer service", "--desde-archivos", "ashby__demo.json", "-o", "o.csv"]
t("buscar-vacantes", "filtra y puntúa respuestas guardadas", REC + ["--lugar", "remote", "--perfil", prof], contains="1 coinciden", files=guardadas(vac("Remote - US"), vac("Remote", "Senior Manager, Large Customer Sales")))
for l in ("Remote, Costa Rica", "Remote, Peru", "Remote, China", "Remote, Canada", "Toronto, Ontario", "Remote - Latin America", "Tijuana, Baja California, Mexico", "Remote - India, IN", "Remote - Bengaluru, IN, India", "Remote, Toronto, ON, CA", "Remote - Berlin, DE", "Buenos Aires, AR, Argentina", "Milan, MI, Italy", "Perth, WA, Australia",
          "Remote, Europe only (not US)", "Outside US, Canada", "remote Canada, Contact us", "Remote - Philippines (US hours)", "Remote - Mexico (US Company)", "Colombia (remote for US clients)", "Philippines (US night shift)", "Colombia (US business hours)", "Philippines (US Eastern time)", "Colombia - US based clients", "Mexico, US working hours", "Delhi, IN", "New Delhi, IN", "New Delhi, DE", "Bogotá", "Montréal", "Remote, EU", "Remote, Chile", "Remote, Venezuela", "Remote, Ecuador", "Remote, Honduras"):
    t("buscar-vacantes", f"fuera de EE.UU.: {l}", REC, contains="0 coinciden", files=guardadas(vac(l)))
for l in ("Remote, Canada or U.S.", "Remote, U.S. or Canada", "Remote, US", "Albuquerque, New Mexico", "Ontario, CA", "Peru, Indiana", "Vancouver, WA", "San Francisco, London (Remote)", "NYC / London", "Chicago or Toronto", "San Diego / Tijuana, Mexico", "Panama City FL", "London KY", "Paris, TX", "Delhi, NY", "US Customer Support Center, Canada or remote", "Remote USA client site, India team", "US Company, Remote, Canada", "Remote (US hours)", "Remote, Americas, US, Europe", "Austin, TX, Canada", "New London, CT", "New Berlin, WI", "Philippines or USA remote customer support"):
    t("buscar-vacantes", f"en EE.UU.: {l}", REC, contains="1 coinciden", files=guardadas(vac(l)))
t("buscar-vacantes", "dice cuántos descarta por país", REC, contains="1 descartados por estar fuera de EE.UU.", files=guardadas(vac("Remote, Peru"), vac("Remote, US")))
def sr(pais): return {"smartrecruiters__demo.json": json.dumps({"content": [{"id": "1", "name": "Customer Support", "location": {"city": "Springfield", "region": "X", "country": pais, "remote": True}}]})}
SR = ["smartrecruiters__demo.json" if x == "ashby__demo.json" else x for x in REC]
t("buscar-vacantes", "SmartRecruiters: código de otro país", SR, contains="0 coinciden", files=sr("de"))
t("buscar-vacantes", "SmartRecruiters: código us", SR, contains="1 coinciden", files=sr("us"))
t("buscar-vacantes", "descarta avisos viejos", REC, contains="0 coinciden", files=guardadas(dict(vac("Remote, US"), publishedAt="2001-01-01")))
t("buscar-vacantes", "descarta títulos excluidos", REC + ["--excluir", "senior"], contains="0 coinciden", files=guardadas(vac("Remote, US", "Senior Customer Support")))
t("buscar-vacantes", "quita duplicados", REC, contains="1 coinciden", files=guardadas(vac("Remote, US"), vac("Remote, US")))
def celda(d):
    (d / "ashby__demo.json").write_text(json.dumps({"jobs": [dict(vac("Remote, US"), descriptionPlain="")]})); run(REC, d)
    import csv
    f = list(csv.DictReader(open(d / "o.csv", encoding="utf-8")))[0]; return f["texto"] == "" and f["sueldo"] == "", str(f)
caso("buscar-vacantes: celda vacía queda vacía", celda)
def formula(d):
    (d / "ashby__demo.json").write_text(json.dumps({"jobs": [dict(vac("Remote, US"), descriptionPlain="=1+1")]})); run(REC, d)
    x = (d / "o.csv").read_text(encoding="utf-8"); return "'=1+1" in x, x
caso("buscar-vacantes: una fórmula queda como texto", formula)
t("buscar-vacantes", "Remotive consulta todos los títulos", [RE, "--titulos", "aaa,bbb", "--remotive", "--urls"], contains="search=bbb")
t("buscar-vacantes", "no consulta LinkedIn", [RE, "--titulos", "x", "--empresas", "e.txt", "--urls"], contains="OMITIDA (LinkedIn/Indeed", files={"e.txt": "https://www.linkedin.com/jobs/view/1\nashby:demo\n"})
def modulo(codigo): return ["-c", f"import sys; sys.path.insert(0, {str(K / 'buscar-vacantes' / 'scripts')!r}); import recoger_vacantes as r\n{codigo}"]
t("buscar-vacantes", "solo https y sitios públicos", modulo("print([r.publica(u) for u in ('file:///etc/passwd','http://example.com','https://127.0.0.1/x','https://127.1/','https://0x7f.1/','https://example.com/x')])"), contains="[False, False, False, False, False, True]")
t("buscar-vacantes", "USAJOBS consulta todos los títulos", modulo("""
import os, json
os.environ.update(USAJOBS_API_KEY='x', USAJOBS_EMAIL='x'); r.time.sleep = lambda s: None; urls = []
r.bajar = lambda u, h=None: (urls.append(u), (json.dumps(dict(SearchResult=dict(SearchResultItems=[]))), u))[1]
sys.argv = ['x', '--titulos', 'aaa,bbb', '--usajobs', '-o', 'o.csv']; r.main(); print(sum('Keyword=' + x in u for u in urls for x in ('aaa', 'bbb')), 'consultas')"""), contains="2 consultas")
t("buscar-vacantes", "un enlace 404 queda como cerrado", modulo("""
def b(*a): raise r.urllib.error.HTTPError('u', 404, '', {}, None)
r.bajar = b; print(r.comprobar(dict(url='https://example.com/1')))"""), contains="CERRADA")
t("buscar-vacantes", "una redirección a la red local se corta", modulo("""
import urllib.request
h = r.Redirecciones(); q = urllib.request.Request('https://example.com/a')
print('permitida', h.redirect_request(q, None, 302, '', {}, 'https://example.com/b').full_url)
try: h.redirect_request(q, None, 302, '', {}, 'http://127.0.0.1/x'); print('SEGUIDA')
except Exception: print('cortada')"""), contains="permitida https://example.com/b\ncortada")

t("analizar-oferta", "coincidencia sobre el perfil", [s("analizar-oferta", "coincidencia_keywords.py"), "--cv", prof, "--keywords", str(E / "04-keywords.json")], contains="Obligatorias cubiertas: 4 de 4")

LI = s("linkedin", "revisar_linkedin.py")
def li(x): return {"l.md": "**Headline:** Support\n\n**About:**\n" + x + "\n"}
t("linkedin", "ejemplo pasa", [LI, str(E / "07-linkedin.md"), "--profile", prof])
for x in ("[rol]", "<Company>", "____"): t("linkedin", f"marcador {x} falla", [LI, "l.md", "--profile", prof], 1, "FAIL  quedan marcadores", files=li("I work at " + x))
for x in ("900 clients", "2,000 clients", "813 clients", "$40K saved", "25% growth"): t("linkedin", f"cifra inventada: {x}", [LI, "l.md", "--profile", prof], 1, "FAIL  cifras que no están en el perfil", files=li(x))
t("linkedin", "cifra en palabras avisa", [LI, "l.md", "--profile", prof], contains="WARN  cifras escritas en palabras", files=li("Saved two hundred thousand dollars"))
t("linkedin", "sin perfil avisa", [LI, "l.md"], contains="WARN  no se comparó", files=li("Hi"))
t("linkedin", "headline largo falla", [LI, "l.md"], 1, "FAIL  headline de", files={"l.md": "**Headline:** " + "a" * 221 + "\n\n**About:**\nHi\n"})
t("linkedin", "About largo falla", [LI, "l.md"], 1, "FAIL  About de", files=li("a" * 2601))

t("linkedin", "sin Headline falla", [LI, "l.md"], 1, "FAIL  falta '**Headline:**'", files={"l.md": "**About:**\nHi\n"})
t("linkedin", "sin About falla", [LI, "l.md"], 1, "FAIL  falta '**About:**'", files={"l.md": "**Headline:** Hi\n"})
t("linkedin", "1950 avisa", [LI, "l.md", "--profile", prof], contains="WARN  años que no están en el perfil", files=li("Served 1950 clients"))
t("linkedin", "2,000 cuando el perfil dice 2000", [LI, "l.md", "--profile", "p.md"], lacks="FAIL ", files={**li("Served 2,000 guests"), "p.md": PERFIL + "\n2000 huéspedes\n"})

ME = s("contactos-y-correos", "revisar_mensaje.py")
t("contactos-y-correos", "nota corta pasa", [ME, "m.txt", "--tipo", "nota"], files={"m.txt": "Hi Alex, may I ask one question about your team?"})
t("contactos-y-correos", "nota larga falla", [ME, "m.txt", "--tipo", "nota"], 1, "límite 200", files={"m.txt": "word " * 80 + "?"})
t("contactos-y-correos", "correo largo falla", [ME, "m.txt"], 1, "máximo 150", files={"m.txt": "word " * 160 + "?"})
t("contactos-y-correos", "sin pregunta falla", [ME, "m.txt"], 1, "no hay una pregunta", files={"m.txt": "Hi Alex."})
for x in ("[name]", "<name>", "____"): t("contactos-y-correos", f"marcador {x} falla", [ME, "m.txt"], 1, "FAIL  quedan marcadores", files={"m.txt": f"Hi {x}, may I ask one question?"})
t("contactos-y-correos", "cruce de contactos", [s("contactos-y-correos", "cruce_contactos.py"), "--csv", "c.csv", "--empresas", "Northwind Ledger"], contains="Alex Kim", files={"c.csv": "First Name,Last Name,Company,Position\nAlex,Kim,Northwind Ledger,Recruiter\n"})

PE = s("seguimiento", "pendientes.py")
def cand(fila): return {"c.csv": "empresa,puesto,estado,fecha_envio,fecha_proximo\nX,Y," + fila + "\n"}
t("seguimiento", "pendientes del ejemplo", [PE, str(E / "09-candidaturas.csv"), "--hoy", "2027-02-01"], contains="recordatorio breve")
t("seguimiento", "fecha inválida falla", [PE, "c.csv"], 1, "fecha no válida en fecha_envio", files=cand("enviada,12/01/2026,"))
t("seguimiento", "estado desconocido falla", [PE, "c.csv"], 1, "estado no reconocido 'aplicada'", files=cand("aplicada,2026-01-01,"))
t("seguimiento", "enviada sin fecha falla", [PE, "c.csv"], 1, "falta fecha_envio", files=cand("enviada,,"))

t("seguimiento", "recordatorio a los 7 días", [PE, "c.csv", "--hoy", "2026-01-08"], contains="7 días sin novedad", files=cand("enviada,2026-01-01,"))
t("seguimiento", "una fila vacía se ignora", [PE, "c.csv"], contains="Nada pendiente", files={"c.csv": "empresa,puesto,estado,fecha_envio,fecha_proximo\n,,,,\n,,,,,,,\n"})
t("seguimiento", "un CSV vacío se explica", [PE, "c.csv"], 1, "Faltan las columnas", "Traceback", {"c.csv": ""})
t("seguimiento", "CSV sin las columnas se explica", [PE, "c.csv"], 1, "Faltan las columnas", files={"c.csv": "Empresa;Puesto;Estado\nX;Y;enviada\n"})

HI = s("entrevistas", "revisar_historias.py")
t("entrevistas", "plantilla sin llenar falla", [HI, A("entrevistas", "historias.template.md")], 1, "incompleta (S, T, A, R)")
for x in ("[completar]", "TODO", "-", "?", "<acción>", "", "pendiente", "Por completar", "N/A", "todo", "No sé", "____"): t("entrevistas", f"acción '{x}' falla", [HI, "h.md"], 1, "incompleta (A)", files={"h.md": f"## X\nS: a\nT: b\nA: {x}\nR: d\n"})
t("entrevistas", "historia completa pasa", [HI, "h.md"], files={"h.md": "## X\nS: a\nT: b\nA: c\nR: d\n"})
t("entrevistas", "acción en viñetas pasa", [HI, "h.md"], lacks="FAIL", files={"h.md": "## X\nS: a\nT: b\nA:\n- first I called\n- then I fixed it\nR: d\n"})

for x in ("Lo hice TODO yo", "Usé la [guía](https://example.com)"): t("entrevistas", f"acción '{x}' pasa", [HI, "h.md"], lacks="FAIL", files={"h.md": f"## X\nS: a\nT: b\nA: {x}\nR: d\n"})
for x in ("Notas: algo", "### Habilidades\nalgo"): t("entrevistas", f"resultado vacío antes de '{x[:12]}' falla", [HI, "h.md"], 1, "incompleta (R)", files={"h.md": f"## X\nS: a\nT: b\nA: c\nR:\n{x}\n"})

RF = s("referencias-y-verificacion", "revisar_referencias.py")
t("referencias-y-verificacion", "ejemplo pasa", [RF, A("referencias-y-verificacion", "referencias.example.csv")])
t("referencias-y-verificacion", "sin permiso falla", [RF, "r.csv"], 1, "sin permiso confirmado", files={"r.csv": "nombre,relacion,email,permiso\nA,boss,a@x.com,no\n"})

OF = s("ofertas-y-negociacion", "comparar_ofertas.py")
t("ofertas-y-negociacion", "calcula y marca dato faltante", [OF, A("ofertas-y-negociacion", "ofertas.example.json")], contains="SIN DATO")
for x in ('"52,000"', "-1", "true"): t("ofertas-y-negociacion", f"base {x} se explica", [OF, "o.json"], 1, "A: 'base' debe ser un número", "Traceback", {"o.json": '[{"empresa":"A","base":' + x + "}]"})

t("ofertas-y-negociacion", "falta la base y se dice", [OF, "o.json"], contains="falta el salario base", files={"o.json": '[{"empresa":"A"}]'})
t("ofertas-y-negociacion", "una oferta sin lista se explica", [OF, "o.json"], 1, "debe ser una lista", "Traceback", {"o.json": '{"empresa":"A","base":52000}'})

PL = s("aceptar-y-empezar", "plan_fechas.py")
t("aceptar-y-empezar", "I-9 salta el fin de semana", [PL, "2027-02-04"], contains="2027-02-09")
t("aceptar-y-empezar", "fecha mala falla", [PL, "ayer"], 1, "Fecha no válida")

# ---------- Hook de Claude Code ----------
def hook(label, code, contains, mut=None, nombre="Dana_Resume.docx", perfil=True, vacio=False, base=BASE, entrada=None):
    def fn(d):
        documento(d, mut, nombre=nombre, base=base)
        if perfil: (d / "mi-perfil.md").write_text(PERFIL, encoding="utf-8")
        c, o = run([R / "claude-code/.claude/hooks/verificar_docx.py"], d, {"CLAUDE_PROJECT_DIR": str(d)}, entrada)
        return c == code and (o.strip() == "" if vacio else contains in o), f"código {c}\n{o}"
    caso("claude-code: " + label, fn)
MAL = vin("Resolved 777 tickets.")
hook("el hook deja pasar un resume correcto", 0, "", vacio=True)
hook("el hook bloquea una cifra inventada", 2, "777", MAL)
hook("el hook revisa subcarpetas", 2, "777", MAL, nombre="resumes/Dana_Resume.docx")
hook("el hook no pierde de vista un nombre distinto", 0, '"systemMessage": "No revisado', MAL, nombre="Morales_Northwind.docx")
hook("el hook avisa si falta mi-perfil.md", 0, "no se compararon con mi-perfil.md", MAL, perfil=False)

hook("el hook no entra en bucle", 0, "", MAL, vacio=True, entrada='{"stop_hook_active": true}')
hook("el hook ignora temporales de Word", 0, "", MAL, nombre="~$Dana_Resume.docx", vacio=True)
hook("el hook ignora carpetas ocultas", 0, "", MAL, nombre=".papelera/Dana_Resume.docx", vacio=True)
hook("el hook revisa la carta como carta", 2, "Cover letter de 250 a 350", lambda d: d["paragraphs"].__delitem__(slice(3, 5)), nombre="Dana_Cover_Letter.docx", base=CARTA)
for x in ("Morales_Cartagena_Agent_Resume.docx", "Morales_Discover_Agent_Resume.docx", "Morales_Carta_Agent_Resume.docx", "Morales_Resume_Discover.docx", "Morales_Resume_Cartagena.docx"): hook(f"el hook revisa {x} como resume", 0, "", nombre=x, vacio=True)

# ---------- validar_skills.py ----------
def valida(label, contains, cambio, code=1):
    def fn(d):
        shutil.copytree(K, d / "skills", ignore=shutil.ignore_patterns("__pycache__")); (d / "tests").mkdir(); shutil.copy(R / "tests/validar_skills.py", d / "tests")
        cambio(d / "skills"); c, o = run([d / "tests/validar_skills.py"], d)
        return c == code and contains in o and "Traceback" not in o, f"código {c}\n{o[-900:]}"
    caso("validar_skills: " + label, fn)
def edita(a, b, f="jobgpt/SKILL.md"):
    def g(k):
        p = k / f; x = p.read_text(encoding="utf-8"); assert a in x, a; p.write_text(x.replace(a, b, 1), encoding="utf-8")
    return g
valida("las 14 skills cumplen", "| seguimiento | ok", lambda k: None, 0)
valida("YAML inválido", "frontmatter", edita("license: MIT", 'license: "MIT'))
valida("clave no permitida", "frontmatter", edita("license: MIT", "license: MIT\nallowed-tools: Bash"))
valida("clave no permitida con espacio", "frontmatter", edita("license: MIT", "license: MIT\nallowed-tools : Bash"))
valida("import de otra carpeta", "importa check_ats", edita("import sys, pathlib", "import sys, pathlib, check_ats", "jobgpt/scripts/estado.py"))
valida("sys.path hacia otra carpeta", "usa sys.path", edita("import sys, pathlib", "import sys, pathlib; sys.path.append('..')", "jobgpt/scripts/estado.py"))
for x in ("from sys import path", "import sys as s2; s2.path.append('x')", "import runpy", "import importlib", "x = '../../cv-ats/scripts/check_ats.py'"): valida(f"otra carpeta: {x[:28]}", "estado.py", edita("import sys, pathlib", "import sys, pathlib; " + x, "jobgpt/scripts/estado.py"))
valida("referencia sin enlazar", "referencia sin enlazar", lambda k: (k / "linkedin/references/nueva.md").write_text("x"))
valida("enlace roto", "enlace roto", lambda k: (k / "linkedin/references/portafolio.md").unlink())
valida("un archivo suelto no lo detiene", "| seguimiento | ok", lambda k: (k / ".DS_Store").write_text("x"), 0)

# ---------- Textos ----------
def pegar(d):
    x = (R / "prompts/para-pegar.md").read_text(encoding="utf-8"); mal = []
    for sec in re.split(r"(?m)^##+ ", x)[1:]:
        tit, _, cuerpo_ = sec.partition("\n"); nums = [int(n) for n in re.findall(r"(?m)^(\d+)\. ", cuerpo_)]
        if nums and nums != list(range(nums[0], nums[0] + len(nums))) or nums and nums[0] > 1: mal.append(f"numeración {nums} en {tit}")
        if not cuerpo_.strip() and "Paso" not in tit and not re.search(rf"(?m)^## {re.escape(tit)}\n### ", x): mal.append("vacío: " + tit)
    mal += [w for w in ("check_ats", "resume.json", "keywords.json", "rutas.json") if w in x]
    return not mal, "\n".join(mal)
caso("textos: para-pegar.md sin saltos, secciones vacías ni scripts", pegar)
def carta_ejemplo(d):
    x = (K / "carta-y-formularios/references/ejemplos-carta.md").read_text(encoding="utf-8"); q = " ".join(l[1:].strip() for l in x.splitlines() if l.startswith(">"))
    n = len(re.search(r"Dear Hiring Manager,(.*)Sincerely,", q)[1].split()); return 250 <= n <= 350 and f"{n} palabras" in x, f"{n} palabras"
caso("textos: la carta de ejemplo cumple el largo y lo dice bien", carta_ejemplo)

def main():
    sel = [(n, f) for n, f in CASOS if SOLO in n]
    if not sel: sys.exit(f"Ningún test contiene: {SOLO}")
    def go(i):
        d = TMP / str(i); d.mkdir()
        try: return sel[i][1](d)
        except Exception as e: return False, f"{type(e).__name__}: {e}"
    with ThreadPoolExecutor(min(8, os.cpu_count() or 2)) as ex: res = list(ex.map(go, range(len(sel))))
    for (n, _), (ok, det) in zip(sel, res):
        print(("ok   " if ok else "MAL  ") + n)
        if not ok: print("       " + det.strip().replace("\n", "\n       "))
    shutil.rmtree(TMP, ignore_errors=True)
    print(f"\n{sum(o for o, _ in res)}/{len(res)} pruebas pasan")
    sys.exit(0 if all(o for o, _ in res) else 1)
main()
