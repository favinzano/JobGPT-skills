#!/usr/bin/env python3
"""Comprueba cada skill contra las reglas de la guía oficial de Anthropic que se pueden medir. Uso: python3 tests/validar_skills.py"""
import ast, pathlib, re, sys
R = pathlib.Path(__file__).resolve().parent.parent / "skills"; bad = 0
PERMITIDAS = {"name", "description", "license", "compatibility", "metadata"}
def frontmatter(fm):
    """Acepta solo el YAML sencillo que usan estas skills: 'clave: valor' y un nivel de sangría bajo metadata. Devuelve los errores."""
    err, vistas, padre = [], set(), ""
    for l in fm.splitlines():
        m = re.fullmatch(r"(  )?([A-Za-z][\w-]*):(?: (.*))?", l)
        if not m: err.append(f"línea no válida: {l[:40]}"); continue
        sub, k, v = m[1], m[2], (m[3] or "").strip()
        if not sub: padre = k
        if (sub and padre != "metadata") or (not sub and k not in PERMITIDAS): err.append("clave no permitida " + k)
        if (bool(sub), k) in vistas: err.append("clave repetida " + k)
        vistas.add((bool(sub), k))
        if not v and k != "metadata": err.append("sin valor " + k)
        if v[:1] in ('"', "'"): bien = re.fullmatch(r'"(?:[^"\\]|\\.)*"|\'(?:[^\']|\'\')*\'', v)
        else: bien = not re.search(r"^[\[\]{}&*!|>%@`#,?-]|: | #|:$", v)
        if not bien: err.append("valor mal escrito en " + k)
    return err
def imports(d):
    """Cada skill se sube sola: sus scripts solo usan la biblioteca estándar, pypdf (opcional) o archivos de su propia carpeta."""
    err = []
    for f in sorted(d.glob("scripts/**/*.py")):
        try: arbol = ast.parse(f.read_text(encoding="utf-8"))
        except SyntaxError: err.append(f"{f.name} no compila"); continue
        propios = {x.stem for x in f.parent.glob("*.py")}
        alias = {a.asname or a.name for n in ast.walk(arbol) if isinstance(n, ast.Import) for a in n.names if a.name == "sys"}
        for n in ast.walk(arbol):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or "." * n.level] if isinstance(n, ast.ImportFrom) else []
            err += [f"{f.name} importa {x}" for x in mods if x.split(".")[0] not in (sys.stdlib_module_names | propios | {"pypdf"}) - {"runpy", "importlib"}]
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith("../"): err.append(f"{f.name} usa una ruta de otra carpeta")
            if isinstance(n, ast.Attribute) and n.attr == "path" and isinstance(n.value, ast.Name) and n.value.id in alias or isinstance(n, ast.ImportFrom) and n.module == "sys" and any(a.name in ("path", "*") for a in n.names): err.append(f"{f.name} usa sys.path")
    return err
print("| Skill | frontmatter y nombre | descripción (car.) | SKILL.md (líneas) | scripts | assets | references | ejemplo y errores | resultado |\n|---|---|---|---|---|---|---|---|---|")
for d in sorted(x for x in R.iterdir() if x.is_dir() and not x.name.startswith((".", "__"))):
    if not (d / "SKILL.md").exists(): bad += 1; print(f"| {d.name} | MAL | | | | | | | falta SKILL.md |"); continue
    t = (d / "SKILL.md").read_text(encoding="utf-8"); p = []
    m = re.match(r"---\n(.*?)\n---\n", t, re.S); fm = m[1] if m else ""
    name = (re.search(r"(?m)^name: (.+)$", fm) or [0, ""])[1]
    desc = (re.search(r'(?m)^description: "?(.*?)"?$', fm) or [0, ""])[1]
    if name != d.name or not re.fullmatch(r"[a-z0-9-]{1,64}", name) or re.search("claude|anthropic", name): p.append("nombre")
    if (e := frontmatter(fm) or (["signos < >"] if re.search("[<>]", fm) else [])) or not fm: p.append("frontmatter: " + ", ".join(e or ["falta"]))
    p += imports(d)
    if not (0 < len(desc) <= 1024) or "Usar cuando" not in desc: p.append("descripción")
    n = len(t.splitlines())
    if n > 500 or len(t.split()) > 5000: p.append("largo")
    if (d / "README.md").exists(): p.append("README dentro")
    for ref in re.findall(r"\]\((references/[^)]+)\)|`((?:scripts|assets)/[\w.-]+)`", t):
        x = ref[0] or ref[1]
        if not (d / x).exists(): p.append("enlace roto " + x)
    refs = list((d / "references").glob("*.md")) if (d / "references").is_dir() else []
    for r in refs:
        if f"references/{r.name}" not in t: p.append("referencia sin enlazar " + r.name)
        x = r.read_text(encoding="utf-8")
        if len(x.splitlines()) > 100 and "**Contenido:**" not in x: p.append("sin índice " + r.name)
    ns, na = (len([x for x in (d / k).glob("*") if x.is_file() and not x.name.startswith(".")]) if (d / k).is_dir() else 0 for k in ("scripts", "assets"))
    ex = "## Ejemplo" in t and "## Si algo falla" in t
    if not ns or not na or not ex: p.append("falta script, asset o ejemplo")
    bad += bool(p)
    print(f"| {d.name} | {'ok' if 'nombre' not in p and not any(x.startswith('frontmatter') for x in p) else 'MAL'} | {len(desc)} | {n} | {ns} | {na} | {len(refs)} | {'sí' if ex else 'no'} | {'cumple' if not p else '; '.join(p)} |")
sys.exit(1 if bad else 0)
