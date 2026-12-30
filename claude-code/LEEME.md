# Extras solo para Claude Code (opcional)
Las 14 skills funcionan sin esta carpeta, con cualquier agente.
Solo si usas Claude Code. En claude.ai no hace falta.

1. Instala el plugin (ver README principal).
2. Copia el contenido de esta carpeta (incluida `.claude/`, que está oculta) a una carpeta nueva para tu búsqueda y abre `claude` allí.
3. Acepta la confianza de la carpeta solo después de leer `.claude/settings.json` y los hooks: ejecutan código en tu computadora.

| Qué trae | Para qué |
|---|---|
| `CLAUDE.md` | pocas reglas que Claude no puede adivinar |
| `.claude/hooks/` | al terminar, revisa los .docx de la carpeta y sus subcarpetas cuyo nombre diga Resume, Cover o Carta; si hay FAIL, Claude debe corregir o explicar. Avisa de los que no revisó y de si falta `mi-perfil.md`. Compara texto: no garantiza que un dato sea verdad |
| `.claude/agents/revisor.md` | segundo lector sin el contexto de quien escribió (el plugin trae el mismo como `jobgpt-skills:revisor`) |
| `/verificar-entrega` | verificación completa cuando tú la pides |
| `.claude/settings.json` | permite leer las APIs de vacantes sin preguntar, pide permiso para `git push`, bloquea la lectura directa de `.env` y `secretos/` (un script o una búsqueda aún podría leerlos; para aislarlos usa el sandbox) |

Cómo pedir: **Resultado** (qué quieres), **Condiciones** (límites) y **Comprobación** (cómo sabrás que está bien). Si hay decisiones abiertas, pide primero un plan (Shift+Tab).

El hook y el revisor **no se han probado dentro de Claude Code**; el script del hook sí se probó por separado.
