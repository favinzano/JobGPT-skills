#!/usr/bin/env python3
"""Genera un resume o cover letter .docx de una columna, legible por ATS. Solo biblioteca estándar, sin red.
Uso: python3 build_resume.py datos.json -o salida.docx   (formato: assets/resume.example.json o cover.example.json)
Sin tablas, columnas, cuadros de texto, encabezados/pies ni imágenes."""
import argparse, json, re, sys, zipfile
from xml.sax.saxutils import escape

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'

BAD = re.compile("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
def clean(s): return BAD.sub(" ", str(s))

def p(text="", style=None, bold_prefix=None):
    text = clean(text); bold_prefix = clean(bold_prefix) if bold_prefix else None
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    runs = ""
    if bold_prefix:
        runs += f'<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">{escape(bold_prefix)}</w:t></w:r>'
    runs += f'<w:r><w:t xml:space="preserve">{escape(str(text))}</w:t></w:r>'
    return f"<w:p>{ppr}{runs}</w:p>"

def contact_lines(c):
    line1 = " | ".join(x for x in [c.get("location"), c.get("phone"), c.get("email")] if x)
    line2 = " | ".join(c.get("links", []))
    return [p(c["name"], "Title")] + [p(x) for x in (line1, line2) if x]

def resume(d):
    out = contact_lines(d)
    if d.get("headline"): out.append(p(d["headline"], bold_prefix=None))
    if d.get("summary"): out += [p("Summary", "Heading1"), p(d["summary"])]
    if d.get("skills"):
        out.append(p("Skills", "Heading1"))
        for s in d["skills"]:
            out.append(p(", ".join(s["items"]), bold_prefix=s["group"] + ": ") if isinstance(s, dict) else p(s))
    def jobs(title, key):
        if not d.get(key): return
        out.append(p(title, "Heading1"))
        for j in d[key]:
            out.append(p(j["title"], "Heading2"))
            org = ", ".join(x for x in [j.get("company"), j.get("location")] if x)
            dates = " - ".join(x for x in [j.get("start"), j.get("end")] if x)
            out.append(p(" | ".join(x for x in [org, dates] if x)))
            out.extend(p(b, "ListBullet") for b in j.get("bullets", []))
    jobs("Professional Experience", "experience")
    jobs("Projects", "projects")
    if d.get("earlier"): out += [p("Earlier Experience", "Heading1")] + [p(x) for x in d["earlier"]]
    for title, key in (("Education", "education"), ("Certifications", "certifications"), ("Languages", "languages")):
        if d.get(key):
            out.append(p(title, "Heading1")); out.extend(p(entry(x)) for x in d[key])
    known = {"name","location","phone","email","links","headline","summary","skills","experience","projects","earlier","education","certifications","languages"}
    for key, val in d.items():
        if key in known or not val: continue
        out.append(p(key.replace("_", " ").title(), "Heading1"))
        for x in (val if isinstance(val, list) else [val]):
            if isinstance(x, dict) and x.get("bullets"):
                out.append(p(entry({k: v for k, v in x.items() if k != "bullets"}), "Heading2")); out.extend(p(b, "ListBullet") for b in x["bullets"])
            else:
                out.append(p(entry(x)))
    return out

def entry(x):
    if isinstance(x, dict): return ", ".join(str(v) for v in x.values() if v)
    if isinstance(x, (str, int, float)): return str(x)
    sys.exit(f"Formato no reconocido en resume.json: {x!r}")

def cover(d):
    extra = set(d) - {"name","location","phone","email","links","date","recipient","greeting","paragraphs","closing"}
    if extra: sys.exit("Campos no reconocidos en la carta: " + ", ".join(sorted(extra)))
    out = contact_lines(d)
    out += [p("")] + [p(x) for x in [d.get("date")] + d.get("recipient", []) if x]
    out += [p(""), p(d.get("greeting", "Dear Hiring Manager,"))]
    out += [p(x, "BodyText") for x in d["paragraphs"]]
    out += [p(d.get("closing", "Sincerely,")), p(d["name"])]
    return out

def style(sid, name, size, bold=False, before=0, after=60, first="", last=""):
    # Word exige este orden dentro de pPr: keepNext, numPr, pBdr, spacing, outlineLvl
    b = "<w:b/>" if bold else ""
    return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/>'
            f'<w:pPr>{first}<w:spacing w:before="{before}" w:after="{after}"/>{last}</w:pPr>'
            f'<w:rPr>{b}<w:sz w:val="{size}"/></w:rPr></w:style>')

def write(path, body):
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
          '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/></Types>')
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    rels = lambda items: ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                          + "".join(f'<Relationship Id="r{i}" Type="{R}{t}" Target="{g}"/>' for i, (t, g) in enumerate(items, 1)) + "</Relationships>")
    styles = (f'<w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="21"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault></w:docDefaults>'
              + style("Normal", "Normal", 21, after=40) + style("Title", "Title", 32, True)
              + style("Heading1", "heading 1", 24, True, 160, 60, first='<w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="444444"/></w:pBdr>', last='<w:outlineLvl w:val="0"/>')
              + style("Heading2", "heading 2", 22, True, 80, 0, first='<w:keepNext/>', last='<w:outlineLvl w:val="1"/>')
              + style("BodyText", "Body Text", 21, after=160) + style("ListBullet", "List Bullet", 21, after=20, first='<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>') + "</w:styles>")
    numbering = (f'<w:numbering {W}><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="\u2022"/>'
                 '<w:pPr><w:ind w:left="360" w:hanging="270"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>')
    doc = (f'<w:document {W}><w:body>{"".join(body)}<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
           '<w:pgMar w:top="1008" w:right="1008" w:bottom="1008" w:left="1008" w:header="0" w:footer="0" w:gutter="0"/></w:sectPr></w:body></w:document>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels([("officeDocument", "word/document.xml")]))
        z.writestr("word/_rels/document.xml.rels", rels([("styles", "styles.xml"), ("numbering", "numbering.xml")]))
        z.writestr("word/document.xml", doc); z.writestr("word/styles.xml", styles); z.writestr("word/numbering.xml", numbering)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("json"); ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    d = json.load(open(a.json, encoding="utf-8"))
    write(a.out, cover(d) if "paragraphs" in d else resume(d))
    print("Creado:", a.out)
