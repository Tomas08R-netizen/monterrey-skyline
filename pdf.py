"""Arma el PDF comparativo con la imagen de Monterrey Skyline."""
import base64
import datetime as dt
from html import escape
from pathlib import Path

from weasyprint import HTML

import amenidades

AQUI = Path(__file__).parent
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
NUM = {2: "Dos", 3: "Tres", 4: "Cuatro"}
CSS = """
@page { size: Letter; margin: 26mm 0 13mm; @top-center { content: element(cab); width: 100%; vertical-align: top }  @bottom-center { content: element(pie); width: 100%; vertical-align: bottom } }
@page portada { margin: 0; background: #000; @top-center { content: none } @bottom-center { content: none } }
* { box-sizing: border-box; margin: 0; padding: 0 }
body { font: 400 10.5pt/1.45 Roboto; color: #181818 }
h1, h2, h3, .os, thead th { font-family: Oswald; font-weight: 400 }
.portada { page: portada; color: #fff; position: relative; height: 279mm }
#cab { position: running(cab); background: #000; height: 21mm; padding: 3.5mm 14mm 0; color: #fff }
#cab img { height: 14mm; float: left } #cab span { float: right; font: 400 9pt Oswald; letter-spacing: .14em; margin-top: 4.5mm }
#pie { position: running(pie); background: #000; color: #fff; height: 11mm; padding: 3.2mm 14mm 0; font-size: 9pt }
#pie b { float: right; color: #eaa519; font: 500 9pt Oswald } #pie b::after { content: counter(page) }
.sec { break-before: page } .banda { margin-top: -5mm; background: #eaa519; padding: 5mm 14mm 5.5mm } .banda h2 { font-size: 25pt; line-height: 1.15 }
.cont { padding: 6mm 14mm 5mm }
table { width: 100%; border-collapse: collapse; background: #fff; table-layout: fixed }
th, td { text-align: left; vertical-align: top; padding: 1.9mm 2.6mm; border-bottom: .3mm solid #e4e4e4; font-size: 9.6pt; line-height: 1.35; overflow-wrap: break-word }
tbody th { font-weight: 500; color: #555 } thead th { background: #000; color: #fff; font-size: 11.5pt } thead { display: table-header-group } tr { break-inside: avoid }
.mejor { background: #fdf1d6; font-weight: 700 } .nota { font-size: 9pt; color: #555; margin-top: 3mm } .d { text-align: right }
.fotos { background: none; border-collapse: separate; border-spacing: 0; margin-bottom: 5mm } .fotos td { padding: 0 2mm; border: 0 }
.foto { height: 38mm; background: #181818 center/cover no-repeat; color: #eaa519; font: 400 13pt/1.3 Oswald; text-align: center; padding-top: 15mm }
.tarj { background: #f4f4f4; padding: 3mm; min-height: 27mm } .tarj h3 { font-size: 14pt; line-height: 1.2 }
.cuatro .foto { height: 26mm; padding-top: 9mm } .cuatro td, .cuatro tbody th { padding-top: 1.5mm; padding-bottom: 1.5mm }
.cuatro .amen td { font-size: 8.8pt; line-height: 1.28 }
.amen td, .amen tbody th, .cuatro .amen td, .cuatro .amen tbody th { padding: .95mm 2.6mm; font-size: 9.2pt } .amen thead th { padding: 1.3mm 2.6mm }
.lista td { padding: 1.15mm 2.6mm } .lista .gr td { background: #eaa519; font: 500 11.5pt Oswald; break-after: avoid }
"""


def pesos(n):
    return f"${n:,.0f}" if n is not None else "Por confirmar"


def _n(x):
    return float(x) if x is not None else None


def _g(x):
    return f"{float(x):g}" if x is not None else "–"


def _mes(f):
    f = dt.date.fromisoformat(str(f)[:10])
    return f"{MESES[f.month - 1]} de {f.year}"


