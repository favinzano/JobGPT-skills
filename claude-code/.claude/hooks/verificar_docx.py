#!/usr/bin/env python3
"""Hook Stop: no deja que Claude termine si un resume o carta .docx de la carpeta (o sus subcarpetas) tiene FAIL. Sin red.
Compara texto con mi-perfil.md: no prueba que un dato sea verdad."""
import json, os, pathlib, re, subprocess, sys
try: data = json.load(sys.stdin)
except Exception: data = {}
if data.get("stop_hook_active"): sys.exit(0)  # ya se le devolvió una vez: evita un bucle
root = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".")
check = pathlib.Path(__file__).with_name("check_ats.py")
perfil = root / "mi-perfil.md"
errores, avisos = [], []
for doc in sorted(root.rglob("*")):
    if doc.suffix.lower() != ".docx" or doc.name.startswith("~$") or any(p.startswith(".") for p in doc.relative_to(root).parts): continue
    nombre = str(doc.relative_to(root))
    # la última palabra decide: en 'Morales_Cartagena_Agent_Resume.docx' la empresa no lo convierte en carta
    tipo = re.findall(r"cover.?letter|(?<![a-z])(?:cover|carta)(?![a-z])|resume", doc.stem.lower())
    carta = bool(tipo) and tipo[-1] != "resume"
    if not tipo:
        avisos.append(f"No revisado (el nombre no dice resume, cover ni carta): {nombre}")
        continue
    args = [sys.executable, str(check), str(doc)] + (["--letter"] if carta else []) + (["--profile", str(perfil)] if perfil.exists() else [])
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not perfil.exists(): avisos.append(f"{nombre}: se revisó el formato, pero los datos no se compararon con mi-perfil.md porque no existe")
    if r.returncode:
        fallos = [l for l in r.stdout.splitlines() if l.startswith("FAIL")] or [r.stderr.strip()[-300:]]
        errores.append(nombre + ":\n" + "\n".join(fallos))
if errores:
    print("La verificación falló. Corrige y vuelve a generar, o explica a la persona qué queda mal.\n" + "\n".join(errores + avisos), file=sys.stderr)
    sys.exit(2)
if avisos: print(json.dumps({"systemMessage": "\n".join(avisos)}, ensure_ascii=False))  # con código 0, stderr no se le muestra a la persona
