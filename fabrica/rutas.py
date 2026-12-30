"""Escena animada «mapa de recorrido»: una línea luminosa de un lugar a otro, con pines, nombres y el monto.

Para las historias que mueven plata o gente entre lugares ("de Córdoba a Silicon Valley", "la plata terminó en
las Islas Caimán"). El guion la pide con "ruta" en la escena:
    {"desde": "Córdoba, Argentina", "hasta": "San Francisco, Estados Unidos", "monto": "US$ 300 millones"}
y opcional "paradas": ["Montevideo, Uruguay"] (lugares en el medio, hasta 3).

El mapa sale de Natural Earth (dominio público), guardado liviano en datos/mapas/mundo.json.gz: países, provincias
argentinas y unas 2.500 ciudades. Si no encuentra un lugar, levanta un error y el montaje usa un clip como siempre.
Todo se dibuja con Pillow y se codifica con ffmpeg: no usa servicios pagos ni nada fuera de GitHub.
"""
import gzip
import json
import math
import re
import subprocess
import unicodedata
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from . import marca as mk
from . import util

W, H, FPS = 1080, 1920, 30
SS = 2  # se dibuja al doble y se achica: bordes suaves
ZONA = (110, 400, 970, 1010)  # donde tienen que entrar los lugares (arriba de los subtítulos, y=1160)
FONDO = (10, 22, 38)
TIERRA = (30, 45, 62)
TIERRA_MARCADA = (44, 66, 92)
BORDE = (62, 84, 108)
PROVINCIA = (78, 104, 134)
AMARILLO = (255, 212, 0)
BLANCO = (255, 255, 255)
OSCURO = (17, 17, 17)


def _n(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s).split()


@lru_cache(maxsize=1)
def datos():
    with gzip.open(util.RAIZ / "datos" / "mapas" / "mundo.json.gz", "rb") as f:
        return json.loads(f.read().decode("utf-8"))


ALIAS_PAIS = {"eeuu": "united states of america", "ee uu": "united states of america", "estados unidos":
              "united states of america", "usa": "united states of america", "reino unido": "united kingdom",
              "inglaterra": "united kingdom", "espana": "spain", "brasil": "brazil", "mexico": "mexico",
              "alemania": "germany", "francia": "france", "italia": "italy", "japon": "japan", "suiza": "switzerland",
              "china": "china", "uruguay": "uruguay", "chile": "chile", "paraguay": "paraguay", "bolivia": "bolivia",
              "peru": "peru", "colombia": "colombia", "venezuela": "venezuela", "panama": "panama", "rusia": "russia",
              "islas caiman": "cayman islands", "holanda": "netherlands", "paises bajos": "netherlands",
              "canada": "canada", "israel": "israel", "dubai": "united arab emirates", "emiratos": "united arab emirates",
              "argentina": "argentina"}


def buscar(lugar):
    """'Córdoba, Argentina' → (lon, lat, nombre corto, iso del país o None). None si no lo encuentra."""
    texto = str(lugar or "").strip()
    if not texto:
        return None
    partes = [p.strip() for p in texto.split(",") if p.strip()]
    nombre = " ".join(_n(partes[0]))
    pais = " ".join(_n(partes[-1])) if len(partes) > 1 else ""
    pais_en = ALIAS_PAIS.get(pais, pais)
    d = datos()
    candidatos = []
    for nom, pais_l, prov, lon, lat, pob in d["lugares"]:
        if " ".join(_n(nom)) == nombre:
            ok_pais = not pais_en or " ".join(_n(pais_l)) == pais_en or pais_en in " ".join(_n(pais_l))
            candidatos.append((ok_pais, pob, lon, lat, nom, pais_l))
    if candidatos:
        candidatos.sort(key=lambda c: (not c[0], -c[1]))
        ok, _, lon, lat, nom, pais_l = candidatos[0]
        if ok or not pais_en:
            return lon, lat, partes[0], _iso(pais_l)
    for p in d["provincias_ar"]:  # una provincia argentina
        if " ".join(_n(p["n"])) == nombre and (not pais_en or pais_en == "argentina"):
            return p["lx"], p["ly"], partes[0], "ARG"
    clave = ALIAS_PAIS.get(nombre, nombre)
    for p in d["paises"]:  # un país
        if clave in (" ".join(_n(p["en"])), " ".join(_n(p["n"]))):
            return p["lx"], p["ly"], partes[0], p["iso"]
    return None


def _iso(nombre_pais):
    for p in datos()["paises"]:
        if " ".join(_n(p["en"])) == " ".join(_n(nombre_pais)):
            return p["iso"]
    return None


