"""Fotos reales de época para las historias (Wikimedia Commons, solo con licencia libre).

Las busca con lo que propone el guion ("fotos_buscar": nombre completo de la persona, la empresa, el lugar),
se queda con las que tienen licencia libre (dominio público, CC0, CC BY, CC BY-SA) y que nombran lo buscado en
su título o descripción, y las baja a la carpeta de trabajo. El montaje las suma como opciones de fondo (la IA
que mira los fondos decide si muestran lo que se dice) y, si salen, llevan el sello "FOTO REAL" y el crédito va
en la descripción. Si Commons no responde, el video sale igual con los clips de siempre.
"""
import re
from pathlib import Path

from . import util

MAX_FOTOS = 6
POR_BUSQUEDA = 3


def _clave(consulta):
    """Palabras que tienen que aparecer en el texto de la foto: las largas de la búsqueda (apellidos, marcas)."""
    from .banco_laplata import normal
    palabras = [p for p in normal(consulta).split() if len(p) >= 4 and not p.isdigit()]
    return palabras[-2:] if len(palabras) > 2 else palabras


def buscar(consultas, carpeta, maximo=MAX_FOTOS):
    """Devuelve opciones de fondo [{id, link, foto, propio, real, credito, consulta}] (puede ser una lista vacía)."""
    from . import banco_laplata as bl
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    salida, vistos = [], set()
    for consulta in [str(c).strip() for c in (consultas or []) if str(c).strip()][:4]:
        claves = _clave(consulta)
        try:
            imagenes = bl.buscar_commons(consulta, limite=20)
        except Exception as e:  # noqa
            util.log("Commons no respondió:", util.ocultar(e))
            continue
        elegidas = 0
        for img in sorted(imagenes, key=lambda x: x.get("orden", 999)):
            if elegidas >= POR_BUSQUEDA or len(salida) >= maximo:
                break
            if img["titulo"] in vistos or img["mime"] not in ("image/jpeg", "image/png"):
                continue
            if min(img["ancho"], img["alto"]) < 500 or not bl.licencia_ok(img["licencia"]):
                continue
            texto = bl.normal(img["texto"])
            if claves and not all(k in texto for k in claves):
                continue  # que la foto sea de lo que buscamos, no de algo parecido
            ruta = carpeta / f"real_{len(salida):02d}.jpg"
            if not bl.bajar_imagen(img["url"], str(ruta)):
                continue
            vistos.add(img["titulo"])
            autor = re.sub(r"\s+", " ", img.get("autor") or "").strip() or "autor desconocido"
            salida.append({"id": "wm-" + re.sub(r"\W+", "-", img["titulo"])[:80], "link": str(ruta), "dur": 99,
                           "thumb": "", "foto": True, "propio": True, "real": True, "consulta": consulta,
                           "claves": set(claves),
                           "credito": f'{autor} ({img["licencia"]}, Wikimedia Commons)'})
            elegidas += 1
    util.log("Fotos reales de Commons:", [f'{x["consulta"]}: {x["credito"]}' for x in salida] or "ninguna")
    return salida


def para_escena(fotos, texto_escena, indice):
    """Las fotos que conviene ofrecer en esta escena: las que nombran algo que dice la voz, y en las 2 primeras
    escenas todas (ahí va lo más fuerte)."""
    from .banco_laplata import normal
    t = normal(texto_escena)
    if indice < 2:
        return list(fotos)
    return [f for f in fotos if f.get("claves") and any(k in t for k in f["claves"])]
