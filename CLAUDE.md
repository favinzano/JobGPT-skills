# JobGPT Skills
Verifica antes de dar un cambio por terminado (muestra la salida):
- `python3 tests/run_tests.py`
- `python3 tests/validar_skills.py`
- `python3 tests/anular_controles.py` si tocaste un script o un test
- `python3 tests/regenerar.py` si tocaste `skills/` o `ejemplo/` (rehace zips y salidas)

- Cada skill se sube sola a claude.ai: sus scripts no pueden importar nada de otra carpeta. Por eso hay tres copias de `check_ats.py`: cámbialas a la vez.
- Frontmatter solo con name, description, license, compatibility, metadata (claude.ai rechaza otras claves).
- Sin datos personales reales en ejemplos. No publiques ni hagas push sin aprobación del autor.
