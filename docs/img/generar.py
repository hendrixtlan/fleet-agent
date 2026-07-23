"""Genera los diagramas del README en par claro/oscuro.

    python3 docs/img/generar.py

Estilo corporativo-tech: sans del sistema, neutros de grafito, acento indigo
para agentes IA, ambar para intervencion humana, conectores ortogonales y
fondos que igualan el lienzo de GitHub. Editar aqui y regenerar; no editar
los .svg a mano.
"""
import math
import pathlib

AQUI = pathlib.Path(__file__).parent

LIGHT = dict(bg="#FFFFFF", card="#F6F8FA", borde="#D1D9E0", ink="#1F2328",
             muted="#59636E", acc="#4F46E5", accfill="#EEF2FF",
             amb="#B45309", ambfill="#FDF3DE", sufijo="light")
DARK = dict(bg="#0D1117", card="#161B22", borde="#3D444D", ink="#E6EDF3",
            muted="#9198A1", acc="#818CF8", accfill="#20263F",
            amb="#E3A008", ambfill="#2E2410", sufijo="dark")

SANS = "-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"


# ── primitivas ──────────────────────────────────────────────────────────────

def txt(p, x, y, t, size=13, w=400, color=None, anchor="middle", ls=0):
    c = color or p["ink"]
    extra = f' letter-spacing="{ls}"' if ls else ""
    return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" '
            f'font-weight="{w}" fill="{c}" text-anchor="{anchor}"{extra}>{t}</text>')


def kicker(p, x, y, t):
    return txt(p, x, y, t, size=11, w=600, color=p["acc"], anchor="start", ls=2.5)


def etiqueta(p, x, y, t, color=None, anchor="middle"):
    """Etiqueta de arista: versalitas con tracking."""
    return txt(p, x, y, t.upper(), size=9.5, w=600, color=color or p["muted"],
               anchor=anchor, ls=1.1)


def card(p, x, y, w, h, titulo, sub=None, acento=False, chispa=False, rx=10):
    fill = p["accfill"] if acento else p["card"]
    stroke = p["acc"] if acento else p["borde"]
    s = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
         f'fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
    cy = y + h / 2
    if sub:
        s += txt(p, x + w / 2, cy - 3, titulo, size=13.5, w=600)
        s += txt(p, x + w / 2, cy + 15, sub, size=11, color=p["muted"])
    else:
        s += txt(p, x + w / 2, cy + 4, titulo, size=13.5, w=600)
    if chispa:
        bx, by = x + w - 4, y + 4
        s += (f'<circle cx="{bx}" cy="{by}" r="8.5" fill="{p["bg"]}" '
              f'stroke="{p["acc"]}" stroke-width="1.2"/>')
        s += estrella(p, bx, by, 4.5)
    return s


def estrella(p, cx, cy, r):
    """Chispa IA de cuatro puntas."""
    k = r * 0.27
    d = (f'M {cx} {cy-r} L {cx+k} {cy-k} L {cx+r} {cy} L {cx+k} {cy+k} '
         f'L {cx} {cy+r} L {cx-k} {cy+k} L {cx-r} {cy} L {cx-k} {cy-k} Z')
    return f'<path d="{d}" fill="{p["acc"]}"/>'


def flecha(p, puntos, color=None, w=1.5, dash=None):
    """Polilinea (conector ortogonal o recto) con chevron al final."""
    c = color or p["muted"]
    d = "M " + " L ".join(f"{x} {y}" for x, y in puntos)
    dd = f' stroke-dasharray="{dash}"' if dash else ""
    (x1, y1), (x2, y2) = puntos[-2], puntos[-1]
    a = math.atan2(y2 - y1, x2 - x1)
    s = f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}"{dd} stroke-linejoin="round"/>'
    for da in (2.7, -2.7):
        s += (f'<line x1="{x2}" y1="{y2}" x2="{x2 + 8*math.cos(a+da):.1f}" '
              f'y2="{y2 + 8*math.sin(a+da):.1f}" stroke="{c}" stroke-width="{w}" '
              f'stroke-linecap="round"/>')
    return s