def banos(m):
    c, h = m.get("banos_completos"), m.get("medios_banos")
    return "–" if c is None else f"{c} y ½" if h else str(c)


def estacionamientos(m):
    if m.get("estacionamientos") is None and "estacionamiento: flex" in (m.get("revisar") or "").lower():
        return "Flex"
    return _g(m.get("estacionamientos"))


def recamaras(m):
    return "Loft" if m.get("es_loft") else _g(m.get("recamaras"))


def sin_tildes(s):
    return (s or "").lower().translate(str.maketrans("áéíóú", "aeiou"))


def con_precio(modelos):
    return sorted((m for m in modelos if m["precio"] is not None and not m["agotado"]), key=lambda m: float(m["precio"]))


def resumen(modelos):
    """Cifras de un proyecto a partir de sus modelos disponibles con precio."""
    ms = con_precio(modelos)
    pr = [float(m["precio"]) for m in ms]
    ar = [float(m["area_m2"]) for m in ms if m["area_m2"]]
    pm = [float(m["precio_m2"]) for m in ms if m["precio_m2"]]
    re_ = [float(m["recamaras"]) for m in ms if m["recamaras"]]
    fe = sorted(str(m["fecha_precio"])[:10] for m in ms if m["fecha_precio"])
    return dict(n=len(ms), desde=min(pr), hasta=max(pr), pm2=sum(pm) / len(pm) if pm else None,
                area=(min(ar), max(ar)) if ar else None, rec=(min(re_), max(re_)) if re_ else None, loft=any(m["es_loft"] for m in ms),
                fechas=(fe[0], fe[-1]) if fe else None, sin_fecha=any(not m["fecha_precio"] for m in ms))


def esquema(m):
    """Enganche, número de pagos, mensualidad y entrega. Lo que falta va en None; si las partes no cuadran con el precio, no se muestra nada."""
    e, n, x, f, p = _n(m["enganche"]), m["mensualidades"], _n(m["mensualidad"]), _n(m["pago_entrega"]), _n(m["precio"])
    if not n or x is None:
        n = x = None
    suma, completo = sum(v for v in (e, n and n * x, f) if v), None not in (e, n, f)
    if suma > p * 1.011 or (completo and suma < p * .989):
        return None, None, None, None
    return e, n, x, f


def _fila(rot, vals, mejor=()):
    return f"<tr><th>{rot}</th>" + "".join(f'<td class="{"mejor" if i in mejor else ""}">{v}</td>' for i, v in enumerate(vals)) + "</tr>"


def _menor(vals):
    v = [x for x in vals if x is not None]
    return [i for i, x in enumerate(vals) if x == min(v)] if len(v) > 1 and min(v) != max(v) else []


def _lema(i, rs):
    if i in _menor([r["desde"] for r in rs]): return "El precio de entrada más bajo"
    if i in _menor([r["pm2"] for r in rs]): return "El menor precio promedio por m²"
    if i in _menor([-r["area"][1] if r["area"] else None for r in rs]): return f"Los departamentos más amplios, hasta {rs[i]['area'][1]:g} m²"
    if i in _menor([-r["n"] for r in rs]): return "La mayor variedad de modelos"
    return f"{rs[i]['n']} modelos disponibles"


