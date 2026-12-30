# Instrucciones para agentes

## Si te pidieron instalar JobGPT Skills
Instala las 14 carpetas de `skills/` de https://github.com/favinzano/JobGPT-skills en el agente que estás usando. Haz solo eso: no cambies otra configuración ni ejecutes los scripts de las skills durante la instalación. Antes de instalar, mira qué skills ya tiene (con Node.js: `npx -y skills@1.13.1 list -g`). Si alguna se llama igual que una de las 14 y no es de JobGPT, pregunta antes de reemplazarla: el `-y` del comando de abajo sobrescribe sin preguntar.

Usa la primera opción que aplique:

1. **Claude Code:** `claude plugin marketplace add favinzano/JobGPT-skills` y `claude plugin install jobgpt-skills@jobgpt-skills`
2. **Codex:** `codex plugin marketplace add favinzano/JobGPT-skills` y `codex plugin add jobgpt-skills@jobgpt-skills`
3. **Antigravity CLI:** `agy plugin install https://github.com/favinzano/JobGPT-skills`
4. **Otro agente, con Node.js y Git:** `npx -y skills@1.13.1 add favinzano/JobGPT-skills -g -y --skill "*" -a TU_AGENTE`
   Cambia `TU_AGENTE` por tu identificador, por ejemplo `cursor`, `github-copilot`, `gemini-cli`, `opencode` o `windsurf`. La lista completa está en https://github.com/vercel-labs/skills.
5. **Sin Node.js:** descarga https://github.com/favinzano/JobGPT-skills/archive/refs/heads/main.zip, descomprímelo y copia cada carpeta de `skills/` (completa, con sus subcarpetas) a la carpeta de skills de tu agente. Consulta su documentación para saber cuál es.
6. **Tu agente no tiene skills:** guarda el repositorio en una carpeta, lee `skills/jobgpt/SKILL.md` y síguelo. Lee el `SKILL.md` de cada paso cuando toque.

Al terminar, comprueba que quedaron las 14 skills, dile a la persona dónde quedaron y pídele abrir una conversación nueva y escribir: "Usa jobgpt: estoy buscando trabajo."

Si no puedes ejecutar comandos ni guardar archivos, dile que use https://raw.githubusercontent.com/favinzano/JobGPT-skills/main/prompts/para-pegar.md.

Las opciones 2 a 6 instalan solo las skills. Los agentes de `agents/` están hechos para el plugin de Claude Code: no los copies a otra herramienta.

## Si vas a modificar este repositorio
Sigue `CLAUDE.md` (las reglas sirven para cualquier agente).