def curva(p, x1, y1, x2, y2, comba=0, color=None, w=1.5, dash=None):
    c = color or p["muted"]
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / L * comba, my + dx / L * comba
    dd = f' stroke-dasharray="{dash}"' if dash else ""
    a = math.atan2(y2 - cy, x2 - cx)
    s = (f'<path d="M {x1} {y1} Q {cx:.1f} {cy:.1f} {x2} {y2}" fill="none" '
         f'stroke="{c}" stroke-width="{w}"{dd}/>')
    for da in (2.7, -2.7):
        s += (f'<line x1="{x2}" y1="{y2}" x2="{x2 + 8*math.cos(a+da):.1f}" '
              f'y2="{y2 + 8*math.sin(a+da):.1f}" stroke="{c}" stroke-width="{w}" '
              f'stroke-linecap="round"/>')
    return s


def reloj(p, cx, cy, r=30):
    s = (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{p["card"]}" '
         f'stroke="{p["borde"]}" stroke-width="1.5"/>')
    for a in (0, 90, 180, 270):
        rad = math.radians(a)
        s += (f'<line x1="{cx + (r-5)*math.cos(rad):.1f}" y1="{cy + (r-5)*math.sin(rad):.1f}" '
              f'x2="{cx + (r-2)*math.cos(rad):.1f}" y2="{cy + (r-2)*math.sin(rad):.1f}" '
              f'stroke="{p["muted"]}" stroke-width="1.5"/>')
    s += (f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy-14}" stroke="{p["ink"]}" '
          f'stroke-width="2" stroke-linecap="round"/>'
          f'<line x1="{cx}" y1="{cy}" x2="{cx+9}" y2="{cy+5}" stroke="{p["ink"]}" '
          f'stroke-width="2" stroke-linecap="round"/>'
          f'<circle cx="{cx}" cy="{cy}" r="2" fill="{p["ink"]}"/>')
    return s


def capas(p, cx, cy):
    """Capa semantica: pila de tres estratos, el superior en acento."""
    s = ""
    for i, (fill, stroke) in enumerate([(p["card"], p["borde"]),
                                        (p["card"], p["borde"]),
                                        (p["accfill"], p["acc"])]):
        y = cy + 22 - i * 22
        s += (f'<rect x="{cx-42}" y="{y}" width="84" height="16" rx="5" '
              f'fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
    return s


def minigrafo(p, cx, cy, r=40):
    pts = [(cx + r * math.cos(a), cy + r * math.sin(a))
           for a in [i * 2 * math.pi / 6 - math.pi / 2 for i in range(6)]]
    pts += [(cx - 11, cy + 4), (cx + 13, cy - 5)]
    aristas = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0),
               (0, 6), (2, 7), (4, 6), (6, 7), (1, 7), (5, 6)]
    s = ""
    for i, j in aristas:
        (x1, y1), (x2, y2) = pts[i], pts[j]
        s += (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
              f'stroke="{p["borde"]}" stroke-width="1.2"/>')
    for k, (x, y) in enumerate(pts):
        col = p["acc"] if k in (0, 6, 7) else p["muted"]
        s += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{col}"/>'
    return s


def persona(p, cx, cy, r=34, color=None):
    c = color or p["borde"]
    fill = p["ambfill"] if color else p["card"]
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" '
            f'stroke="{c}" stroke-width="1.5"/>'
            f'<circle cx="{cx}" cy="{cy-8}" r="7" fill="none" stroke="{p["ink"]}" '
            f'stroke-width="1.8"/>'
            f'<path d="M {cx-14} {cy+16} A 14 14 0 0 1 {cx+14} {cy+16}" fill="none" '
            f'stroke="{p["ink"]}" stroke-width="1.8" stroke-linecap="round"/>')


def documento(p, cx, cy):
    return (f'<rect x="{cx-9}" y="{cy-12}" width="18" height="24" rx="3" '
            f'fill="none" stroke="{p["muted"]}" stroke-width="1.5"/>'
            + "".join(f'<line x1="{cx-4}" y1="{cy-5+i*6}" x2="{cx+4}" y2="{cy-5+i*6}" '
                      f'stroke="{p["muted"]}" stroke-width="1.2"/>' for i in range(3)))


def svg(p, w, h, cuerpo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">'
            f'<rect width="{w}" height="{h}" fill="{p["bg"]}"/>{cuerpo}</svg>')


def encabezado(p, titulo, sub=None):
    s = kicker(p, 48, 52, "FRAUDE-ADK")
    s += txt(p, 48, 82, titulo, size=22, w=600, anchor="start")
    if sub:
        s += txt(p, 48, 104, sub, size=12.5, color=p["muted"], anchor="start")
    return s


