---
name: verificar-entrega
description: Comprueba los documentos de la búsqueda antes de enviarlos, con los scripts y un revisor, sin enviar nada.
disable-model-invocation: true
---
1. Corre `python3 .claude/hooks/check_ats.py ARCHIVO.docx --profile mi-perfil.md` (añade `--letter` si es carta) y muestra la salida. Guarda esa salida en `verificacion.txt` (incluye el texto extraído del documento).
2. Explica cada WARN y confirma con la persona los datos dudosos.
3. Pide al subagente `revisor` que revise `verificacion.txt` (no puede abrir .docx) y muestra su respuesta.
4. Devuelve: qué pasó, qué falló y qué no se comprobó. No edites el perfil para que algo pase.
