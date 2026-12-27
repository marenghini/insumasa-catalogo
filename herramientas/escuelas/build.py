#!/usr/bin/env python3
"""Arma escuelas/index.html (insumasa.com.ar/escuelas) a partir de index.html.

Se corre cada vez que cambia index.html o las listas de escuelas, ANTES de publicar:
    python3 herramientas/escuelas/build.py

- Toma el catálogo de la app principal y deja solo almacén, lácteos, quesos, fiambres,
  conservas, especias, dulces, azúcares, harinas, galletitas y cereales en tamaños chicos
  (saca pastelería y bultos grandes).
- Suma productos de Muy Barato (muybarato.json; costo = promo bulto -3 %, se vende con MARGEN_MB) y de la
  lista de bebidas de Leoni (bebidas.json, precio = costo; se vende con MARGEN_BEBIDAS).
- Repetidos (mismo producto en dos listas): se muestra el más caro y el panel indica
  dónde conviene comprarlo (ALTERNATIVAS).
"""
import json, re, math, os, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
MARGEN_BEBIDAS = 0.25          # 25 % sobre el costo de Leoni (desde 26/12, antes 30 %)
MARGEN_MB = 0.15               # 15 % sobre el costo de Muy Barato (desde 26/12; antes se vendía al precio de la lista)
LISTA_MB = "11/12/2026"
LISTA_BEB = "24/12/2026"

h = open(os.path.join(RAIZ, "index.html"), encoding="utf-8").read()

def grab(name):
    m = re.search(r"^const %s = (\{.*\});$" % name, h, re.M)
    return m, json.loads(m.group(1))

mD, DATA = grab("DATA")
mC, CAMBIOS = grab("CAMBIOS")
mS, SOLO = grab("SOLO_LISTAS")
mA, ALT = grab("ALTERNATIVAS")
ocultar = json.loads("[" + re.search(r"ocultar: \[(.*?)\]", h).group(1) + "]")

def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")

def kilos(n):
    """Tamaño del envase en kg/L según el nombre (None si no dice)."""
    s = norm(n)
    m = list(re.finditer(r"(\d+(?:[.,]\d+)?)\s*(kg|kilo|k|l|lt|lts|g|gr|grs|ml|cc)\b", s))
    if not m: return None
    v = float(m[-1].group(1).replace(",", ".")); u = m[-1].group(2)
    return v if u in ("kg", "kilo", "k", "l", "lt", "lts") else v / 1000

# ---------- 1) Productos de la app principal ----------
RUBROS_APP = {"Almacén", "Lácteos", "Quesos", "Fiambres", "Paladini", "Latas y conservas", "Especias",
              "Dulces y untables", "Azúcares y sales", "Harinas y féculas", "Galletitas y bizcochuelos",
              "Cereales y granolas", "Margarinas y grasas"}
# se quedan aunque sean bultos grandes (se venden fraccionados por kilo)
SIEMPRE = {"P-TP_000387", "P-NuevoA0276", "P-TP_000119"}   # azúcar común x 10 kg, Ledesma x 10 kg, fécula de maíz x 10 kg
NO_VA = re.compile(r"micky|pasta untable|caviwa|mantecol|impalpable|sideral|mascabo|anti humedad|granulado taxonera|"
                   r"algarroba|harina de almendra|salvado|semol|bizcochuelo|merengu|merengon|tapitas|tarteleta|pionono|"
                   r"marrasquino|guindela|pulpa frutilla|higos|negra circe|negra x 10|salsa para pizza|repostero", re.I)
def va_app(i):
    nm = CAMBIOS.get(i["id"], {}).get("n", i["n"])
    c = CAMBIOS.get(i["id"], {}).get("c", i["c"])
    if i["id"] in ocultar or c not in RUBROS_APP: return False
    if i["id"] in SIEMPRE: return True
    if NO_VA.search(norm(nm)): return False
    if c == "Margarinas y grasas" and "grasa bovina" not in norm(nm): return False
    k = kilos(nm)
    if k is not None and k >= 6: return False        # tamaños grandes afuera (10, 20, 25 kg…)
    return True

