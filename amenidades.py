"""Lee las amenidades tal como se capturan (con faltas y variantes) y las ordena para el PDF."""
import re
import unicodedata

# (nombre en el PDF, lo que la identifica, lo que la descarta). Se revisa frase por frase, sin tildes ni mayúsculas.
CATEGORIAS = [
    ("Alberca", r"\bal?bercas?\b|\blberca|\bpiscina|\bpool\b|chapoteadero|acuatic|\baqua", r"pool (bar|lounge)"),
    ("Gimnasio", r"\bgyms?\b|g[iu]mnasio|cardio|\btrx\b|spin+ing", None),
    ("Asadores", r"\basador|\bgrill|parrilla", None),
    ("Salón de eventos o social", r"evento|us[ou]s mul|multiusos|multiproposito|polivalente|sal[oa]n(es)? (social|de fiesta|roble|mirall)|after party|social (hub|room)|club social", r"cancha"),
    ("Coworking o negocios", r"\bco+f?e*[ -]?work|working center|\bbus?i[sn]+es+|buissnes|colaborativo|area de negocios", None),
    ("Área infantil", r"infantil|lud[oi]teca|\bninos|\bkids|play ?gr|guarderia|day care|baby land|pinatero|arenero", None),
    ("Espacio para mascotas", r"\bmasc[oi]tas?\b|\bpet\b|\bdog\b", None),
    ("Bar", r"\bbar\b|sport launge", None),
    ("Sala de juegos", r"game ?room|(sala|salon|cuarto) de juegos?\b|arcade", None),
    ("Terraza o roof garden", r"terraza|\broof|solarium|asoleadero|camastro", None),
    ("Fogateros", r"fog?ater|fotagero|fire ?p", None),
    ("Yoga, pilates o meditación", r"yoga|pilates|\bzen\b|meditacion|mindful", None),
    ("Pádel o canchas", r"\bpad+[e]?l|cancha", None),
    ("Vitapista o circuito", r"vitapista|caminer", None),
    ("Spa, sauna o jacuzzi", r"\bspa\b|sauna|vapor|humeodo|humedo|jacuzzi|wel+nes", r"pet spa"),
    ("Cine o sala de proyección", r"\bcine\b|sala de cina|proyeccion|video room", None),
    ("Suite para visitas", r"suites? (de|para)|^suites?$|sala de visitas", None),
    ("Cargadores para auto eléctrico", r"cargador|electrico|carga de vehiculo", None),
]
CATEGORIAS = [(n, re.compile(s), re.compile(x) if x else None) for n, s, x in CATEGORIAS]

# Faltas de captura que no deben llegar al cliente.
ORTOGRAFIA = {
    "aberca": "alberca", "lberca": "alberca", "gumnasio": "gimnasio", "buissnes center": "business center", "businness": "business",
    "cofee work": "cowork", "coo work": "cowork", "co-work": "cowork", "co work": "cowork", "co-working": "coworking", "spining": "spinning",
    "eventosz": "eventos", "eventox": "eventos", "usus múltoples": "usos múltiples", "perosnas": "personas", "pafrque": "parque",
    "mascitas": "mascotas", "zona de mascota": "zona de mascotas", "fotageros": "fogateros", "luditeca": "ludoteca", "play grow": "playground", "humeodos": "húmedos",
    "sala de cina": "sala de cine", "semiolimpica": "semiolímpica", "soport": "sport", "launge": "lounge", "lounch": "lounge", "lounche": "lounge",
    "sala launch": "sala lounge", "blounge": "lounge", "culianrio": "culinario", "últipo": "último", "enel": "en el", "n ogal": "nogal", "wellnes": "wellness", "welness": "wellness",
    "paddle": "pádel", "padel": "pádel", "salon": "salón", "area": "área", "areas": "áreas", "jardin": "jardín", "arbol": "árbol", "ultimo": "último",
    "paqueteria": "paquetería", "almacen": "almacén", "frio": "frío", "huespedes": "huéspedes", "cretiva": "creativa", "amnidadees": "amenidades",
    "tres amenidades hacia la sierra madres": "tres amenidades hacia la Sierra Madre", "sierra madre": "Sierra Madre", "3piso": "piso 3", "out door": "outdoor", "pic nic": "picnic",
    "sala de juego": "sala de juegos", "cargadores carros": "cargadores para carros", "cancha multiuso": "cancha multiusos", "sports bar": "sports bar",
    "salsa sociales": "salas sociales",
}
_FALTAS = re.compile(r"(?<!\w)(" + "|".join(sorted(map(re.escape, ORTOGRAFIA), key=len, reverse=True)) + r")(?!\w)", re.I)


def _llano(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()).strip()


def frases(texto):
    """Separa el texto capturado en amenidades; ignora enlaces y respeta lo que va entre paréntesis."""
    t = re.sub(r"(https?://|www\.)\S+", "", texto or "")
    return [f for f in (x.strip(" .·-\n\t") for x in re.split(r"[,;·\n](?![^(]*\))|\.(?!\d)(?![^(]*\))", t)) if f]


def tiene(texto):
    """Categorías que el proyecto sí tiene registradas."""
    fs = [_llano(f) for f in frases(texto)]
    return {n for n, si, no in CATEGORIAS if any(si.search(f) and not (no and no.search(f)) for f in fs)}


def lista(texto):
    """Todo lo registrado, en el mismo orden, con la ortografía corregida."""
    out, vistos = [], set()
    for f in frases(texto):
        f = _FALTAS.sub(lambda m: ORTOGRAFIA[m[0].lower()], re.sub(r"\s+", " ", f))
        f = f[0].upper() + f[1:]
        if _llano(f) not in vistos:
            vistos.add(_llano(f)); out.append(f)
    return ", ".join(out)
