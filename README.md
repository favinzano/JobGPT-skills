# JobGPT Skills 2.1

Búsqueda de empleo en EE.UU. de punta a punta, para cualquier profesión. **Te guía en español y escribe en inglés lo que lee el empleador** (resume, cover letter, LinkedIn, correos).

## Instalar

### Con cualquier agente
Pega esta frase en tu agente de programación (Claude Code, Codex, Antigravity, Cursor u otro que pueda ejecutar comandos):

```
Instala las skills de JobGPT siguiendo estas instrucciones: https://raw.githubusercontent.com/favinzano/JobGPT-skills/main/AGENTS.md
```

El agente te pedirá permiso según su configuración. Después, abre una conversación nueva y escribe: **"Usa jobgpt: estoy buscando trabajo."** Los scripts de las skills usan Python 3.

### O con el comando de tu herramienta
**Claude Code** (dentro de Claude Code, un comando a la vez)
```
/plugin marketplace add favinzano/JobGPT-skills
/plugin install jobgpt-skills@jobgpt-skills
```

**Codex** (en la terminal)
```
codex plugin marketplace add favinzano/JobGPT-skills
codex plugin add jobgpt-skills@jobgpt-skills
```

**Antigravity CLI** (en la terminal)
```
agy plugin install https://github.com/favinzano/JobGPT-skills
```

**Cursor, GitHub Copilot, Gemini CLI, OpenCode y otros** (necesita Node.js y Git; cambia `cursor` por tu agente, [lista](https://github.com/vercel-labs/skills))
```
npx -y skills@1.13.1 add favinzano/JobGPT-skills -g -y --skill "*" -a cursor
```

### Sin terminal
- **Claude (web o app de escritorio):** activa "Code execution and file creation" en Settings > Capabilities. Luego Customize > Plugins > Add > Add marketplace > "Add from a repository", escribe `favinzano/JobGPT-skills` y agrega el plugin. [Ayuda oficial](https://support.claude.com/en/articles/13837440-use-plugins-in-claude). Como alternativa, sube [`dist/jobgpt-skills.zip`](dist/jobgpt-skills.zip) sin descomprimir, o una por una las de [`dist/skills/`](dist/skills).
- **Otros chats y teléfono:** pega [`prompts/para-pegar.md`](prompts/para-pegar.md), que trae el recorrido completo (no genera ni verifica archivos).

### Varias ofertas a la vez (agentes)
Con el plugin instalado en Claude Code, `jobgpt` puede repartir de 2 a 5 ofertas entre cuatro agentes: `buscador`, `analista`, `redactor` y `revisor`. Cada oferta tiene su carpeta en `postulaciones/`. Escribe: **"Usa jobgpt: analiza estas ofertas a la vez."**

- **Tú decides dos veces:** a cuáles postular, antes de que se redacte nada, y qué se envía. Los agentes no postulan ni envían.
- Gasta más que ir una por una; con una sola oferta no conviene.
- Sin agentes (otra herramienta, o las skills instaladas sueltas), se usan las mismas carpetas, una oferta tras otra.
- Probados el 29-12-2026 en Claude Code v2.1.358, en modo automático: `analista`, `redactor` y `revisor` con 2 ofertas ficticias, y `buscador` con vacantes reales. Con otros permisos, Claude Code puede pedirte más aprobaciones. El zip de `dist/` no los incluye.

Cómo se reparte el trabajo: [varias-ofertas.md](skills/jobgpt/references/varias-ofertas.md).

### Extras opcionales, solo Claude Code
La carpeta [`claude-code/`](claude-code/LEEME.md) agrega una revisión automática al terminar (hook, aún sin probar dentro de Claude Code) y un segundo revisor, el mismo que trae el plugin. No hacen falta para usar las skills.

## El recorrido
1. **Perfil maestro** (`perfil-maestro`)
2. **Dirección y mercado** (`direccion-y-mercado`)
3. **Buscar vacantes** (`buscar-vacantes`)
4. **Analizar la oferta** (`analizar-oferta`)
5. **Resume ATS en inglés** (`cv-ats`)
6. **Cover letter y formularios** (`carta-y-formularios`)
7. **LinkedIn y portafolio** (`linkedin`)
8. **Contactos, referidos y correos** (`contactos-y-correos`)
9. **Seguimiento** (`seguimiento`)
10. **Entrevistas** (`entrevistas`)
11. **Referencias y background check** (`referencias-y-verificacion`)
12. **Comparar ofertas y negociar** (`ofertas-y-negociacion`)
13. **Aceptar, cerrar y empezar** (`aceptar-y-empezar`)

La skill `jobgpt` te dice en qué paso estás.

**Vacantes más allá de LinkedIn:** `buscar-vacantes` consulta las APIs públicas de Greenhouse, Lever, Ashby, SmartRecruiters, Remotive y USAJOBS. El script no extrae LinkedIn ni Indeed. Opcional: agrega a mano el conector oficial de Indeed (también sirve en el plan gratis, según la política general de conectores; sin probar). En claude.ai necesita permiso de internet para esos sitios; en el plan gratis se usa la vía manual.

## Reglas
La IA tiene instrucción de no inventar, y los scripts comparan el resume, la carta y los textos de LinkedIn con tu perfil. Los mensajes, historias y respuestas de formularios los revisas tú. Comparar texto no garantiza que un dato sea verdad: revisa cada línea antes de enviar. No postula ni envía nada por ti. No subas SSN, fecha de nacimiento, dirección exacta, datos bancarios ni contraseñas; lo que subas lo procesa la empresa de la IA (revisa si usa tus chats para entrenar). El CSV de contactos de LinkedIn tiene datos de otras personas: no lo compartas.

## Cómo está construida cada skill
Siguiendo la guía oficial de Anthropic: `SKILL.md` con frontmatter, `scripts/` para lo que debe salir siempre igual, `references/` en las que las necesitan (se leen solo si hacen falta) y `assets/` con plantillas. Cumplimiento skill por skill en [GUIA.md](GUIA.md). Pruebas: `python3 tests/run_tests.py`, `python3 tests/validar_skills.py` y `python3 tests/anular_controles.py`. Tras cambiar una skill, `python3 tests/regenerar.py` rehace los zips y las salidas de `ejemplo/`.

`zips/empezar.zip` es una copia exacta de `dist/jobgpt-skills.zip`; se conserva para los enlaces antiguos.

## ATS
Lee [ATS.md](ATS.md). Ningún archivo "pasa todos los ATS"; este verifica las causas de mala lectura que publican los proveedores.

## Licencia
MIT.

No es asesoría legal, fiscal ni migratoria. No garantiza empleo.