def generar(seleccion, cliente="", telefono="811-731-3711", correo="mm@monterreyskyline.com", hoy=None):
    """seleccion: lista de dict(proyecto, modelos, destacado, foto) de 2 a 4 proyectos."""
    hoy = hoy or dt.date.today()
    P = [s["proyecto"] for s in seleccion]
    rs = [resumen(s["modelos"]) for s in seleccion]
    nom = [escape(p["nombre"]) for p in P]
    k = len(P)
    cab = f"<thead><tr><th style='width:{24 if k < 4 else 20}%'></th>" + "".join(f"<th>{n}</th>" for n in nom) + "</tr></thead>"
    zonas = {p["zona"] for p in P}
    lugar = f" en la zona {escape(P[0]['zona'])}" if len(zonas) == 1 and P[0]["zona"] else " en Monterrey"
    ent = lambda p: escape((p["entrega_texto"] or "Por confirmar")[:1].upper() + (p["entrega_texto"] or "Por confirmar")[1:])
    logo, hero = (AQUI / "assets/logo.png").as_uri(), (AQUI / "assets/hero.jpg").as_uri()
    fuentes = "".join(f"@font-face{{font-family:{f};font-weight:{w};src:url({(AQUI / f'static/{f.lower()}-latin-{w}-normal.woff2').as_uri()})}}"
                      for f, ws in (("Oswald", (400, 500)), ("Roboto", (400, 500, 700))) for w in ws)
    h = [f"<!doctype html><html lang='es'><head><meta charset='utf-8'><title>Comparativa Monterrey Skyline</title><style>{fuentes}{CSS}</style></head><body>"]
    para = f"<p style='font-size:12pt;margin-top:2mm'>Preparado para {escape(cliente)}</p>" if cliente else ""
    h.append(f"<div class='portada'><div style='padding:17mm 14mm 13mm'><img src='{logo}' style='height:31mm'></div>"
             f"<div style='height:96mm;background:url({hero}) center/cover'></div><div style='background:#eaa519;color:#181818;padding:8mm 14mm 9mm'>"
             f"<h1 style='font-size:40pt;line-height:1.15'>Compara antes de comprar</h1><p class='os' style='font-size:18pt'>{NUM[k]} proyectos{lugar}</p>{para}</div>"
             "<table style='background:none;margin:8mm 12mm;width:192mm'><tr>")
    for n, r, p in zip(nom, rs, P):
        h.append(f"<td style='border:0;padding:0 2mm;color:#fff'><div style='border-top:.6mm solid #eaa519;padding-top:3mm'><h3 style='font-size:{17 if k < 4 else 14}pt;line-height:1.2'>{n}</h3>"
                 f"<p style='margin-top:1.5mm'>Desde {pesos(r['desde'])}</p><p>Entrega: {ent(p)}</p></div></td>")
    h.append(f"</tr></table><p style='position:absolute;bottom:12mm;left:14mm'>{MESES[hoy.month - 1].capitalize()} de {hoy.year}</p><p style='position:absolute;bottom:12mm;right:14mm'>{escape(telefono)}</p></div>")
    h.append(f"<div id='cab'><img src='{logo}'><span>COMPARATIVA DE DEPARTAMENTOS</span></div><div id='pie'>{escape(telefono)} &nbsp;|&nbsp; {escape(correo)} &nbsp;|&nbsp; monterreyskyline.com<b></b></div>")
    sec = lambda t, s: f"<div class='sec'><div class='banda'><h2>{t}</h2><p>{s}</p></div><div class='cont'>"

    h.append(sec("Los proyectos, lado a lado", "Lo más favorable en precio aparece resaltado.") + ("<div class='cuatro'>" if k == 4 else "<div>") + "<table class='fotos'><tr>")
    for i, (s, n, p) in enumerate(zip(seleccion, nom, P)):
        f = f"<div class='foto' style=\"background-image:url('data:image/jpeg;base64,{base64.b64encode(s['foto']).decode()}')\"></div>" if s.get("foto") else f"<div class='foto'>{n}</div>"
        h.append(f"<td>{f}<div class='tarj'><h3>{n}</h3><p style='font-size:9pt;color:#555'>{escape(p['zona'] or 'Monterrey')}</p><p style='font-size:9.6pt;margin-top:1mm'>{_lema(i, rs)}</p></div></td>")
    h.append(f"</tr></table><table>{cab}<tbody>")
    h.append(_fila("Precio desde", [pesos(r["desde"]) for r in rs], _menor([r["desde"] for r in rs])) + _fila("Precio hasta", [pesos(r["hasta"]) for r in rs]))
    h.append(_fila("Precio promedio por m²", [pesos(r["pm2"]) for r in rs], _menor([r["pm2"] for r in rs])))
    ra = lambda a, u="": "Por confirmar" if not a else f"{a[0]:g}{u}" if a[0] == a[1] else f"{a[0]:g} a {a[1]:g}{u}"
    h.append(_fila("Superficie", [ra(r["area"], " m²") for r in rs]) + _fila("Recámaras", [("Loft, " if r["loft"] and r["rec"] else "Loft" if r["loft"] else "") + (ra(r["rec"]) if r["rec"] or not r["loft"] else "") for r in rs]))
    h.append(_fila("Entrega", [ent(p) for p in P]))
    todo = lambda t: escape(t[:1].upper() + t[1:]) if t and (t := t.strip(" .,")) else "Por confirmar"
    h.append(_fila("Torre", [todo(p["niveles_texto"]) for p in P]) + _fila("Desarrolladora", [todo(p["desarrolladora"] or p["constructora"]) for p in P]) + _fila("Acabados", [todo(p["acabados"]) for p in P]))
    mapa = lambda p: (f"<br><a style='color:#181818' href='https://www.google.com/maps/search/?api=1&amp;query={p['latitud']},{p['longitud']}'>Ver en mapa</a>" if p.get("latitud") else "")
    h.append(_fila("Ubicación", [todo(p["direccion"]) + mapa(p) for p in P]))
    cuando = lambda r: "Sin fecha registrada" if not r["fechas"] else (_mes(r["fechas"][0]) if r["fechas"][0][:7] == r["fechas"][1][:7] else f"{_mes(r['fechas'][0])} a {_mes(r['fechas'][1])}").capitalize()
    h.append(_fila("Precios registrados", [cuando(r) for r in rs]) + "</tbody></table></div></div></div>")

    D = [s["destacado"] for s in seleccion]
    es = [esquema(m) for m in D]
    pm = [_n(m["precio_m2"]) for m in D]
    pc = lambda i, j: f"{es[i][j] / float(D[i]['precio']) * 100:.0f}%"
    h.append(sec("Un modelo de cada proyecto", "Los modelos elegidos para esta comparativa.") + f"<table>{cab}<tbody>")
    h.append(_fila("Modelo", [escape(m["modelo"] or "Sin nombre") for m in D]) + _fila("Superficie", [f"{_g(m['area_m2'])} m²" for m in D]) + _fila("Recámaras", [recamaras(m) for m in D]) + _fila("Baños", [banos(m) for m in D]) + _fila("Estacionamientos", [estacionamientos(m) for m in D]))
    h.append(_fila("Precio de lista", [pesos(_n(m["precio"])) for m in D], _menor([_n(m["precio"]) for m in D])))
    h.append(_fila("Enganche", [f"{pesos(e[0])} ({pc(i, 0)})" if e[0] is not None else "Por confirmar" for i, e in enumerate(es)]) + _fila("Mensualidades", [f"{e[1]} pagos de {pesos(e[2])}" if e[1] else "Por confirmar" for e in es]) + _fila("Pago a la entrega", [f"{pesos(e[3])} ({pc(i, 3)})" if e[3] is not None else "Por confirmar" for i, e in enumerate(es)]))
    h.append(_fila("Mantenimiento mensual", [pesos(_n(m["mantenimiento_mensual"])) for m in D]) + _fila("Escrituración estimada", [pesos(_n(m["escrituracion"])) for m in D]) + "</tbody></table>")
    if all(pm):
        h.append("<h3 style='font-size:15pt;margin:8mm 0 3mm'>Precio por m² de estos modelos</h3>")
        for i, n in enumerate(nom):
            h.append(f"<div style='margin-bottom:2.5mm;height:7mm;line-height:7mm'><span style='float:left;width:46mm;font-size:9.6pt'>{n}</span><span style='float:left;height:7mm;width:{pm[i] / max(pm) * 105:.1f}mm;background:{'#eaa519' if i in _menor(pm) else '#181818'}'></span><b style='margin-left:3mm'>{pesos(pm[i])}</b></div>")
    h.append("<p class='nota'>Mantenimiento estimado con la cuota por m² registrada. La escrituración depende del valor final y del trámite.</p></div></div>")

    h.append(sec("Todos los modelos", f"{sum(r['n'] for r in rs)} opciones, ordenadas por precio dentro de cada proyecto.") + "<table class='lista'><thead><tr><th style='width:28%'>Modelo</th><th style='width:13%'>Recámaras</th><th style='width:10%'>Baños</th><th style='width:9%'>Estac.</th><th class='d' style='width:10%'>m²</th><th class='d' style='width:16%'>Precio</th><th class='d' style='width:14%'>Por m²</th></tr></thead><tbody>")
    for s, n in zip(seleccion, nom):
        h.append(f"<tr class='gr'><td colspan='7'>{n}</td></tr>")
        for m in con_precio(s["modelos"]):
            t = m["torre"] if m["torre"] and sin_tildes(m["torre"]) != sin_tildes(s["proyecto"]["nombre"]) else None
            h.append(f"<tr><td>{escape(' · '.join(x for x in (t, m['modelo']) if x) or 'Sin nombre')}</td><td>{recamaras(m)}</td><td>{banos(m)}</td><td>{estacionamientos(m)}</td><td class='d'>{_g(m['area_m2'])}</td><td class='d'>{pesos(_n(m['precio']))}</td><td class='d'>{pesos(_n(m['precio_m2'])) if m['precio_m2'] else '–'}</td></tr>")
    h.append("</tbody></table></div></div>")

    h.append(sec("Amenidades", "“Sin registro” significa que no tenemos el dato confirmado, no que el proyecto carezca de esa amenidad.") + ("<div class='cuatro'>" if k == 4 else "<div>") + f"<table class='amen'>{cab.replace('width:24%', 'width:31%').replace('width:20%', 'width:22%')}<tbody>")
    A = [amenidades.tiene(p["amenidades"]) for p in P]
    for rot, _, _ in amenidades.CATEGORIAS:
        if any(rot in a for a in A):
            h.append(_fila(rot, ["<b>Sí</b>" if rot in a else "<span style='color:#666'>Sin registro</span>" for a in A]))
    h.append(_fila("Lista completa", [escape(amenidades.lista(p["amenidades"])) or "Por confirmar" for p in P]))
    h.append("</tbody></table>"
             "<table style='background:#000;margin-top:5mm;break-inside:avoid'><tr><td style='border:0;padding:5mm 8mm;color:#fff'><h3 style='font-size:17pt'>Agenda tu cita personalizada</h3><p>Visitamos juntos los proyectos que más te interesen.</p><p style='margin-top:1.5mm'>Podemos darte información amplia de cualquier otro proyecto de departamentos nuevos ubicados en la zona metropolitana de Monterrey.</p></td>"
             "<td style='border:0;padding:5mm 8mm;width:52mm;vertical-align:middle;text-align:right'><a href='https://monterreyskyline.com/solicitud-de-cita/' style='background:#eaa519;color:#000;text-decoration:none;padding:3mm 6mm;font:400 12pt Oswald'>Solicitar cita</a></td></tr></table>"
             "<p class='nota' style='margin-top:4mm'>Precios de lista en pesos mexicanos, registrados en las fechas indicadas en la comparativa. Precios, disponibilidad, fechas de entrega y esquemas de pago pueden cambiar y deben confirmarse antes de apartar. Imágenes ilustrativas de cada desarrollo.</p></div></div></div></body></html>")
    return HTML(string="".join(h), base_url=str(AQUI)).write_pdf()