# ── lamina I: arquitectura ─────────────────────────────────────────────────

def arquitectura(p):
    s = encabezado(p, "Arquitectura del sistema")
    # contenedor Google Cloud
    s += (f'<rect x="40" y="118" width="632" height="392" rx="14" fill="none" '
          f'stroke="{p["borde"]}" stroke-width="1.2"/>')
    s += etiqueta(p, 60, 141, "Google Cloud", anchor="start")
    # reloj
    s += reloj(p, 128, 300)
    s += txt(p, 128, 352, "Cloud Scheduler", w=600)
    s += txt(p, 128, 369, "un cron por flota", size=11, color=p["muted"])
    # flotas
    s += (f'<rect x="225" y="170" width="225" height="270" rx="12" '
          f'fill="{p["card"]}" stroke="{p["borde"]}" stroke-width="1.2"/>')
    s += etiqueta(p, 337, 194, "Flotas · Cloud Run Jobs")
    for i, nombre in enumerate(["top_vehiculos", "promedio_anual_producto", "…"]):
        s += card(p, 243, 210 + i * 72, 189, 54, nombre, "grafo origen instanciado",
                  acento=True, chispa=(nombre != "…"), rx=8)
    s += txt(p, 337, 430, "for_each en Terraform", size=11, color=p["muted"])
    # toolbox
    s += card(p, 500, 208, 150, 64, "MCP Toolbox", "privado · IAM")
    # spanner
    s += minigrafo(p, 575, 400)
    s += txt(p, 575, 462, "Spanner", w=600)
    s += txt(p, 575, 479, "GrafoFraude", size=11.5, w=600, color=p["acc"])
    # looker (fuera del perimetro)
    s += capas(p, 800, 208)
    s += txt(p, 800, 288, "Looker", w=600)
    s += txt(p, 800, 305, "capa semántica · la ontología", size=11, color=p["muted"])
    # conectores
    s += flecha(p, [(162, 300), (219, 300)])
    s += etiqueta(p, 191, 288, "jobs.run")
    s += flecha(p, [(450, 240), (494, 240)])
    s += etiqueta(p, 472, 228, "MCP")
    s += flecha(p, [(650, 240), (750, 240)])
    s += etiqueta(p, 700, 228, "API")
    s += flecha(p, [(337, 440), (337, 472), (545, 472), (545, 444)],
                color=p["acc"], w=1.8)
    s += etiqueta(p, 440, 464, "insert_or_update", color=p["acc"])
    return svg(p, 960, 540, s)


# ── lamina II: el grafo origen ─────────────────────────────────────────────

def grafo_origen(p):
    s = encabezado(p, "El grafo origen", "una sola definición del flujo; las flotas lo instancian con parámetros")
    Y = 300
    s += (f'<circle cx="70" cy="{Y}" r="11" fill="none" stroke="{p["borde"]}" '
          f'stroke-width="1.5"/><circle cx="70" cy="{Y}" r="4" fill="{p["muted"]}"/>')
    s += txt(p, 70, Y + 30, "start", size=11, color=p["muted"])
    s += card(p, 104, Y - 34, 172, 68, "analista_looker", "LlmAgent · tools Looker",
              acento=True, chispa=True)
    s += card(p, 316, Y - 34, 140, 68, "normalizar", "función determinista")
    s += card(p, 496, Y - 34, 180, 68, "patronador", "output_schema PatrónFraude",
              acento=True, chispa=True)
    # rombo
    cx, rr = 736, 42
    s += (f'<path d="M {cx} {Y-rr} L {cx+rr} {Y} L {cx} {Y+rr} L {cx-rr} {Y} Z" '
          f'fill="{p["card"]}" stroke="{p["borde"]}" stroke-width="1.2" '
          f'stroke-linejoin="round"/>')
    s += txt(p, cx, Y - 4, "score ≥", size=11, w=600)
    s += txt(p, cx, Y + 12, "umbral", size=11, w=600)
    # destinos
    s += card(p, 800, 138, 144, 64, "vaciar", "MERGE al grafo")
    s += txt(p, 872, 224, "→ GrafoFraude", size=11.5, w=600, color=p["acc"])
    s += persona(p, 860, 420, color=p["amb"])
    s += txt(p, 860, 474, "revisión humana", w=600)
    s += txt(p, 860, 491, "→ RevisiónPendiente", size=11, color=p["muted"])
    # conectores
    s += flecha(p, [(81, Y), (100, Y)])
    s += flecha(p, [(276, Y), (312, Y)])
    s += etiqueta(p, 294, Y - 14, "hallazgos")
    s += flecha(p, [(456, Y), (492, Y)])
    s += flecha(p, [(676, Y), (690, Y)])
    s += etiqueta(p, 683, Y - 14, "patrón")
    s += flecha(p, [(cx, Y - rr), (cx, 170), (796, 170)])
    s += etiqueta(p, 724, 222, "auto", anchor="end")
    s += flecha(p, [(cx, Y + rr), (cx, 420), (822, 420)], color=p["amb"], w=1.8)
    s += etiqueta(p, 724, 392, "humano", color=p["amb"], anchor="end")
    return svg(p, 960, 540, s)