class Vista:
    """Proyección simple (equirectangular con el ancho corregido por la latitud), ajustada a los lugares."""

    def __init__(self, puntos, zoom=1.0):
        lons = [p[0] for p in puntos]
        lats = [p[1] for p in puntos]
        self.lat0 = (max(lats) + min(lats)) / 2
        self.k = math.cos(math.radians(max(-70, min(70, self.lat0))))
        dx = max((max(lons) - min(lons)) * self.k, 1.2)
        dy = max(max(lats) - min(lats), 1.2)
        x0, y0, x1, y1 = ZONA
        self.s = min((x1 - x0) / dx, (y1 - y0) / dy) * 0.92 * zoom
        self.s = min(self.s, 260)  # nunca tan cerca que se pierda dónde estamos
        self.cx = (max(lons) + min(lons)) / 2
        self.cy = self.lat0
        self.ox, self.oy = (x0 + x1) / 2, (y0 + y1) / 2

    def xy(self, lon, lat, ss=1):
        return ((self.ox + (lon - self.cx) * self.k * self.s) * ss, (self.oy - (lat - self.cy) * self.s) * ss)

    def caja(self):
        """Lon/lat visibles (con margen), para no dibujar lo que queda afuera."""
        mlon = (W / 2 + 200) / (self.k * self.s)
        mlat = (H / 2 + 200) / self.s
        return self.cx - mlon * 1.6, self.cx + mlon * 1.6, self.cy - mlat * 1.6, self.cy + mlat * 1.6