items = [dict(i) for i in DATA["items"] if va_app(i)]
RENOMBRE = {"Galletitas y bizcochuelos": "Galletitas y alfajores", "Margarinas y grasas": "Aceites y aderezos"}
for i in items:   # rubros con otro nombre en escuelas
    c = CAMBIOS.get(i["id"], {}).get("c", i["c"])
    if c == "Almacén" and re.search(r"^(aceite|rocio)", norm(CAMBIOS.get(i["id"], {}).get("n", i["n"]))):
        i["c"] = "Aceites y aderezos"; CAMBIOS.get(i["id"], {}).pop("c", None); continue
    if c in RENOMBRE:
        i["c"] = RENOMBRE[c]; CAMBIOS.get(i["id"], {}).pop("c", None)

# ---------- 2) Muy Barato ----------
RUBRO_MB = {"ACEITES": "Aceites y aderezos", "VINAGRES Y ADERE": "Aceites y aderezos", "ENCURTIDOS": "Latas y conservas",
            "CALDOS Y SOPAS": "Almacén", "CEREALES Y VEGET": "Arroz, fideos y legumbres", "FIDEOS SECOS": "Arroz, fideos y legumbres",
            "CONSERVAS": "Latas y conservas", "DULCES": "Dulces y untables", "DULCES UNTABLES": "Dulces y untables",
            "ENDULZANTES": "Azúcares y sales", "FIAMBRES": "Fiambres", "HARINAS Y DERIVA": "Harinas y féculas",
            "INFUSIONES": "Infusiones", "LACTEOS": "Lácteos", "LECHE LIQUIDA": "Lácteos", "LECHES Y CACAO": "Lácteos",
            "QUESOS": "Quesos", "CEREALES": "Cereales y granolas", "PANIFICADOS-REPO": "Panificados",
            "GALLETITAS": "Galletitas y alfajores", "GOLOSINAS": "Galletitas y alfajores", "PREMEZCLAS": "Postres y gelatinas",
            "JUGOS": "Jugos y aguas", "MANT DE LA CASA": "Limpieza", "PAPEL Y ROLLOS": "Papel y descartables",
            "DESCARTABLES": "Papel y descartables", "VAJILLA": "Papel y descartables"}
def rubro_mb(r):
    if r["top"] == "CONDIMENTOS": return "Azúcares y sales" if r["sub"] == "SAL" else "Especias"
    if r["top"] == "PREMEZCLAS" and r["sub"] == "COMIDAS LISTAS Y": return "Almacén"
    return RUBRO_MB[r["top"]]

MIN = {"x", "de", "del", "la", "el", "en", "con", "sin", "y", "a", "para", "c/", "s/"}
def lindo(n):
    """'ACEITE GIRASOL "NATURA" x 900cc' -> 'Aceite girasol Natura x 900 cc'"""
    s = n.replace("´", "'").strip()
    s = re.sub(r'"([^"]+)"', lambda m: m.group(1).title(), s)
    s = re.sub(r"\s+", " ", s)
    out = []
    for k, w in enumerate(s.split(" ")):
        if w.isupper() and not re.search(r"\d", w):
            lw = w.lower()
            w = lw if (k > 0 and lw in MIN) else (lw[:1].upper() + lw[1:])
        elif k == 0: w = w[:1].upper() + w[1:].lower()
        out.append(w)
    s = " ".join(out)
    s = re.sub(r"\b[Xx]\s*(?=\d)", "x ", s)
    s = re.sub(r"(\d)\s*(grs?|gr\.)\b", r"\1 g", s, flags=re.I)
    s = re.sub(r"(\d)\s*(kgs?|kilos?)\b", r"\1 kg", s, flags=re.I)
    s = re.sub(r"(\d)\s*(lts?|litros?)\b\.?", r"\1 L", s, flags=re.I)
    s = re.sub(r"(\d)\s*(cc|c\.c\.)\b", r"\1 cc", s, flags=re.I)
    s = re.sub(r"(\d)\s*ml\b", r"\1 ml", s, flags=re.I)
    return s[:1].upper() + s[1:]

mb = json.load(open(os.path.join(AQUI, "muybarato.json"), encoding="utf-8"))
# El panel calcula la ganancia como  precio de venta - (precio de lista x 0,85).  Para Muy Barato y Leoni
# el costo real es otro, así que en DATA se guarda costo / 0,85 (así la cuenta del panel da el costo real)
# y el precio que ve el cliente va en CAMBIOS.
DESC_PANEL = 0.85
MB_DESC = 0.97          # Muy Barato: precio promo bulto menos 3 %
MB_RATIO = 1.087        # promo bulto ≈ precio / 1,087 cuando la lista no lo muestra (*,***.**)
nuevos = []
for r in mb:
    pid = "B-" + r["cod"]
    costo = (r.get("pb") or r["p"] / MB_RATIO) * MB_DESC
    nuevos.append({"id": pid, "n": lindo(r["n"]), "p": round(costo / DESC_PANEL), "c": rubro_mb(r)})
    CAMBIOS.setdefault(pid, {})["p"] = int(math.ceil(costo * (1 + MARGEN_MB) / 10) * 10)

