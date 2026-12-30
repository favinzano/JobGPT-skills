# Qué significa aquí "ATS compliant"
No existe un certificado ni un puntaje universal. Cada empresa configura su sistema. Lo que sí se puede hacer es evitar las causas de mala lectura que publican los propios proveedores y comprobarlo en el archivo (`scripts/check_ats.py`).

| Afirmación | Fuente primaria | Cómo se comprueba |
|---|---|---|
| Tablas, columnas, encabezados/pies, cuadros de texto, gráficos, fotos o un resume hecho imagen pueden causar lectura parcial; poner el contacto en encabezado o pie también | [Greenhouse: Unsuccessful resume parse](https://support.greenhouse.io/hc/en-us/articles/200989175-Unsuccessful-resume-parse) | FAIL automático en .docx |
| Greenhouse no lee resumes de más de 2.5 MB; las letras espaciadas y las secciones poco claras fallan | misma página | FAIL (tamaño, letras); encabezados estándar |
| Formatos aceptados: .doc, .docx, .pdf, .rtf, .txt | [Greenhouse: supported formats](https://support.greenhouse.io/hc/en-us/articles/360052218132-Supported-formats-for-resumes-cover-letters-and-other-candidate-uploads) | solo .docx o .pdf |
| Lever lee Word, PDF, RTF y otros; no lee imágenes. Si no puedes seleccionar el texto, no se lee | [Lever: Understanding Resume Parsing](https://help.lever.co/s/article/Understanding-Resume-Parsing) | texto extraíble |
| Workday: el resultado varía con el formato y el orden de las palabras; evitar imágenes; no autocompleta Skills | [Workday: Resume Parsing](https://doc.workday.com/admin-guide/en-us/human-capital-management/recruiting/candidates/set-up-prospects-and-candidates/hdc1552497830785.html) | revisar campos en el portal |
| Las respuestas del formulario pueden activar rechazo automático | [Greenhouse: auto-reject](https://support.greenhouse.io/hc/en-us/articles/360000653472-Auto-reject), [Ashby](https://docs.ashbyhq.com/auto-reject-applications) | revisión manual |
| Algunas empresas usan IA para revisar resumes contra criterios del puesto | [Ashby: AI-assisted application review](https://docs.ashbyhq.com/ai-assisted-application-review) | palabras y pruebas reales |
| Idioma, contacto, empleos, cifras, fechas y habilidades contra tu perfil | control propio, no de un proveedor | por coincidencia de texto: ayuda, no prueba que sea verdad. Lo que puede ser traducción (cargo, títulos) da WARN |
| Empleo federal (USAJOBS): máximo 2 páginas | [USAJOBS](https://usajobshelp.opm.gov/hc/en-us/articles/52839989720851-How-do-I-write-a-resume-for-a-federal-job) | aviso de largo |

**Son buenas prácticas, no reglas publicadas:** Calibri 10.5-12 pt, fechas "Mon YYYY", 1-2 páginas en el sector privado, sigla más nombre completo, encabezados "Professional Experience / Education / Skills".

**Lo que no afirmamos:** que "el ATS rechaza el 75% de los CV" (no hallamos fuente primaria) ni que un archivo vaya a pasar un filtro concreto.
