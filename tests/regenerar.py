#!/usr/bin/env python3
"""Regenera los zips, las salidas de ejemplo/ y la tabla de GUIA.md a partir de skills/. Sin red.
Uso: python3 tests/regenerar.py            escribe
     python3 tests/regenerar.py --comprobar  solo compara; sale con 1 si algo está desactualizado"""
import io, os, pathlib, re, subprocess, sys, tempfile, zipfile
R = pathlib.Path(__file__).resolve().parent.parent; K, E = R / "skills", R / "ejemplo"
COMPROBAR = "--comprobar" in sys.argv
def archivos(d): return sorted(p for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts and not any(x.startswith(".") for x in p.relative_to(d).parts))
def corre(script, *args): return subprocess.run([sys.executable, "-B", str(K / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8", check=True).stdout
def contenido(datos):
    try:
        with zipfile.ZipFile(io.BytesIO(datos)) as z: return {n: z.read(n) for n in z.namelist()}
    except zipfile.BadZipFile: return datos
def zipear(rutas, base):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for p in rutas:  # fecha fija: el mismo contenido da siempre el mismo zip
            i = zipfile.ZipInfo(p.relative_to(base).as_posix(), (2026, 1, 1, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16
            z.writestr(i, p.read_bytes())
    return b.getvalue()

salida = {R / "dist/skills" / f"{d.name}.zip": zipear(archivos(d), K) for d in sorted(K.iterdir()) if (d / "SKILL.md").exists()}
todo = zipear([R / ".claude-plugin/plugin.json", R / "LICENSE"] + archivos(K), R)
salida[R / "dist/jobgpt-skills.zip"] = salida[R / "zips/empezar.zip"] = todo  # empezar.zip: misma descarga, para enlaces antiguos
with tempfile.TemporaryDirectory() as tmp:
    perfil = E / "01-mi-perfil.md"
    for datos, docx, txt, extra in (("05-resume.json", "Dana_Morales_Resume.docx", "05-verificacion-ats.txt", []), ("06-cover.json", "Dana_Morales_Cover_Letter.docx", "06-verificacion-carta.txt", ["--letter"])):
        d = pathlib.Path(tmp) / docx
        corre("cv-ats/scripts/build_resume.py", E / datos, "-o", d); salida[E / docx] = d.read_bytes()
        salida[E / txt] = corre("cv-ats/scripts/check_ats.py", d, "--profile", perfil, *extra).encode()
    salida[E / "04-keywords.md"] = corre("analizar-oferta/scripts/coincidencia_keywords.py", "--cv", pathlib.Path(tmp) / "Dana_Morales_Resume.docx", "--keywords", E / "04-keywords.json").encode()
guia = (R / "GUIA.md").read_text(encoding="utf-8")  # la tabla por skill es la salida del validador
tabla = subprocess.run([sys.executable, "-B", str(R / "tests/validar_skills.py")], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout.strip()
salida[R / "GUIA.md"] = re.sub(r"(?s)\| Skill \|.*?(?=\n\n## Qué significa)", lambda _: tabla, guia, count=1).encode()
viejos = [p for p, b in salida.items() if not p.exists() or contenido(p.read_bytes()) != contenido(b)]
sobran = [p for p in (R / "dist/skills").glob("*.zip") if p not in salida]
for p in viejos + sobran: print("DESACTUALIZADO " if COMPROBAR else "sobra, bórralo a mano " if p in sobran else "escrito ", p.relative_to(R))
if not COMPROBAR:
    for p in viejos: p.write_bytes(salida[p])
print(f"{len(salida)} archivos, {len(viejos)} con cambios")
sys.exit(1 if COMPROBAR and viejos + sobran else 0)