# ---------- 3) Bebidas (Leoni): precio de la lista = costo; DATA guarda costo/0,85 y CAMBIOS el precio de venta ----------
beb = json.load(open(os.path.join(AQUI, "bebidas.json"), encoding="utf-8"))
for r in beb:
    pid = "V-" + r["cod"]
    n = lindo(r["n"]).replace("Agua mineral", "Agua mineral").replace("Bidon", "bidón")
    nuevos.append({"id": pid, "n": n, "p": round(r["p"] / DESC_PANEL), "c": "Jugos y aguas"})
    CAMBIOS.setdefault(pid, {})["p"] = int(math.ceil(r["p"] * (1 + MARGEN_BEBIDAS) / 10) * 10)

# ---------- 4) Repetidos: se ve el más caro; el panel avisa dónde comprar el más barato ----------
REPETIDOS = [  # (id app principal, id Muy Barato): mismo producto, misma marca y tamaño
    ("T-MAN200", "B-4148"), ("T-MAN100", "B-4147"), ("T-CRE350", "B-4145"), ("T-CRE200", "B-4144"),
    ("P-TP_000535", "B-427"), ("P-TP_000532", "B-487"),
]
todos = {i["id"]: i for i in items + nuevos}
precio_venta = lambda pid: CAMBIOS.get(pid, {}).get("p", todos[pid]["p"])
for a, b in REPETIDOS:
    if a not in todos or b not in todos: continue
    caro, barato = (a, b) if precio_venta(a) >= precio_venta(b) else (b, a)
    todos.pop(barato)
    SOLO[barato + "-E"] = {"n": (CAMBIOS.get(barato, {}).get("n") or [x for x in items + nuevos if x["id"] == barato][0]["n"]),
                           "p": [x for x in items + nuevos if x["id"] == barato][0]["p"]}
    ALT.setdefault(caro, []).append(barato + "-E")

# ---------- 5) Ajustes pedidos por Gonzalo (26/12) ----------
SACAR = {"P-TP_000536", "P-NuevoA0156", "P-NuevoA0224", "P-NuevoA0155",   # aceites de oliva Peppino 1/2/5 L y extra virgen 500
         "B-20",                                                          # jugo de limón Costa del Sol 500 ml (queda el de 960 ml)
         # yerbas: solo la marca más barata (Rosamonte) y la más cara (Playadito), en 500 g y 1 kg
         "B-281", "B-1954", "B-1953", "B-4853", "B-4544", "B-4851", "B-4850", "B-4848", "B-4849",
         "B-5366", "B-4633", "B-3875", "B-4917", "B-4862",
         # aguas: solo 1 a 2,25 L (salen 500/600/750 ml y el bidón)
         "V-704", "V-718", "V-715", "V-713", "V-703"}
ACEITES_MB_QUEDAN = {"B-6044", "B-6163"}                                  # Natura 900 cc y el más económico (Azize 900 cc)
MARCAS_ADEREZOS = re.compile(r"hellmann|natura|savora", re.I)             # mayonesas, mostazas y ketchup: solo marcas conocidas
RUBROS_FUERA = {"Limpieza"}
def queda(i):
    pid, n = i["id"], norm(i["n"])
    if pid in SACAR or i["c"] in RUBROS_FUERA: return False
    if pid.startswith("B-") and i["c"] == "Aceites y aderezos" and re.search(r"aceite|rocio vegetal|fritolim", n) and pid not in ACEITES_MB_QUEDAN:
        return False
    if re.search(r"^(mayonesa|mostaza|ketchup)", n) and not MARCAS_ADEREZOS.search(n): return False
    return True
