#!/usr/bin/env python3
"""Quita duplicados de ofertas.csv y marca señales de estafa. Sin red.
Uso: python3 filtrar_ofertas.py ofertas.csv   (columnas: empresa,puesto,ubicacion,url,texto)"""
import csv, re, sys
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CHAT = r"(?:telegram|whats\s?app|google hangouts|(?:on|via|through|using|por|en) signal\b(?! process))"
APPS = r"(?:zelle|cash ?app|venmo|paypal|western union|moneygram)"
CLIENTES = r"(?!.{0,40}\b(?:clientes?\b|(?:client|customer)s?\b(?! (?:services?|success|support|care) (?:manager|team|rep\w*|desk|agent|department)\b)|guest|patient|tenant|paciente|hu[eé]sped))"  # atender clientes por WhatsApp es un trabajo normal
SENALES = {
    "pide pago o compra de equipo": "|".join((
        r"(application|training|processing) fee", r"buy (your )?(own )?equipment from", r"send (us )?money", r"dep[oó]sito (de \$|reembolsable|inicial|de garant[ií]a)",
        r"(?<!we )(?<!we will )(?<!we'll )(?<!we also )pay for (the |your )?(training|equipment|certificat\w+|application)", r"\bpay .{0,20}(for|toward) (your |the |a )?background check",
        r"(pagar|paga|pago|abonar|depositar)\b.{0,30}(capacitaci[oó]n|entrenamiento|equipo|certificado|inscripci[oó]n|solicitud|background check|antecedentes|uniforme)",
        r"(?<!cajero )(?<!cajera )\bdeposita (?:\$\s?\d|\d[\d.,]* d[oó]lares)(?!.{0,25}\b(?:banco|diari\w+|caja)\b)", r"(?<!empresa )(?<!compañía )\babona (?:\$\s?\d[\d.,]* |la |el ).{0,20}(?:capacitaci|entrenamiento|uniforme|equipo|curso|inscripci)", r"env[ií](a|e|ar|en)(nos)? dinero", r"(refundable|security|upfront|initial) deposit\b(?! from)", r"(costo|cuota|tarifa) de (inscripci[oó]n|registro|solicitud)",
        rf"(send|pay) (us |the |a |your )?\$?.{{0,40}}\b{APPS}\b", rf"(env[ií]a|manda|paga)\w* .{{0,40}}\b{APPS}\b", rf"\$\s?\d[\d.,]* (by|via|through|por|con) {APPS}\b",
        r"(buy|purchase|order) (your |a |the )?(own )?(starter|training|welcome) kit", r"compra[rs]? ((tu|su) (propio )?(kit|equipo|uniforme|material)|(el|un) kit)")),
    "cheque, o reenvío de dinero o paquetes": "|".join((
        r"cashier'?s check", r"(mail|send) you (a|the) check", r"deposit (the|this) check", r"(send|forward|return) the (remaining|rest|balance|difference)",
        r"(send|forward|return|receive|purchase|buy).{0,30}(money orders?|gift cards?|wire transfers?|crypto|bitcoin)", r"cheque.{0,60}(devolver|devuelve|reenviar|env[ií]a|deposita)",
        r"(enviaremos|mandaremos) un cheque", r"(deposita|depositar|cobra) (el|este) cheque", r"giro postal", r"tarjetas? de regalo", r"(compra|env[ií]a|recibe)\w* .{0,30}criptomoneda",
        r"(haz|hacer|env[ií]a|reenv[ií]a|recibe)\w* .{0,30}transferencia", r"receive packages at (home|your (own )?(home|house|apartment|residence|address|place|doorstep))", r"\bre-?ship (them|it|packages|the)\b", r"(recib|reenv)\w+ paquetes (en|desde) (tu|su) casa")),
    "contacto o entrevista solo por chat": rf"(interview|hiring|entrevista|contrataci[oó]n).{{0,60}}{CHAT}|{CHAT}.{{0,60}}(interview|hiring|entrevista|contrataci[oó]n)|\b(text|message|contact|chat (?:with|to|on|via|now|us)\b|add (?:me|us|this number|our (?:recruit\w*|hr|manager|team|hiring))\b|add the (?:recruiter|hiring manager)\b|escr[ií]b|cont[aá]ct|chatea|manda)\w* {CLIENTES}.{{0,40}}{CHAT}|\bjoin (?:our|the) {CHAT}(?! (?:business|mini apps?|\w+ team)\b)|\b(?:message|contact|text)\b.{{0,60}}{CHAT} to (?:apply|start|begin)\b",
    "pide datos sensibles antes de la oferta": r"social security number|\bSSN\b|bank account (number|details|and routing)|routing number|(?:(?:send|provide|share|submit|give us|text) (?:us )?|we need )your bank details|personal bank account|seguro social|(n[uú]mero|datos) de (tu |su )?cuenta|datos bancarios",
    "pago irreal o sin experiencia": r"no experience.{0,60}\$([3-9]\d|\d{3,}).{0,10}(hour|day)|sin experiencia.{0,60}\$([3-9]\d|\d{3,}).{0,15}(hora|d[ií]a)"}
