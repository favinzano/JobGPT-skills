# JobGPT Skills

**Tu equipo de IA para conseguir trabajo en Estados Unidos, aunque pienses en español.**

JobGPT convierte a Claude Code, Codex, Cursor y otros agentes de IA en un equipo de búsqueda de empleo. Son **14 skills y 4 agentes** que encuentran vacantes, te dicen a cuáles vale la pena postular, escriben tu resume y tu cover letter en inglés, te preparan para la entrevista y te ayudan a negociar el sueldo.

Tú hablas en español. El empleador recibe inglés de Estados Unidos. Y cada cifra, fecha y empleo de tu resume se compara con tu experiencia real antes de que lo envíes.

Sirve para cualquier profesión. Es gratis y de código abierto; solo necesitas tu propia herramienta de IA.

*In English: 14 agent skills and 4 AI agents for Spanish speakers looking for a job in the US. Guidance in Spanish, ATS-friendly resumes and cover letters in English, every figure checked against your real experience.*

[Instalar](#instálalo) · [Los 4 agentes](#los-4-agentes) · [Las 14 skills](#las-14-skills) · [Ver un ejemplo completo](ejemplo/)

## El problema

Buscar trabajo en otro idioma es hacer dos trabajos a la vez. Tienes la experiencia, pero hay que contarla en inglés, con el formato que leen los sistemas de selección (ATS), y repetirlo para cada vacante.

Si le pides ayuda a un chat de IA, escribe bonito y a veces inventa: un cargo que no tuviste, un porcentaje que nadie midió. Eso te lo preguntan en la entrevista.

JobGPT parte de un perfil con tus datos reales y trabaja solo con eso. Si falta algo, te lo pregunta.

## Qué puedes pedirle

| Tú dices | JobGPT hace |
|---|---|
| "Perdí mi trabajo y no sé por dónde empezar" | Mira en qué punto estás y te propone el primer paso |
| "Búscame vacantes de soporte, remotas o en Tampa" | Lee páginas de empleo de empresas, quita repetidas y marca señales de estafa |
| "¿Debo aplicar a esta oferta?" | Compara cada requisito con tu experiencia y te da una decisión con motivos |
| "Analiza estas cinco ofertas a la vez" | Reparte el trabajo entre varios agentes y te trae una tabla comparativa |
| "Hazme el resume para este puesto" | Crea un `.docx` en inglés, de una columna, y lo verifica |
| "Tengo entrevista el jueves" | Saca tus historias, hace un simulacro en inglés y te corrige en español |
| "Me ofrecieron 60 mil, ¿pido más?" | Compara la oferta completa y te da el guion para negociar |

## Los 4 agentes

Cuando tienes varias ofertas, JobGPT forma un equipo. Cada agente tiene una sola tarea, y tú decides dos veces: a cuáles postular y qué se envía.

<p align="center"><img src="docs/agentes.png" width="420" alt="Recorrido: el buscador encuentra vacantes, el analista estudia cada oferta en paralelo, tú decides a cuáles postular, el redactor escribe el resume y la carta en inglés y el revisor busca datos sin respaldo. Si dice NO LISTO, vuelve al redactor. Si dice LISTO, tú revisas y envías."></p>

| Agente | Su trabajo |
|---|---|
| [`buscador`](agents/buscador.md) | Recoge vacantes de páginas de empleo públicas, sin usar tu nombre en las búsquedas |
| [`analista`](agents/analista.md) | Mide el encaje de una oferta y te dice qué te falta. Trabajan varios a la vez |
| [`redactor`](agents/redactor.md) | Escribe el resume y la carta de las ofertas que aprobaste |
| [`revisor`](agents/revisor.md) | No vio cómo se escribieron los documentos. Los lee desde cero y señala lo que tu perfil no respalda |

**Lo pusimos a prueba.** Cambiamos una sola cifra en un perfil ficticio, de 6 personas entrenadas a 4, sin avisarle al revisor. La encontró en el resume y en la carta, los devolvió al redactor y solo los aprobó corregidos. Fue un caso, así que tu lectura final sigue siendo necesaria.

Los agentes funcionan con el plugin de Claude Code. En otras herramientas, las skills hacen el mismo recorrido una oferta tras otra. [Cómo se reparte el trabajo](skills/jobgpt/references/varias-ofertas.md).

## Instálalo

Elige según dónde uses la IA.

### En Claude, desde la web o la app de escritorio (sin terminal)

1. Abre [Plugins](https://claude.ai/plugins). En algunas cuentas está en **Customize > Plugins**.
2. Pulsa **Add**, arriba a la derecha, y elige **Add marketplace**. No uses el buscador: ahí no va a aparecer.
3. Escribe solo esto y confirma:

```
favinzano/JobGPT-skills
```

4. Cuando aparezca **jobgpt-skills**, ábrelo y agrégalo.

Para que cree archivos Word, activa "Code execution and file creation" en **Settings > Capabilities**. Si tu cuenta no muestra **Add marketplace**, descarga [`jobgpt-skills.zip`](dist/jobgpt-skills.zip) y súbelo sin descomprimir con **Add > Upload plugin**. [Ayuda oficial](https://claude.com/docs/plugins/overview).

### En Claude Code (terminal)

Estos comandos van dentro de Claude Code, uno a la vez. En la página web de Claude no funcionan.

```
/plugin marketplace add favinzano/JobGPT-skills
```
```
/plugin install jobgpt-skills@jobgpt-skills
```

### En otro agente que ejecute comandos

Pégale esta frase:

```
Instala las skills de JobGPT siguiendo estas instrucciones: https://raw.githubusercontent.com/favinzano/JobGPT-skills/main/AGENTS.md
```

### Para empezar

Después abre una conversación nueva y escribe:

```
Usa jobgpt: estoy buscando trabajo.
```

Los scripts usan Python 3, sin instalar nada más.

<details>
<summary><b>Codex, Antigravity, Cursor, Copilot, Gemini CLI y otros</b></summary>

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

</details>

<details>
<summary><b>Otros chats o el teléfono</b></summary>

Pega [`prompts/para-pegar.md`](prompts/para-pegar.md), que trae el recorrido completo (no genera ni verifica archivos).

</details>

## Las 14 skills

Cubren todo el camino, desde ordenar tu experiencia hasta tus primeros 90 días. Puedes empezar por cualquiera.

**Prepárate**

| Skill | Qué te deja |
|---|---|
| [`jobgpt`](skills/jobgpt/SKILL.md) | Tu guía: sabe en qué paso estás y cuál sigue |
| [`perfil-maestro`](skills/perfil-maestro/SKILL.md) | Tu experiencia y tus logros reales en un solo archivo, la base de todo lo demás |
| [`direccion-y-mercado`](skills/direccion-y-mercado/SKILL.md) | Qué puestos buscar, cuánto pagan y cómo cambiar de carrera |
| [`linkedin`](skills/linkedin/SKILL.md) | Headline, About y experiencia en inglés, y casos de portafolio |

**Encuentra y decide**

| Skill | Qué te deja |
|---|---|
| [`buscar-vacantes`](skills/buscar-vacantes/SKILL.md) | Vacantes de Greenhouse, Lever, Ashby, SmartRecruiters, Remotive y USAJOBS, con alertas de estafa |
| [`analizar-oferta`](skills/analizar-oferta/SKILL.md) | Requisitos, brechas y palabras clave, con una decisión: postular o no |
| [`contactos-y-correos`](skills/contactos-y-correos/SKILL.md) | A quién conoces en cada empresa y el mensaje para pedir un referido |

**Postula**

| Skill | Qué te deja |
|---|---|
| [`cv-ats`](skills/cv-ats/SKILL.md) | Resume en inglés, en `.docx`, revisado contra las causas de mala lectura que publican los ATS |
| [`carta-y-formularios`](skills/carta-y-formularios/SKILL.md) | Cover letter y respuestas de formularios, incluidas las eliminatorias |
| [`seguimiento`](skills/seguimiento/SKILL.md) | Qué enviaste, quién respondió y qué toca hoy |

**Gana la oferta**

| Skill | Qué te deja |
|---|---|
| [`entrevistas`](skills/entrevistas/SKILL.md) | Tus historias en formato STAR, simulacros en inglés y nota de agradecimiento |
| [`referencias-y-verificacion`](skills/referencias-y-verificacion/SKILL.md) | Lista de referencias y tus derechos en un background check |
| [`ofertas-y-negociacion`](skills/ofertas-y-negociacion/SKILL.md) | Comparación de ofertas y guiones para pedir más |
| [`aceptar-y-empezar`](skills/aceptar-y-empezar/SKILL.md) | Aceptación, renuncia y plan de 30, 60 y 90 días |

## Mira el resultado antes de instalar

La carpeta [`ejemplo/`](ejemplo/) tiene una búsqueda completa con una candidata ficticia: su [perfil](ejemplo/01-mi-perfil.md), el [análisis de la oferta](ejemplo/04-analisis.md), el [resume en Word](ejemplo/Dana_Morales_Resume.docx), la [cover letter](ejemplo/Dana_Morales_Cover_Letter.docx), la [preparación de la entrevista](ejemplo/10-entrevista.md) y la [negociación](ejemplo/12-negociacion.md).

## Por qué confiar

- **Tus datos mandan.** Un script compara cifras, fechas, empresas y cargos con tu perfil. Lo que no coincide queda marcado.
- **Tú tienes la última palabra.** JobGPT tiene la instrucción de no postular, enviar, firmar ni aceptar nada por ti.
- **Sin promesas mágicas.** Ningún archivo "pasa todos los ATS". En [ATS.md](ATS.md) está lo que se comprueba, con la fuente de cada proveedor.
- **Probado.** 618 pruebas automáticas, y 263 controles que se apagan uno por uno para confirmar que las pruebas detectan el fallo. El detalle, incluido lo que falta probar, está en [GUIA.md](GUIA.md).

## Lo que debes saber

- **Revisa cada línea antes de enviar.** Comparar texto no garantiza que un dato sea verdad. Los mensajes, historias y respuestas de formularios los revisas tú.
- **Cuida tus datos.** No subas SSN, fecha de nacimiento, dirección exacta, datos bancarios ni contraseñas. Lo que subas lo procesa la empresa de la IA; revisa si usa tus chats para entrenar. El CSV de contactos de LinkedIn tiene datos de otras personas: no lo compartas.
- **LinkedIn e Indeed:** el script no los extrae. Puedes pegar un aviso que encuentres ahí, o agregar a mano el conector oficial de Indeed (sin probar).
- **Internet en claude.ai:** la búsqueda automática necesita permiso para los sitios de vacantes. En el plan gratis se usa la vía manual.
- **Los agentes** se probaron el 29-12-2026 en Claude Code v2.1.358, en modo automático: `analista`, `redactor` y `revisor` con 2 ofertas ficticias, y `buscador` con vacantes reales. Con otros permisos, Claude Code puede pedirte más aprobaciones. Gastan más que ir una por una y el zip de `dist/` no los incluye.
- No es asesoría legal, fiscal ni migratoria. No garantiza empleo.

## Ayúdanos a que llegue a más gente

Si JobGPT te sirve, o conoces a alguien que está buscando trabajo en Estados Unidos, **dale una estrella al repo**. Así lo encuentra más gente que lo necesita.

¿Algo falló o falta una skill para tu profesión? [Abre un issue](https://github.com/favinzano/JobGPT-skills/issues) y cuéntalo en español o en inglés. No pegues datos personales: los issues son públicos.

<details>
<summary><b>Para quien quiera modificarlo</b></summary>

Cada skill sigue la guía oficial de Anthropic: `SKILL.md` con frontmatter, `scripts/` para lo que debe salir siempre igual, `references/` que se leen solo si hacen falta y `assets/` con plantillas.

Pruebas: `python3 tests/run_tests.py`, `python3 tests/validar_skills.py` y `python3 tests/anular_controles.py`. Tras cambiar una skill, `python3 tests/regenerar.py` rehace los zips y las salidas de `ejemplo/`. Las reglas del repo están en [CLAUDE.md](CLAUDE.md).

La carpeta [`claude-code/`](claude-code/LEEME.md) agrega extras opcionales: una revisión automática al terminar (hook, aún sin probar dentro de Claude Code) y el mismo revisor del plugin. `zips/empezar.zip` es una copia exacta de `dist/jobgpt-skills.zip`, para los enlaces antiguos.

</details>

## Licencia

[MIT](LICENSE). Creado por [Felipe Avinzano](https://felipeavinzano.com).