todos = {k: v for k, v in todos.items() if queda(v)}
# productos con muchas marcas (Muy Barato): queda la marca más barata y la más cara de cada tipo
import sys; sys.path.insert(0, AQUI)
from marcas import elegir
mb_vivos = [r for r in mb if "B-" + r["cod"] in todos]
fuera_marca, info_marcas = elegir(mb_vivos)
for cod in fuera_marca: todos.pop("B-" + cod, None)
json.dump([{"tipo": t, "marcas": n, "barata": b, "cara": c} for t, n, b, c, _ in sorted(info_marcas)],
          open(os.path.join(AQUI, "marcas_elegidas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
# si salió el aceite Costa del Sol de Muy Barato, vuelve el de Peppino (900 ml)
for a, b in REPETIDOS:
    if b not in todos and a not in todos and a.startswith("P-TP_00053"):
        orig = [x for x in items if x["id"] == a]
        if orig: todos[a] = orig[0]; ALT.get(b, None)
# aceites, aderezos y vinagres: si el mismo producto viene en varios tamaños, queda solo el más chico
def base(n):
    s = norm(n)
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"\bx?\s*\d+(?:[.,]\d+)?\s*(kg|kilo|k|l|lt|lts|g|gr|grs|ml|cc|un|unid|unidades)\b\.?", " ", s)
    s = re.sub(r"\bx\b|\bdp\b|\bpet\b|\bpouch\b", " ", s)
    return " ".join(s.replace('"', " ").split())
grupos = {}
for k, v in todos.items():
    kg = kilos(CAMBIOS.get(k, {}).get("n", v["n"]))
    if kg is None or k in SIEMPRE or v.get("f") or v["c"] != "Aceites y aderezos": continue   # solo aceites, aderezos y vinagres
    grupos.setdefault((v["c"], base(CAMBIOS.get(k, {}).get("n", v["n"]))), []).append((kg, k))
sacados_tam = []
for g, lst in grupos.items():
    if len(lst) < 2: continue
    lst.sort()
    for kg, k in lst[1:]:
        sacados_tam.append((todos[k]["n"], lst[0][1])); todos.pop(k)
final = list(todos.values())
CATS = ["Almacén", "Aceites y aderezos", "Arroz, fideos y legumbres", "Harinas y féculas", "Azúcares y sales",
        "Lácteos", "Quesos", "Fiambres", "Paladini", "Latas y conservas", "Especias", "Dulces y untables",
        "Infusiones", "Cereales y granolas", "Galletitas y alfajores", "Panificados", "Postres y gelatinas",
        "Jugos y aguas", "Limpieza", "Papel y descartables"]
usados = {i["c"] for i in final}
DATA2 = {"cats": [c for c in CATS if c in usados] + sorted(usados - set(CATS)), "items": final}

# ---------- 5) Armar la página ----------
e = h
e = e[:mD.start(1)] + json.dumps(DATA2, ensure_ascii=False, separators=(",", ":")) + e[mD.end(1):]
def rep(name, obj):
    global e
    m = re.search(r"^const %s = (\{.*\});$" % name, e, re.M)
    e = e[:m.start(1)] + json.dumps(obj, ensure_ascii=False) + e[m.end(1):]
rep("CAMBIOS", CAMBIOS); rep("SOLO_LISTAS", SOLO); rep("ALTERNATIVAS", ALT)

def sub(a, b, n=1):
    global e
    assert a in e, a
    e = e.replace(a, b) if n == 0 else e.replace(a, b, n)

# íconos de los rubros nuevos (reusa los de la app)
m = re.search(r"^const ICONS = (\{.*?\});$", e, re.M)
icons = json.loads(m.group(1))
for nuevo, viejo in {"Aceites y aderezos": "Almacén", "Arroz, fideos y legumbres": "Almacén", "Infusiones": "Almacén",
                     "Galletitas y alfajores": "Galletitas y bizcochuelos", "Panificados": "Harinas y féculas",
                     "Postres y gelatinas": "Repostería", "Jugos y aguas": "Lácteos", "Limpieza": "Utensilios",
                     "Papel y descartables": "Moldes y descartables"}.items():
    icons.setdefault(nuevo, icons.get(viejo, ""))
e = e[:m.start(1)] + json.dumps(icons, ensure_ascii=False) + e[m.end(1):]

sub('const LISTA = id => ({P:"Peppino",M:"Dismac",D:"Districar",L:"Paladini",T:"Tonadita"})',
    'const LISTA = id => ({P:"Peppino",M:"Dismac",D:"Districar",L:"Paladini",T:"Tonadita",B:"Muy Barato",V:"Leoni (bebidas)"})')
# textos
sub("<title>InsuMasa · Catálogo y pedidos</title>", "<title>InsuMasa · Escuelas y comedores</title>")
sub('content="Catálogo de InsuMasa, Venado Tuerto. Elegí tus productos y mandá el pedido por WhatsApp."',
    'content="InsuMasa para comedores de escuelas y geriátricos: almacén, lácteos, fiambres, galletitas, jugos y limpieza. Pedí por WhatsApp."')
sub("<p>Distribuidora mayorista y minorista · Del depósito a tu horno</p>", "<p>Escuelas y comedores · Del depósito a tu cocina</p>")
sub('placeholder="Buscar: harina, levadura, dulce de leche…"', 'placeholder="Buscar: arroz, leche, galletitas, jugo…"')
sub('<button class="chip" data-view="pur" aria-pressed="false">Puratos</button>\n', "")
# sin calculadora de recetas Puratos
e = re.sub(r"\n  h\+=`<div class=\"card calc\">.*?`;", "", e, count=1)
sub('    b(`data-m="rec"`,"🧮 Calculadora de recetas","",false) +\n', "")
# el buscador mira solo el nombre del producto (si no, "arroz" trae todos los fideos del rubro "Arroz, fideos y legumbres")
sub('DATA.items.forEach(i=>i.k = norm(i.n+" "+i.c));', 'DATA.items.forEach(i=>i.k = norm(i.n));')
sub('function claveBusqueda(i){ return " " + _tokens(i.n + " " + i.c).join(" ") + " "; }', 'function claveBusqueda(i){ return " " + _tokens(i.n).join(" ") + " "; }')
# carrito, favoritos y datos aparte de la app principal
for k in ["im-cart", "im-datos", "im-favs", "im-last", "im-inst-x"]:
    e = e.replace('"%s"' % k, '"ie-%s"' % k[3:])
sub('const ORIGEN = REF_HOY || store.get("im-ref","directo");', 'const ORIGEN = "escuelas" + (REF_HOY ? "-" + REF_HOY : "");')
# archivos de la raíz del sitio
e = e.replace('"img/', '"/img/').replace("'img/", "'/img/")
sub('<link rel="manifest" href="manifest.webmanifest">', '<link rel="manifest" href="/escuelas/manifest.webmanifest">')
sub('<link rel="apple-touch-icon" href="icon-192.png">', '<link rel="apple-touch-icon" href="/icon-192.png">')
sub('navigator.serviceWorker.register("sw.js")', 'navigator.serviceWorker.register("/sw.js")')
sub('<meta name="apple-mobile-web-app-title" content="InsuMasa">', '<meta name="apple-mobile-web-app-title" content="InsuMasa Escuelas">')
e = e.replace('content="https://insumasa.netlify.app/"', 'content="https://www.insumasa.com.ar/escuelas/"')
e = e.replace("og:title\" content=\"InsuMasa · Hacé tu pedido online\"", "og:title\" content=\"InsuMasa · Escuelas y comedores\"")
e = e.replace('content="https://insumasa.netlify.app/og.jpg"', 'content="https://www.insumasa.com.ar/og.jpg"')

os.makedirs(os.path.join(RAIZ, "escuelas"), exist_ok=True)
open(os.path.join(RAIZ, "escuelas", "index.html"), "w", encoding="utf-8").write(e)
man = json.load(open(os.path.join(RAIZ, "manifest.webmanifest"), encoding="utf-8"))
man.update({"name": "InsuMasa · Escuelas y comedores", "short_name": "InsuMasa Escuelas", "start_url": "/escuelas/",
            "scope": "/escuelas/", "id": "/escuelas/", "description": "Pedidos para comedores de escuelas y geriátricos"})
json.dump(man, open(os.path.join(RAIZ, "escuelas", "manifest.webmanifest"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

from collections import Counter
print(len(final), "productos:", dict(Counter(i["c"] for i in final)))
print("sacados por tamaño (queda el más chico):", len(sacados_tam), "· por marca:", len(fuera_marca))
json.dump(sacados_tam, open(os.path.join(AQUI, "sacados_tamano.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("app principal:", len(items), "· Muy Barato:", sum(1 for i in final if i["id"].startswith("B-")),
      "· bebidas:", sum(1 for i in final if i["id"].startswith("V-")))