# ── lamina III: el patron ──────────────────────────────────────────────────

def patron(p):
    s = encabezado(p, "El patrón",
                   "ejecutó A → turnó a B → aplicó C · sobre el mismo activo")
    A, B, V = (280, 230), (470, 404), (660, 230)
    # camino del fraude (debajo de los nodos)
    s += curva(p, A[0] + 36, A[1] - 10, V[0] - 58, V[1] - 4, comba=-30,
               color=p["acc"], w=2)
    s += etiqueta(p, 470, 158, "ejecutó · acción A · t1", color=p["acc"])
    s += curva(p, A[0] + 22, A[1] + 28, B[0] - 32, B[1] - 30, comba=12,
               color=p["acc"], w=2)
    s += etiqueta(p, 322, 336, "turnó_a · t2", color=p["acc"])
    s += curva(p, B[0] + 26, B[1] - 24, V[0] - 30, V[1] + 38, comba=12,
               color=p["acc"], w=2)
    s += etiqueta(p, 626, 336, "aplicó · proc C · t3", color=p["acc"])
    # proveniencia
    C = (830, 430)
    s += curva(p, A[0] + 28, A[1] + 24, C[0] - 68, C[1] - 14, comba=84,
               dash="4 5", w=1.2)
    s += curva(p, B[0] + 30, B[1] + 12, C[0] - 68, C[1] + 4, comba=8,
               dash="4 5", w=1.2)
    s += etiqueta(p, 700, 486, "detectado_en · score")
    # nodos
    s += persona(p, *A)
    s += txt(p, A[0], A[1] - 52, "operador a", size=12.5, w=600)
    s += persona(p, *B)
    s += txt(p, B[0], B[1] + 58, "operador b", size=12.5, w=600)
    s += (f'<rect x="{V[0]-40}" y="{V[1]-40}" width="80" height="80" rx="14" '
          f'fill="{p["card"]}" stroke="{p["borde"]}" stroke-width="1.5" '
          f'transform="rotate(45 {V[0]} {V[1]})"/>')
    s += (f'<rect x="{V[0]-11}" y="{V[1]-9}" width="22" height="18" rx="3" '
          f'fill="none" stroke="{p["ink"]}" stroke-width="1.8"/>'
          f'<line x1="{V[0]-11}" y1="{V[1]-2}" x2="{V[0]+11}" y2="{V[1]-2}" '
          f'stroke="{p["ink"]}" stroke-width="1.4"/>')
    s += txt(p, V[0], V[1] - 66, "activo v", size=12.5, w=600)
    # corrida
    s += (f'<rect x="{C[0]-62}" y="{C[1]-30}" width="124" height="60" rx="10" '
          f'fill="{p["card"]}" stroke="{p["borde"]}" stroke-width="1.2"/>')
    s += documento(p, C[0] - 36, C[1])
    s += txt(p, C[0] + 12, C[1] - 2, "corrida", size=13, w=600)
    s += txt(p, C[0] + 12, C[1] + 15, "proveniencia", size=10.5, color=p["muted"])
    s += txt(p, 480, 520,
             "Tres aristas, un camino: la consulta GQL encuentra exactamente esta figura.",
             size=12, color=p["muted"])
    return svg(p, 960, 540, s)


if __name__ == "__main__":
    laminas = {"arquitectura": arquitectura, "grafo-origen": grafo_origen, "patron": patron}
    for nombre_l, fn in laminas.items():
        for p in (LIGHT, DARK):
            destino = AQUI / f"{nombre_l}-{p['sufijo']}.svg"
            destino.write_text(fn(p), encoding="utf-8")
            print("→", destino)
