# Cumplimiento de la guía oficial de Anthropic
Fuente: [The Complete Guide to Building Skills for Claude](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf) y [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices).

## Por skill (lo genera `python3 tests/validar_skills.py`)
| Skill | frontmatter y nombre | descripción (car.) | SKILL.md (líneas) | scripts | assets | references | ejemplo y errores | resultado |
|---|---|---|---|---|---|---|---|---|
| aceptar-y-empezar | ok | 277 | 57 | 1 | 2 | 0 | sí | cumple |
| analizar-oferta | ok | 289 | 53 | 1 | 1 | 2 | sí | cumple |
| buscar-vacantes | ok | 337 | 69 | 2 | 2 | 1 | sí | cumple |
| carta-y-formularios | ok | 279 | 61 | 2 | 1 | 3 | sí | cumple |
| contactos-y-correos | ok | 331 | 54 | 2 | 1 | 1 | sí | cumple |
| cv-ats | ok | 306 | 76 | 2 | 1 | 11 | sí | cumple |
| direccion-y-mercado | ok | 296 | 49 | 1 | 1 | 1 | sí | cumple |
| entrevistas | ok | 295 | 63 | 1 | 1 | 5 | sí | cumple |
| jobgpt | ok | 319 | 70 | 2 | 1 | 1 | sí | cumple |
| linkedin | ok | 283 | 52 | 1 | 1 | 3 | sí | cumple |
| ofertas-y-negociacion | ok | 271 | 59 | 1 | 1 | 4 | sí | cumple |
| perfil-maestro | ok | 285 | 53 | 1 | 1 | 2 | sí | cumple |
| referencias-y-verificacion | ok | 238 | 51 | 1 | 2 | 1 | sí | cumple |
| seguimiento | ok | 258 | 56 | 1 | 1 | 0 | sí | cumple |

## Qué significa cada columna
- **Frontmatter:** `name` igual a la carpeta, en kebab-case, sin "claude" ni "anthropic"; solo campos permitidos y sin `<` `>`.
- **Descripción:** qué hace, cuándo usarla (frases en español e inglés) y cuándo no. Máximo 1024 caracteres.
- **Progresiva:** SKILL.md corto; las referencias se enlazan a un solo nivel y se leen solo si hacen falta; las de más de 100 líneas tienen índice.
- **scripts/:** Python 3 sin paquetes externos; solo recoger_vacantes.py usa la red (revisar un PDF pide pypdf, opcional), para lo que debe salir siempre igual (cálculos, verificaciones, archivos).
- **assets/:** plantillas y ejemplos de entrada o salida. No hay fuentes ni iconos: en un resume ATS los iconos estorban y el .docx usa una fuente estándar.
- **Sin README dentro de la skill.**

## Pruebas (capítulo 3 de la guía)
| Prueba | Resultado |
|---|---|
| Un test por control, con un solo defecto, y casos correctos (`tests/run_tests.py`) | 618 de 618 |
| Cada control de `check_ats.py` y los principales de los demás scripts se anulan en una copia y su test debe fallar (`tests/anular_controles.py`). Las listas (países, estafas, español) no tienen un test por palabra | 263 de 263 |
| Recogida de vacantes contra APIs públicas reales (Greenhouse, Lever, Ashby, SmartRecruiters, Remotive), 29 dic 2026, perfil ficticio | 1327 avisos leídos, 3 coincidencias con enlace que responde. SmartRecruiters probado aparte (lee solo los primeros 100 avisos por empresa y sin descripción). USAJOBS **no probado** en vivo |
| Activación (consultas en `tests/activacion.md`) | **No verificada**: no hay un registro que permita repetirla |
| Activación dentro de Claude | **No probada** |
| Flujo completo en una conversación de Claude | **No probado** |
| Plugin con agentes (`claude plugin validate .`, Claude Code 2.1.358) | Pasa con avisos; reconoce las 14 skills y los 4 agentes |
| Agentes en una sesión real de Claude Code 2.1.358 (29 dic 2026, perfil y 2 avisos ficticios, modo automático) | `analista` en paralelo, `redactor` y `revisor` funcionaron, y se detuvo para que la persona decidiera. Con una cifra cambiada en el perfil, el `revisor` dijo NO LISTO, el `redactor` la corrigió y la segunda revisión dijo LISTO (un solo caso). El `buscador` se probó con vacantes reales: 15 encontradas en casi 7 minutos, sin tocar `ofertas.csv`. **No probado:** otros modos de permisos |
| Comparación con y sin skills (rendimiento) | **No hecha** |

## Recomendaciones de Boris Cherny y de Claude Code
Fuentes: guía del 23 de diciembre sobre su hilo (el hilo en X no se pudo volver a abrir hoy), https://code.claude.com/docs/en/best-practices y https://code.claude.com/docs/en/skills.