def _base(vista, marcados):
    """El mapa de fondo (países, provincias si estamos en Argentina), dibujado una vez."""
    img = Image.new("RGB", (W * SS, H * SS), FONDO)
    d = ImageDraw.Draw(img)
    lon0, lon1, lat0, lat1 = vista.caja()
    datos_ = datos()
    for p in datos_["paises"]:
        if p["iso"] == "ATA":
            continue  # la Antártida deja una franja recta abajo y no suma
        for anillo in p["a"]:
            xs = [x for x, _ in anillo]
            if max(xs) - min(xs) > 180:
                continue  # los que cruzan la línea de cambio de fecha se dibujan mal
            if not any(lon0 <= x <= lon1 and lat0 <= y <= lat1 for x, y in anillo[:: max(1, len(anillo) // 12)]):
                continue
            pts = [vista.xy(x, y, SS) for x, y in anillo]
            d.polygon(pts, fill=TIERRA_MARCADA if p["iso"] in marcados else TIERRA)
            d.line(pts + [pts[0]], fill=BORDE, width=2 * SS // 2 + 1)
    if "ARG" in marcados and vista.s > 18:
        for p in datos_["provincias_ar"]:
            for anillo in p["a"]:
                pts = [vista.xy(x, y, SS) for x, y in anillo]
                d.line(pts + [pts[0]], fill=PROVINCIA, width=SS)
    # viñeta: el centro más claro, los bordes más oscuros, para que el ojo vaya a la ruta
    vin = Image.new("L", (W // 8, H // 8), 0)
    dv = ImageDraw.Draw(vin)
    dv.ellipse([-W // 16, H // 40, W // 8 + W // 16, H // 8 - H // 40], fill=255)
    vin = vin.filter(ImageFilter.GaussianBlur(14)).resize((W * SS, H * SS))
    oscuro = Image.new("RGB", (W * SS, H * SS), (4, 10, 18))
    img = Image.composite(img, oscuro, vin)
    return img.resize((W, H), Image.LANCZOS)


def _curva(a, b, n=80):
    """Arco suave de a a b (se curva hacia arriba, como una ruta aérea)."""
    (x0, y0), (x1, y1) = a, b
    dist = math.hypot(x1 - x0, y1 - y0)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - min(260, dist * 0.28)
    return [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t ** 2 * x1,
             (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t ** 2 * y1) for t in (i / n for i in range(n + 1))]


def _suave(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _rotulo(d, xy, texto, fnt, color=BLANCO, fondo=None, arriba=True):
    x, y = xy
    tw = d.textlength(texto, font=fnt)
    alto = fnt.size
    y = y - alto * 1.9 if arriba else y + alto * 0.9
    x = max(40 + tw / 2, min(W - 40 - tw / 2, x))
    if fondo:
        d.rounded_rectangle([x - tw / 2 - 22, y - 8, x + tw / 2 + 22, y + alto * 1.18], 16, fill=fondo)
        d.text((x, y), texto, font=fnt, fill=color, anchor="ma")
    else:
        d.text((x, y), texto, font=fnt, fill=color, anchor="ma", stroke_width=5, stroke_fill=OSCURO)


def clip_escena(ruta, segundos, destino):
    """Arma el clip (mp4 sin audio, 1080x1920) de la escena con el recorrido."""
    nombres = [ruta.get("desde")] + list(ruta.get("paradas") or [])[:3] + [ruta.get("hasta")]
    lugares = [buscar(x) for x in nombres if x]
    if len(lugares) < 2 or any(x is None for x in lugares):
        faltan = [n for n, l in zip([x for x in nombres if x], lugares) if l is None]
        raise ValueError(f"No encuentro en el mapa: {', '.join(map(str, faltan)) or 'faltan lugares'}")
    marcados = {l[3] for l in lugares if l[3]}
    vista = Vista([(l[0], l[1]) for l in lugares])
    base = _base(vista, marcados)
    pts = [vista.xy(l[0], l[1]) for l in lugares]
    tramos = [_curva(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    camino = [p for i, t in enumerate(tramos) for p in (t if i == 0 else t[1:])]
    f_lugar = mk.fuente("bold", 46)
    f_monto = mk.fuente("titulo", 92)
    monto = str(ruta.get("monto") or "").strip().upper()[:28]
    cuadros = max(int(segundos * FPS), FPS)
    # de qué lado va cada nombre: arriba, salvo que pegue con el borde o con el nombre de un lugar cercano
    lado = []
    for i, (x, y) in enumerate(pts):
        arriba = y > ZONA[1] + 120
        for j in range(i):
            if math.hypot(x - pts[j][0], y - pts[j][1]) < 170 and lado[j] == arriba:
                arriba = not arriba
        lado.append(arriba)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(destino)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for k in range(cuadros):
            t = k / max(1, cuadros - 1)
            # la cámara se acerca despacio (zoom lento) durante toda la escena
            z = 1.0 + 0.06 * _suave(t)
            cuadro = base.resize((int(W * z), int(H * z)), Image.BILINEAR)
            cx, cy = (cuadro.width - W) // 2, (cuadro.height - H) // 2
            cuadro = cuadro.crop((cx, cy, cx + W, cy + H))
            ajustar = lambda p: ((p[0] - W / 2) * z + W / 2, (p[1] - H / 2) * z + H / 2)  # noqa
            avance = _suave((t - 0.12) / 0.6)  # la línea se dibuja entre el 12% y el 72%
            n = max(2, int(len(camino) * avance))
            visible = [ajustar(p) for p in camino[:n]]
            capa = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
            dc = ImageDraw.Draw(capa)
            # brillo de la línea (a baja resolución, desenfocado)
            if avance > 0 and len(visible) > 1:
                brillo = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
                ImageDraw.Draw(brillo).line([(x / 4, y / 4) for x, y in visible], fill=AMARILLO + (200,), width=5,
                                            joint="curve")
                brillo = brillo.filter(ImageFilter.GaussianBlur(5)).resize((W * SS, H * SS), Image.BILINEAR)
                capa.alpha_composite(brillo)
                dc.line([(x * SS, y * SS) for x, y in visible], fill=AMARILLO + (255,), width=7 * SS, joint="curve")
                hx, hy = visible[-1]
                if avance < 1:  # la punta que viaja
                    dc.ellipse([(hx - 16) * SS, (hy - 16) * SS, (hx + 16) * SS, (hy + 16) * SS], fill=BLANCO + (255,))
            # pines: el origen aparece al principio; cada parada/destino cuando la línea llega
            for i, p in enumerate(pts):
                llega = 0.08 if i == 0 else 0.12 + 0.6 * (i / (len(pts) - 1))
                if t < llega:
                    continue
                pop = min(1.0, (t - llega) / 0.08)
                r = (18 + 10 * (1 - pop) * (pop > 0.6)) * pop
                x, y = ajustar(p)
                dc.ellipse([(x - r - 8) * SS, (y - r - 8) * SS, (x + r + 8) * SS, (y + r + 8) * SS],
                           fill=AMARILLO + (90,))
                dc.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=AMARILLO + (255,),
                           outline=OSCURO + (255,), width=3 * SS)
            capa = capa.resize((W, H), Image.LANCZOS)
            cuadro = cuadro.convert("RGBA")
            cuadro.alpha_composite(capa)
            d = ImageDraw.Draw(cuadro)
            for i, (p, l) in enumerate(zip(pts, lugares)):
                llega = 0.08 if i == 0 else 0.12 + 0.6 * (i / (len(pts) - 1))
                if t >= llega + 0.03:
                    x, y = ajustar(p)
                    _rotulo(d, (x, y), l[2].upper(), f_lugar, arriba=lado[i])
            if monto and t >= 0.74:  # el monto aparece cuando la plata llegó
                x, y = ajustar(pts[-1])
                y = min(max(y + 70, ZONA[1]), ZONA[3] - 40)
                _rotulo(d, (W / 2, y + 60), monto, f_monto, color=OSCURO, fondo=AMARILLO, arriba=False)
            proc.stdin.write(cuadro.convert("RGB").tobytes())
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg no pudo armar el mapa")
    return destino