# "We will never ask for your SSN" es una advertencia legítima. Se ignora esa frase solo si lo negado es dinero, datos o chat,
# y solo hasta el punto o hasta donde empieza otra petición ("but", "just", ", envía"...): "No pedimos experiencia, envía $50" sí cuenta.
CORTE = r"(?:[.!?;:\n]|\b(?:but|however|just|only|instead|pero|sin embargo|solo|sólo|sino)\b|\b(?:and|y)\s+(?:you\b|must\b|send\b|pay\b|debes|tienes|env[ií]|paga)|,\s*(?:you\b|send\b|pay\b|deposit\b|buy\b|text\b|debes|tienes|env[ií]|paga|manda|compra|escr[ií]b))"
SENSIBLE = r"(?:social security|\bssn\b|bank|account|gift cards?|money|payment|\bpay\b|\bfees?\b|deposit|crypto|\bchecks?\b|seguro social|datos|dinero|pag[oa]|cuenta|tarjeta|dep[oó]sito|cheque|whats\s?app|telegram)"
NIEGA = r"(?:\b(?:never|will not|won't|do not|don't|does not|doesn't|at no point will (?:we|anyone))\b(?:(?!CORTE).){0,25}?\b(?:ask|request|require|charge|contact|interview|message|text)|\b(?:nunca|jam[aá]s|no)\s+(?:te |le |les |se )?(?:ped|pid|solicit|cobr|exig|hac|entrevist|contact|(?:tienes|tiene|tendr[aá]s|debes|hay) que pagar)\w*)".replace("CORTE", CORTE)
NEGADA = rf"{NIEGA}(?=(?:(?!{CORTE}|,).)*{SENSIBLE}|(?<=pagar)).*?(?={CORTE}|$)|\bno\s+(?:application|training|processing|upfront)\s+fees?|\b(?:if|si)\b[^.!?;\n]*\b(?:it is|it's|es) (?:a |una )?(?:scam|fraud|estafa|fraude)\b"
if len(sys.argv) != 2: sys.exit("Uso: python3 filtrar_ofertas.py ofertas.csv")
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
if rows and not {"empresa", "puesto"} <= set(rows[0]): sys.exit("Faltan las columnas empresa y puesto")
if rows and "texto" not in rows[0]: sys.exit("Falta la columna texto: sin el texto del aviso no puedo buscar señales de estafa")
norm = lambda s: re.sub(r"\W+", " ", (s or "").lower()).strip()
vistas = set()
for r in rows:
    k = (norm(r["empresa"]), norm(r["puesto"]), norm(r.get("ubicacion")))
    if k in vistas: print(f"DUPLICADA  {r['empresa']} - {r['puesto']}"); continue
    vistas.add(k)
    texto = re.sub(NEGADA, " ", r.get("texto") or "", flags=re.I)
    s = [n for n, p in SENALES.items() if re.search(p, texto, re.I)]
    estado = "ALERTA" if s else "REVISAR"
    print(f"{estado:9}  {r['empresa']} - {r['puesto']}  {r.get('url') or 'sin enlace'}{'  -> ' + '; '.join(s) if s else '' if (r.get('texto') or '').strip() else '  (sin texto: no se buscaron señales)'}")
print("La lista de señales no es completa y solo compara texto. Sin alerta no significa legítima: confirma la vacante en la página oficial de la empresa.")