| Recomendación | Estado | Dónde |
|---|---|---|
| Darle a Claude una comprobación que pueda correr | Aplicada | sección "Verificación" en las 14 skills (comando y criterio); en 3 (jobgpt, seguimiento, aceptar) la salida orienta más de lo que aprueba o rechaza |
| Exigir evidencia, no "listo" | Aplicada | la salida del comando o NO VERIFICADO |
| Comprobación obligatoria con hook Stop | Aplicada, sin probar en Claude Code | `claude-code/.claude/hooks/` |
| Revisor con contexto limpio | Aplicada, probada una vez en Claude Code | `agents/revisor.md` y su copia en `claude-code/.claude/agents/` |
| Repartir trabajo entre subagentes | Aplicada, probada una vez en Claude Code | `agents/` y `skills/jobgpt/references/varias-ofertas.md` |
| Skill de verificación manual (`disable-model-invocation`) | Aplicada solo en Claude Code; claude.ai rechaza ese campo al subir | `claude-code/.claude/skills/verificar-entrega` |
| Plan primero | Aplicada | regla 0 de cada skill; `claude-code/LEEME.md` |
| Instrucciones cortas; CLAUDE.md breve | Aplicada | dos CLAUDE.md cortos; créditos movidos a metadata; detalle en references |
| Pedir resultado, condiciones y comprobación | Aplicada | `claude-code/LEEME.md` |
| Permisos acotados | Aplicada | `claude-code/.claude/settings.json` |
| Rutinas programadas | No aplicada | primero probar la búsqueda a mano; programarla sin eso solo repite errores |
| Projects, nube, Tag en Slack, auto mode, MCP, videos, tareas más ambiciosas, optimización | No aplican al paquete | son formas de trabajar de quien desarrolla, no algo que un usuario no técnico necesite |

## Conectores oficiales (MCP), opcionales, se agregan a mano
| Conector | Para qué | Plan gratis | Probado |
|---|---|---|---|
| Indeed (beta, pide cuenta de Indeed) https://docs.indeed.com/mcp | buscar avisos y ver detalle | los conectores web están disponibles para todos los planes | No |
| Gmail https://claude.com/docs/connectors/google/gmail | respuestas y borradores | sí | No |
| Google Calendar | entrevistas y recordatorios | sí | No |

No van dentro del plugin: un plugin puede declarar un conector remoto, pero igual hay que conectarlo a mano, y no se probó si ocuparía el único conector personalizado del plan gratis.

## Límites conocidos
- **Comparar texto no garantiza que un dato sea verdad.** Un dato falso en `mi-perfil.md` también pasa, y una cifra real usada para otra cosa ("25 artículos" en el perfil, "25 clients" en el resume) no se detecta. La persona confirma cada línea.
- Solo se comparan empresa, fechas, contacto, cifras en dígitos y habilidades con FAIL. El cargo, el lugar, la educación, las certificaciones y las cifras en palabras (del diez en adelante) dan WARN: pueden ser traducciones o necesitar lectura humana.
- Un titular o Summary exagerado, la primera palabra de una línea y las herramientas en minúscula dentro de una viñeta no dan aviso.
- Un empleo escondido en una viñeta o en una frase con rango de fechas da WARN, no FAIL: por texto no se distingue de un logro con fechas. Tampoco se detecta si esas fechas coinciden con un logro del perfil y la frase va en minúsculas. Si el cargo no tiene una palabra conocida (manager, clerk...), puede confundirse con la empresa.
- Los empleos se comparan si el resume usa "Empresa, Ciudad, ST | Mar 2021 - Present" y el perfil tiene cada empleo en una viñeta (o encabezado ###) con empresa y fechas. También se leen las fechas junto al cargo, en su propia línea o todo en una línea. Si no, sale un WARN que lo dice.
- Un nombre de empresa traducido da FAIL ("Familia privada" en el perfil, "Private Family" en el resume): escríbelo igual en los dos.
- "Cargo | Empresa | fechas" en una sola línea puede dar un WARN de más si el cargo o el lugar no están escritos igual que en el perfil ("Tampa, Florida" y "Tampa, FL").
- Un enlace de GitHub de otra persona no da aviso: solo se comparan email, teléfono y LinkedIn. Abre cada enlace antes de enviar.
- En una carta, los números de las líneas anteriores al saludo (fecha y dirección) no se comparan, salvo si llevan %, $ u otra unidad.
- "Once" y "docena" en el perfil no se leen como 11 y 12: escribe la cifra.
- "Single" suelto no se marca como estado civil, para no rechazar "single point of contact". Quítalo a mano si aparece como dato personal.
- Las listas de palabras en español, señales de estafa y países son orientativas y nunca estarán completas.
- En PDF no se comprueban tablas, columnas ni texto oculto.
