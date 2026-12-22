import datetime as dt

import pandas as pd
import streamlit as st

import datos
import pdf

st.set_page_config(page_title="Monterrey Skyline", page_icon="🏙️", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""<style>
[data-testid="stHeader"]{background:transparent} .block-container{padding-top:1.5rem}
.marca{background:#000;padding:14px 24px;border-bottom:6px solid #eaa519;margin-bottom:1rem} .marca img{height:54px;display:block}
</style>""", unsafe_allow_html=True)


@st.cache_data
def logo():
    import base64
    return base64.b64encode((datos.AQUI / "assets/logo.png").read_bytes()).decode()


st.markdown(f'<div class="marca"><img alt="Monterrey Skyline" src="data:image/png;base64,{logo()}"></div>', unsafe_allow_html=True)

if "correo" not in st.session_state:
    izq, _ = st.columns([1, 1])
    with izq, st.form("entrar"):
        st.header("Entrar")
        correo = st.text_input("Correo", autocomplete="username")
        contrasena = st.text_input("Contraseña", type="password", autocomplete="current-password")
        if st.form_submit_button("Entrar", type="primary"):
            try:
                datos.entrar(correo, contrasena)
                st.rerun()
            except PermissionError:
                st.error("Tu cuenta no tiene acceso a esta app. Pide que te agreguen.")
            except Exception as e:
                if getattr(e, "code", "") in ("invalid_credentials", "email_not_confirmed", "validation_failed"):
                    st.error("Correo o contraseña incorrectos.")
                else:
                    st.error("No se pudo conectar con la base de datos. Intenta de nuevo en un momento.")
    st.stop()

if "datos" not in st.session_state:
    try:
        with st.spinner("Cargando proyectos…"):
            st.session_state.datos = datos.cargar()
    except Exception:
        st.error("No se pudieron cargar los datos. Vuelve a entrar.")
        if st.button("Volver a entrar"):
            datos.salir()
            st.rerun()
        st.stop()
D = st.session_state.datos
PRO = {p["nombre"]: p for p in D["proyectos"]}
MOD = {}
for m in D["catalogo"]:
    MOD.setdefault(m["proyecto"], []).append(m)

with st.sidebar:
    st.caption(st.session_state.correo)
    if st.button("Actualizar datos", width="stretch"):
        for k in ("datos", "fotos", "pdf"):
            st.session_state.pop(k, None)
        st.rerun()
    if st.button("Salir", width="stretch"):
        datos.salir()
        st.rerun()

t_comp, t_precios = st.tabs(["Buscar y comparar", "Cambios de precio"])

with t_comp:
    disp = [dict(m, precio=float(m["precio"])) for ms in MOD.values() for m in pdf.con_precio(ms)]
    zonas = sorted({m["zona"] for m in disp if m["zona"]})
    a, b, c, d = st.columns([2, 2, 1.3, 1.3])
    zona = a.multiselect("Zona", zonas, placeholder="Todas")
    tope = b.slider("Precio (millones de pesos)", 2.0, 30.0, (2.0, 30.0), .5, format="$%.1f M", help="30 incluye todos los precios mayores.")
    rec = c.selectbox("Recámaras", ["Todas", "Loft", "1", "2", "3 o más"])
    ent = d.selectbox("Entrega a más tardar", ["Cualquiera", "Inmediata"] + [str(a_) for a_ in range(dt.date.today().year, dt.date.today().year + 5)])

    def pasa(m):
        r = float(m["recamaras"]) if m["recamaras"] is not None else None
        return ((not zona or m["zona"] in zona) and m["precio"] >= tope[0] * 1e6 and (tope[1] >= 30 or m["precio"] <= tope[1] * 1e6)
                and (rec == "Todas" or (rec == "Loft" and m["es_loft"]) or (rec in "12" and r is not None and int(r) == int(rec)) or (rec == "3 o más" and r is not None and r >= 3))
                and (ent == "Cualquiera" or m["entrega_inmediata"] or (ent != "Inmediata" and m["entrega_anio"] and m["entrega_anio"] <= int(ent))))

    hallados = {}
    for m in filter(pasa, disp):
        hallados.setdefault(m["proyecto"], []).append(m)
    filas = []
    for n, ms in hallados.items():
        r = pdf.resumen(ms)
        filas.append({"Proyecto": n, "Zona": PRO[n]["zona"], "Desde": r["desde"], "Hasta": r["hasta"], "Promedio por m²": r["pm2"], "m² desde": r["area"] and r["area"][0], "m² hasta": r["area"] and r["area"][1],
                      "Modelos": r["n"], "Entrega": PRO[n]["entrega_texto"], "Último precio": r["fechas"] and dt.date.fromisoformat(r["fechas"][1])})
    st.caption(f"{len(filas)} proyectos con {sum(f['Modelos'] for f in filas)} modelos que cumplen los filtros")
    if filas:
        dinero = st.column_config.NumberColumn(format="$%,.0f")
        st.dataframe(pd.DataFrame(filas).sort_values("Desde"), hide_index=True, width="stretch", height=320,
                     column_config={"Desde": dinero, "Hasta": dinero, "Promedio por m²": dinero, "Último precio": st.column_config.DateColumn(format="MM/YYYY")})
    else:
        st.info("Ningún modelo cumple esos filtros. Prueba con otra zona o un rango de precio más amplio.")

    st.subheader("Comparar")
    actuales = st.session_state.get("elegidos", [])
    todos = {m["proyecto"] for m in disp}
    opciones = sorted(hallados) + [n for n in actuales if n not in hallados and n in todos]
    elegidos = st.multiselect("Elige de 2 a 4 proyectos", opciones, max_selections=4, key="elegidos", placeholder="Escribe o elige un proyecto")
    if len(elegidos) < 2:
        st.caption("Cuando tengas al menos dos, aquí aparecen la comparación y el PDF.")
    else:
        meta = st.slider("Tamaño que busca el cliente (m²)", 30, 200, 60, 5, help="Propone de cada proyecto el modelo más cercano a este tamaño.")
        sel, cols = [], st.columns(len(elegidos))
        for n, col in zip(elegidos, cols):
            ms = [m for m in pdf.con_precio(MOD[n]) if m["area_m2"]] or pdf.con_precio(MOD[n])
            cerca = min(range(len(ms)), key=lambda i: abs(float(ms[i]["area_m2"] or 0) - meta))
            with col:
                f = datos.foto(n)
                if f:
                    st.image(f, width="stretch")
                st.markdown(f"**{n}**")
                i = st.selectbox("Modelo a destacar", range(len(ms)), index=cerca, key=f"mod_{n}_{meta}",
                                 format_func=lambda i, ms=ms: f"{ms[i]['modelo'] or 'Sin nombre'} · {pdf._g(ms[i]['area_m2'])} m² · {pdf.pesos(float(ms[i]['precio']))}")
                with st.popover("Cambiar foto" if f else "Agregar foto", width="stretch"):
                    sub = st.file_uploader("Foto del proyecto", type=["jpg", "jpeg", "png", "webp"], key=f"foto_{n}")
                if sub and st.session_state.get(f"subida_{n}") != sub.file_id:
                    try:
                        datos.guardar_foto(n, sub)
                        st.session_state[f"subida_{n}"] = sub.file_id
                        st.rerun()
                    except Exception:
                        st.error("No se pudo guardar la foto. Prueba con otra imagen.")
            sel.append(dict(proyecto=PRO[n], modelos=MOD[n], destacado=ms[i], foto=f))
        rs = [pdf.resumen(s["modelos"]) for s in sel]
        tabla = {"": ["Precio desde", "Promedio por m²", "Entrega", "Modelo elegido", "Superficie", "Recámaras", "Baños", "Precio del modelo", "Precio al"]}
        viejos = []
        for s, r in zip(sel, rs):
            m, n = s["destacado"], s["proyecto"]["nombre"]
            fe = m["fecha_precio"] and dt.date.fromisoformat(str(m["fecha_precio"])[:10])
            if not fe or (dt.date.today() - fe).days > 180:
                viejos.append(n)
            tabla[n] = [pdf.pesos(r["desde"]), pdf.pesos(r["pm2"]), s["proyecto"]["entrega_texto"] or "Por confirmar", m["modelo"] or "Sin nombre", f"{pdf._g(m['area_m2'])} m²", pdf.recamaras(m), pdf.banos(m), pdf.pesos(float(m["precio"])), fe.strftime("%m/%Y") if fe else "Sin fecha"]
        st.dataframe(pd.DataFrame(tabla), hide_index=True, width="stretch")
        if viejos:
            st.warning(f"Precio con más de 6 meses o sin fecha: {', '.join(viejos)}. Confírmalo antes de enviar la comparativa.")
        x, y = st.columns([2, 1], vertical_alignment="bottom")
        quien = x.text_input("Nombre del cliente (opcional)", max_chars=60)
        firma = (tuple(elegidos), tuple(s["destacado"]["id"] for s in sel), quien, tuple(len(s["foto"] or b"") for s in sel))
        if y.button("Preparar PDF", type="primary", width="stretch"):
            with st.spinner("Preparando el PDF…"):
                st.session_state.pdf = (firma, pdf.generar(sel, quien.strip()))
        if st.session_state.get("pdf", (None,))[0] == firma:
            st.download_button("Descargar comparativa", st.session_state.pdf[1], f"Comparativa {' - '.join(elegidos)}.pdf".replace("/", " "), "application/pdf", type="primary")

with t_precios:
    hoy = dt.date.today()
    a, b = st.columns(2)
    desde = a.date_input("Desde", hoy - dt.timedelta(days=182), max_value=hoy, format="DD/MM/YYYY")
    hasta = b.date_input("Hasta", hoy, min_value=desde, max_value=hoy, format="DD/MM/YYYY")
    try:
        cmp = datos.comparar(desde, hasta)
    except Exception:
        cmp = None
        st.error("No se pudo consultar el histórico. Usa Actualizar datos o vuelve a entrar.")
    if cmp is not None:
        con = [x for x in cmp if x["cambio_pct"] is not None]
        if not con:
            st.info("Todavía no hay modelos con dos precios registrados entre estas fechas. Aparecerán conforme se carguen nuevas listas de precios.")
        else:
            df = pd.DataFrame(con)
            for k in ("fecha_antes", "fecha_ahora"):
                df[k] = pd.to_datetime(df[k]).dt.date
            for k in ("precio_antes", "precio_ahora", "diferencia", "cambio_pct"):
                df[k] = df[k].astype(float)
            st.caption(f"Modelos con precio nuevo en el periodo: {len(con)}. Sin precio nuevo o sin precio inicial: {len(cmp) - len(con)}.")
            g = df.groupby("proyecto").agg(modelos=("codigo", "count"), antes=("precio_antes", "sum"), ahora=("precio_ahora", "sum")).reset_index()
            g["cambio"] = (g["ahora"] / g["antes"] - 1) * 100
            g["antes"], g["ahora"] = g["antes"] / g["modelos"], g["ahora"] / g["modelos"]
            dinero, pct = st.column_config.NumberColumn(format="$%,.0f"), st.column_config.NumberColumn("Cambio", format="%+.1f%%")
            st.dataframe(g.sort_values("cambio", ascending=False), hide_index=True, width="stretch",
                         column_config={"proyecto": "Proyecto", "modelos": "Modelos", "antes": st.column_config.NumberColumn("Promedio antes", format="$%,.0f"), "ahora": st.column_config.NumberColumn("Promedio ahora", format="$%,.0f"), "cambio": pct})
            st.subheader("Por modelo")
            st.dataframe(df[["proyecto", "torre", "modelo", "area_m2", "precio_antes", "fecha_antes", "precio_ahora", "fecha_ahora", "diferencia", "cambio_pct"]], hide_index=True, width="stretch",
                         column_config={"proyecto": "Proyecto", "torre": "Torre", "modelo": "Modelo", "area_m2": "m²", "precio_antes": st.column_config.NumberColumn("Antes", format="$%,.0f"), "fecha_antes": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"), "precio_ahora": st.column_config.NumberColumn("Ahora", format="$%,.0f"), "fecha_ahora": st.column_config.DateColumn("Fecha nueva", format="DD/MM/YYYY"), "diferencia": st.column_config.NumberColumn("Diferencia", format="$%,.0f"), "cambio_pct": pct})
