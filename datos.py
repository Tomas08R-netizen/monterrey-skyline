"""Acceso a Supabase. Cada persona entra con su cuenta; la base decide qué puede ver."""
import io
import re
import unicodedata
from pathlib import Path

import streamlit as st
from PIL import Image, ImageOps
from supabase import create_client

AQUI = Path(__file__).parent


def clave(nombre):
    s = unicodedata.normalize("NFD", nombre.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s)


def cliente():
    """Un cliente por sesión: nunca se comparte entre personas."""
    if "cliente" not in st.session_state:
        st.session_state.cliente = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
    return st.session_state.cliente


def entrar(correo, contrasena):
    c = cliente()
    c.auth.sign_in_with_password({"email": correo.strip(), "password": contrasena})
    if not c.rpc("es_miembro").execute().data:
        c.auth.sign_out()
        raise PermissionError
    st.session_state.correo = correo.strip().lower()


def salir():
    try:
        cliente().auth.sign_out()
    finally:
        st.session_state.clear()


def _todo(tabla, orden, columnas="*"):
    filas, paso = [], 1000
    while True:
        r = cliente().table(tabla).select(columnas).order(orden).range(len(filas), len(filas) + paso - 1).execute().data
        filas += r
        if len(r) < paso:
            return filas


def cargar():
    cat = _todo("catalogo_departamentos", "id")
    cod = {d["id"]: d["codigo"] for d in _todo("departamentos", "id", "id,codigo")}
    for f in cat:
        f["codigo"] = cod.get(f["id"])
    pro = [p for p in _todo("proyectos", "id", "*,desarrolladoras(nombre)") if not p["duplicado_de"]]
    for p in pro:
        p["desarrolladora"] = (p.pop("desarrolladoras") or {}).get("nombre")
    return {"catalogo": cat, "proyectos": pro, "historial": _todo("historial_precios", "codigo")}


def comparar(desde, hasta):
    r, paso = [], 1000
    while True:
        x = cliente().rpc("comparar_precios", {"desde": str(desde), "hasta": str(hasta)}).range(len(r), len(r) + paso - 1).execute().data
        r += x
        if len(x) < paso:
            return r


def foto(nombre):
    """Foto del proyecto en JPEG, o None. Primero la que subió el equipo, luego la incluida en la app."""
    guardadas = st.session_state.setdefault("fotos", {})
    k = clave(nombre)
    if k not in guardadas:
        guardadas[k] = None
        try:
            if any(o["name"] == f"{k}.jpg" for o in cliente().storage.from_("fotos").list("", {"search": k})):
                guardadas[k] = cliente().storage.from_("fotos").download(f"{k}.jpg")
        except Exception:
            st.session_state.aviso_fotos = True
        local = AQUI / "assets" / "fotos" / f"{k}.jpg"
        if not guardadas[k] and local.exists():
            guardadas[k] = local.read_bytes()
    return guardadas[k]


def guardar_foto(nombre, archivo):
    im = ImageOps.exif_transpose(Image.open(archivo)).convert("RGB")
    im.thumbnail((1600, 1200))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88)
    k = clave(nombre)
    cliente().storage.from_("fotos").upload(f"{k}.jpg", b.getvalue(), {"content-type": "image/jpeg", "upsert": "true"})
    st.session_state.setdefault("fotos", {})[k] = b.getvalue()
