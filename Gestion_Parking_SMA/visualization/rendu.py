"""Rendu HTML/SVG de la simulation.

Ce module ne dépend ni de Solara ni de Mesa : il lit seulement l'état du
modèle et renvoie une chaîne HTML (carte SVG + tableau de bord).
Les voitures glissent d'une case à l'autre grâce à une animation CSS
(position précédente -> position actuelle) rejouée à chaque rendu.
"""
import html

CW, CH = 110, 120          # taille d'une case (unités SVG)
ANIM = 0.42                # durée de l'animation d'un déplacement (s)

ETATS_PLACE = {
    #            remplissage, contour,  texte AR,   texte FR
    "libre":    ("#16a34a", "#4ade80" , "Libre"),
    "réservée": ("#f59e0b", "#fbbf24" , "Réservée"),
    "occupée":  ("#dc2626", "#f87171" , "Occupée"),
}

CSS = """
.pk-root{font-family:"Segoe UI",Tahoma,Arial,sans-serif;background:#0b1220;color:#e5e7eb;
 border-radius:22px;padding:16px;display:flex;flex-direction:column;gap:14px;
 box-shadow:0 10px 40px rgba(0,0,0,.35)}
.pk-head{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}
.pk-title{font-size:22px;font-weight:700}
.pk-sub{color:#94a3b8;font-size:13px}
.pk-badge{padding:6px 14px;border-radius:999px;font-weight:700;font-size:14px}
.pk-stage{width:100%;height:auto;display:block;border-radius:18px}
.pk-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.pk-kpi{background:#111a2c;border:1px solid #1f2b44;border-radius:14px;padding:10px 12px}
.pk-kpi b{display:block;font-size:24px;margin-top:2px;line-height:1.1}
.pk-kpi small{color:#94a3b8;font-size:12px}
.pk-bar{height:8px;background:#1e293b;border-radius:99px;overflow:hidden;margin-top:6px}
.pk-bar>i{display:block;height:100%;border-radius:99px}
.pk-cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px}
.pk-card{background:#111a2c;border:1px solid #1f2b44;border-radius:14px;padding:12px}
.pk-card h4{margin:0 0 8px;font-size:15px;color:#e5e7eb}
.pk-log{font-size:13px;padding:5px 8px;margin-bottom:4px;background:#0e1626;border-radius:8px;
 border-left:4px solid #64748b;direction:ltr;text-align:left;color:#dbe4f3}
.pk-log span{color:#64748b;margin-right:6px}
@keyframes pk-slide{from{transform:translate(var(--dx),var(--dy))}to{transform:translate(0,0)}}
@keyframes pk-rot{from{transform:rotate(var(--r0))}to{transform:rotate(var(--r1))}}
.pk-slide{animation:pk-slide ANIM_Ss linear both}
""".replace("ANIM_S", str(ANIM))


# ---------------------------------------------------------------------- géométrie
def _haut_rangee(m, y):
    """Ordonnée (px) du haut de la rangée y (y=0 est en bas de la grille)."""
    return (m.HAUTEUR - 1 - y) * CH


def _px(m, case, phase=None):
    """Centre (px) d'une case ; deux files sur la route (entrée / sortie)."""
    x, y = case
    cx = x * CW + CW / 2
    cy = _haut_rangee(m, y) + CH / 2
    if y == m.Y_ROUTE:
        if phase == "vers_place":
            cy -= 17
        elif phase == "vers_sortie":
            cy += 17
    return cx, cy


def _couleur_taux(t):
    return "#22c55e" if t < 60 else ("#f59e0b" if t < 85 else "#ef4444")


# ---------------------------------------------------------------------- décor
def _decor(m):
    sw, sh = m.LARGEUR * CW, m.HAUTEUR * CH
    cap = m.CAPACITE_ATTENTE
    y_haut, y_route = _haut_rangee(m, m.Y_HAUT), _haut_rangee(m, m.Y_ROUTE)
    y_bas, y_att = _haut_rangee(m, m.Y_BAS), _haut_rangee(m, m.Y_ATTENTE)
    d = [
        '<defs><pattern id="pk-hach" width="18" height="18" patternUnits="userSpaceOnUse" '
        'patternTransform="rotate(45)"><rect width="18" height="18" fill="#161f31"/>'
        '<rect width="8" height="18" fill="#3a3516"/></pattern></defs>',
        f'<rect width="{sw}" height="{sh}" rx="22" fill="#0b1220"/>',
        # zones de stationnement
        f'<rect x="{CW}" y="{y_haut}" width="{10 * CW}" height="{CH}" fill="#172033"/>',
        f'<rect x="{CW}" y="{y_bas}" width="{10 * CW}" height="{CH}" fill="#172033"/>',
        # route + liaison vers la zone d'attente
        f'<rect x="0" y="{y_route}" width="{sw}" height="{CH}" fill="#394254"/>',
        f'<rect x="0" y="{y_bas}" width="{CW}" height="{CH}" fill="#394254"/>',
        f'<line x1="0" y1="{y_route + 3}" x2="{sw}" y2="{y_route + 3}" stroke="#e5e7eb" stroke-width="3" opacity=".55"/>',
        f'<line x1="0" y1="{y_route + CH - 3}" x2="{sw}" y2="{y_route + CH - 3}" stroke="#e5e7eb" stroke-width="3" opacity=".55"/>',
        f'<line x1="{CW * 0.75}" y1="{y_route + CH / 2}" x2="{sw - CW * 0.75}" y2="{y_route + CH / 2}" '
        'stroke="#f4d35e" stroke-width="4" stroke-dasharray="24 16" opacity=".85"/>',
        # zone d'attente
        f'<rect x="0" y="{y_att}" width="{(cap + 1) * CW}" height="{CH}" fill="url(#pk-hach)"/>',
    ]
    for i in range(cap):
        x0 = (1 + i) * CW + 10
        d.append(f'<rect x="{x0}" y="{y_att + 14}" width="{CW - 20}" height="{CH - 28}" rx="10" '
                 'fill="none" stroke="#facc15" stroke-width="2" stroke-dasharray="7 6" opacity=".55"/>')
        d.append(f'<text x="{x0 + 8}" y="{y_att + 31}" font-size="12" fill="#facc15" opacity=".8">{i + 1}</text>')
    d.append(f'<text x="{(cap + 1) * CW / 2}" y="{y_att + CH - 5}" text-anchor="middle" font-size="13" '
             'fill="#fde68a" font-weight="700">⏳Zone d\'attente</text>')

    # légende
    lx, ly = (cap + 1) * CW + 22, y_att + 12
    d.append(f'<rect x="{lx}" y="{ly}" width="{(m.LARGEUR - 1) * CW - lx - 8}" height="{CH - 24}" rx="14" fill="#111a2c" stroke="#223049"/>')
    items = [("#16a34a", "Libre"), ("#f59e0b", "Réservée"),
             ("#dc2626", "Occupée"), ("#3b82f6", "Véhicule")]
    for k, (col, txt) in enumerate(items):
        ix = lx + 12 
        iy = ly + 22 + k * 22 
        d.append(f'<rect x="{ix}" y="{iy - 11}" width="14" height="14" rx="4" fill="{col}"/>')
        d.append(f'<text x="{ix + 22}" y="{iy + 1}" font-size="12" fill="#dbe4f3">{txt}</text>')

    # panneaux entrée / sortie
    d.append(f'<text x="{CW / 2}" y="{y_route + 22}" text-anchor="middle" font-size="12" fill="#86efac" font-weight="700">ENTRÉE </text>')
    d.append(f'<text x="{m.LARGEUR * CW - CW / 2}" y="{y_route + 22}" text-anchor="middle" font-size="12" fill="#fca5a5" font-weight="700">SORTIE </text>')

    # barrière d'entrée (levée quand un véhicule est à l'entrée)
    ouverte = any(v.case == m.ENTREE and v.etat != "sorti" for v in m.vehicules)
    bx = CW - 8
    d.append(f'<rect x="{bx - 4}" y="{y_route + 6}" width="14" height="14" rx="3" fill="#1f2937" stroke="#94a3b8"/>')
    if ouverte:
        d.append(f'<line x1="{bx + 3}" y1="{y_route + 6}" x2="{bx + 3}" y2="{y_route - 22}" stroke="#fff" stroke-width="7" stroke-linecap="round"/>')
        d.append(f'<line x1="{bx + 3}" y1="{y_route + 6}" x2="{bx + 3}" y2="{y_route - 22}" stroke="#ef4444" stroke-width="7" stroke-dasharray="8 8"/>')
    else:
        d.append(f'<line x1="{bx + 3}" y1="{y_route + 20}" x2="{bx + 3}" y2="{y_route + CH - 8}" stroke="#fff" stroke-width="7" stroke-linecap="round"/>')
        d.append(f'<line x1="{bx + 3}" y1="{y_route + 20}" x2="{bx + 3}" y2="{y_route + CH - 8}" stroke="#ef4444" stroke-width="7" stroke-dasharray="10 10"/>')
    return "".join(d)


# ---------------------------------------------------------------------- agents fixes
def _agents_fixes(m):
    g = m.gestionnaire
    s = m.surveillance
    gy = _haut_rangee(m, m.CASE_GESTIONNAIRE[1])
    sx = m.CASE_SURVEILLANCE[0] * CW
    taux = s.taux_occupation
    col = _couleur_taux(taux)
    d = [
        # kiosque du gestionnaire
        f'<rect x="4" y="{gy + 8}" width="{CW - 8}" height="12" rx="6" fill="#312e81"/>',
        f'<rect x="10" y="{gy + 16}" width="{CW - 20}" height="{CH - 26}" rx="14" fill="#4c3fb1" stroke="#a5b4fc" stroke-width="3"/>',
        f'<text x="{CW / 2}" y="{gy + 62}" text-anchor="middle" font-size="34">🧑‍💼</text>',
        f'<text x="{CW / 2}" y="{gy + 86}" text-anchor="middle" font-size="14" font-weight="700" fill="#fff">Gestionnaire</text>',
        f'<text x="{CW / 2}" y="{gy + 102}" text-anchor="middle" font-size="11" fill="#c7d2fe">Gestionnaire</text>',
        # tour de surveillance
        f'<rect x="{sx + 8}" y="{gy + 8}" width="{CW - 16}" height="{CH - 16}" rx="14" fill="#0e4f66" stroke="#67e8f9" stroke-width="3"/>',
        f'<circle cx="{sx + CW / 2}" cy="{gy + 38}" r="14" fill="none" stroke="{col}" stroke-width="3">'
        '<animate attributeName="r" from="14" to="46" dur="1.6s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" from=".9" to="0" dur="1.6s" repeatCount="indefinite"/></circle>',
        f'<text x="{sx + CW / 2}" y="{gy + 48}" text-anchor="middle" font-size="30">📡</text>',
        f'<text x="{sx + CW / 2}" y="{gy + 78}" text-anchor="middle" font-size="22" font-weight="800" fill="{col}">{taux:.0f}%</text>',
        f'<text x="{sx + CW / 2}" y="{gy + 96}" text-anchor="middle" font-size="12" font-weight="700" fill="#fff">Surveillance</text>',
        f'<text x="{sx + CW / 2}" y="{gy + 110}" text-anchor="middle" font-size="10" fill="#a5f3fc">Surveillance</text>',
    ]
    rx = m.CASE_RESERVER[0] * CW
    ry = _haut_rangee(m, m.CASE_RESERVER[1])
    d += [
        f'<rect x="{rx + 8}" y="{ry + 8}" width="{CW - 16}" height="{CH - 16}" rx="14" fill="#581c87" stroke="#d8b4fe" stroke-width="3"/>',
        f'<text x="{rx + CW / 2}" y="{ry + 52}" text-anchor="middle" font-size="30">📝</text>',
        f'<text x="{rx + CW / 2}" y="{ry + 76}" text-anchor="middle" font-size="13" font-weight="700" fill="#fff">Agent de reservation</text>',
        f'<text x="{rx + CW / 2}" y="{ry + 92}" text-anchor="middle" font-size="11" fill="#e9d5ff">Réserver</text>',
        f'<text x="{rx + CW / 2}" y="{ry + 108}" text-anchor="middle" font-size="10" fill="#f0abfc">{m.reserver.nb_reservations} Reservation</text>',
    ]

    if s.alerte:   # le libellé « Surveillance » est remplacé par l'alerte
        d.append(f'<rect x="{sx + 12}" y="{gy + 99}" width="{CW - 24}" height="14" rx="7" fill="#7c2d12"/>')
        d.append(f'<text x="{sx + CW / 2}" y="{gy + 110}" text-anchor="middle" font-size="10" fill="#fdba74" font-weight="700">⚠ Presque plein</text>')
    return "".join(d)


# ---------------------------------------------------------------------- places
def _places(m):
    d = []
    for p in m.places:
        remp, cont, _fr = ETATS_PLACE[p.etat]
        x0 = p.case[0] * CW
        y0 = _haut_rangee(m, p.case[1])
        anim = ('<animate attributeName="stroke-opacity" values="1;.25;1" dur="1s" repeatCount="indefinite"/>'
                if p.etat == "réservée" else "")
        d.append(f'<rect x="{x0 + 7}" y="{y0 + 8}" width="{CW - 14}" height="{CH - 16}" rx="10" '
                 f'fill="{remp}" fill-opacity=".30" stroke="{cont}" stroke-width="3">{anim}</rect>')
        if p.etat == "libre":
            d.append(f'<text x="{x0 + CW / 2}" y="{y0 + CH / 2 + 22}" text-anchor="middle" font-size="64" '
                     'font-weight="800" fill="#ffffff" opacity=".07">P</text>')
        d.append(f'<text x="{x0 + 14}" y="{y0 + 25}" font-size="15" font-weight="800" fill="#fff">{p.label}</text>')
        d.append(f'<text x="{x0 + 14}" y="{y0 + CH - 12}" font-size="12" font-weight="700" fill="{cont}">{_fr}</text>')
    return "".join(d)


# ---------------------------------------------------------------------- voitures
def _dessin_voiture(couleur):
    roues = "".join(
        f'<rect x="{wx}" y="{wy}" width="15" height="6" rx="2" fill="#05070c"/>'
        for wx in (-30, 15) for wy in (-24, 18))
    return (
        '<g transform="scale(.9)">' + roues +
        f'<rect x="-40" y="-20" width="80" height="40" rx="12" fill="{couleur}" stroke="#0b1220" stroke-width="2.5"/>'
        '<rect x="-40" y="-20" width="80" height="14" rx="9" fill="#fff" opacity=".13"/>'
        '<polygon points="12,-15 26,-11 26,11 12,15" fill="#bfe3ff"/>'
        '<polygon points="-14,-15 -26,-11 -26,11 -14,15" fill="#7fa6c7"/>'
        '<rect x="-14" y="-15" width="26" height="30" rx="6" fill="#0f172a" opacity=".5"/>'
        '<rect x="35" y="-16" width="5" height="9" rx="2" fill="#fde68a"/>'
        '<rect x="35" y="7" width="5" height="9" rx="2" fill="#fde68a"/>'
        '<rect x="-40" y="-16" width="4" height="9" rx="2" fill="#ef4444"/>'
        '<rect x="-40" y="7" width="4" height="9" rx="2" fill="#ef4444"/>'
        '</g>'
    )


def _voiture(m, v):
    x1, y1 = _px(m, v.case, v.phase)
    x0, y0 = _px(m, v.case_prec, v.phase_prec)
    dx, dy = x0 - x1, y0 - y1
    r1 = v.cap % 360
    r0 = v.cap_prec % 360
    r0 = r1 - (((r1 - r0 + 180) % 360) - 180)       # rotation par le plus court chemin

    if v.phase == "refus":
        texte, bord = f"{v.label} ⛔", "#ef4444"
    elif v.etat == "sorti":
        texte, bord = f"{v.label} 👋", "#94a3b8"
    elif v.etat == "en attente":
        texte, bord = f"{v.label} ⏳", "#facc15"
    elif v.phase == "vers_place" and v.place_attribuee is not None:
        texte, bord = f"{v.label}→{v.place_attribuee.label}", "#fbbf24"
    else:
        texte, bord = v.label, v.couleur
    largeur = 18 + 8.4 * len(texte)

    reste = ""
    if v.etat == "stationné":
        reste = (f'<text y="30" text-anchor="middle" font-size="12" font-weight="700" fill="#e2e8f0" '
                 f'stroke="#0b1220" stroke-width="3" paint-order="stroke">⏱ {v.temps_restant}</text>')
    elif v.etat == "en attente":
        reste = (f'<text y="30" text-anchor="middle" font-size="11" font-weight="700" fill="#fde68a" '
                 f'stroke="#0b1220" stroke-width="3" paint-order="stroke">{v.attente}/{v.patience}</text>')

    return (
        f'<g transform="translate({x1:.1f},{y1:.1f})">'
        f'<g class="pk-slide" style="--dx:{dx:.1f}px;--dy:{dy:.1f}px">'
        f'<g style="transform:rotate({r1}deg);animation:pk-rot {ANIM}s linear both;--r0:{r0}deg;--r1:{r1}deg">'
        f'{_dessin_voiture(v.couleur)}</g>'
        f'<rect x="{-largeur / 2:.1f}" y="-12" width="{largeur:.1f}" height="24" rx="12" fill="#0b1220" fill-opacity=".88" stroke="{bord}" stroke-width="2"/>'
        f'<text text-anchor="middle" y="5" font-size="13" font-weight="800" fill="#fff">{html.escape(texte)}</text>'
        f'{reste}</g></g>'
    )


# ---------------------------------------------------------------------- messages
def _messages(m):
    d = []
    visibles = [x for x in m.messages_step if x["tag"] != "إحصاءات"]   # STATS : seulement dans le journal
    for i, msg in enumerate(visibles[:16]):
        x1, y1 = _px(m, msg["de"])
        x2, y2 = _px(m, msg["vers"])
        if (x1, y1) == (x2, y2):
            y1 -= 34
        delay = round(i * 0.07, 2)
        c = msg["couleur"]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        d.append(
            f'<g opacity="0"><set attributeName="opacity" to="1" begin="{delay}s" fill="freeze"/>'
            f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{c}" stroke-width="3" '
            f'stroke-dasharray="9 7" opacity=".8"/>'
            f'<circle r="8" fill="{c}" stroke="#fff" stroke-width="2">'
            f'<animateMotion dur=".55s" begin="{delay}s" fill="freeze" path="M{x1:.0f},{y1:.0f} L{x2:.0f},{y2:.0f}"/></circle>'
            f'<rect x="{mx - 42:.0f}" y="{my - 12:.0f}" width="84" height="24" rx="12" fill="#0b1220" fill-opacity=".92" stroke="{c}" stroke-width="2"/>'
            f'<text x="{mx:.0f}" y="{my + 4:.0f}" text-anchor="middle" font-size="12" font-weight="700" fill="{c}">{msg["icone"]} {msg["tag"]}</text>'
            '</g>')
    return "".join(d)


# ---------------------------------------------------------------------- tableau de bord
def _entete(m):
    if m.termine:
        badge = '<span class="pk-badge" style="background:#14532d;color:#bbf7d0">🏁 Simulation terminee</span>'
    elif m.tick == 0:
        badge = '<span class="pk-badge" style="background:#1e3a8a;color:#bfdbfe"> Cliquez sur STEP ou ▶</span>'
    else:
        badge = f'<span class="pk-badge" style="background:#1e293b;color:#e2e8f0">⏱ Etape {m.tick}</span>'
    return ('<div class="pk-head"><div><div class="pk-title">🅿️ Gestion Intelligente du Parking (SMA)</div>'
            '<div class="pk-sub">4 Gestionnaire . Surveillance . Places de stationnement . File d\'attente . Vehicules</div></div>'
            f'{badge}</div>')


def _kpi(icone, fr, valeur, couleur="#e5e7eb", barre=None):
    b = (f'<div class="pk-bar"><i style="width:{min(100, barre):.0f}%;background:{couleur}"></i></div>'
         if barre is not None else "")
    return (f'<div class="pk-kpi"><small>{icone} {fr}</small>'
            f'<b style="color:{couleur}">{valeur}</b>{b}</div>')


def _graphique(historique):
    vals = historique[-120:]
    w, h = 600, 170
    g = [f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;display:block">']
    for pct in (0, 50, 100):
        y = 150 - pct * 1.3
        g.append(f'<line x1="34" y1="{y}" x2="{w - 8}" y2="{y}" stroke="#1f2b44"/>'
                 f'<text x="2" y="{y + 4}" font-size="11" fill="#64748b">{pct}%</text>')
    y85 = 150 - 85 * 1.3
    g.append(f'<line x1="34" y1="{y85}" x2="{w - 8}" y2="{y85}" stroke="#f97316" stroke-dasharray="6 5" opacity=".7"/>')
    if len(vals) >= 2:
        pas = (w - 46) / (len(vals) - 1)
        pts = " ".join(f"{34 + i * pas:.1f},{150 - v * 1.3:.1f}" for i, v in enumerate(vals))
        g.append(f'<polygon points="34,150 {pts} {34 + (len(vals) - 1) * pas:.1f},150" fill="#38bdf8" opacity=".15"/>')
        g.append(f'<polyline points="{pts}" fill="none" stroke="#38bdf8" stroke-width="3" stroke-linejoin="round"/>')
    g.append('</svg>')
    return "".join(g)


def _tableau_de_bord(m):
    k = m.indicateurs()
    ct = _couleur_taux(k["taux_occupation"])
    kpis = "".join([
        _kpi("📊", "Taux d'occupation", f'{k["taux_occupation"]:.0f}%', ct, k["taux_occupation"]),
        _kpi("🟢", "Libres", k["places_libres"], "#4ade80"),
        _kpi("🟠", "Réservées", k["places_reservees"], "#fbbf24"),
        _kpi("🔴", "Occupées", k["places_occupees"], "#f87171"),
        _kpi("⏳", "En attente", k["en_attente"], "#facc15"),
        _kpi("✅", "Servis", k["vehicules_servis"], "#34d399"),
        _kpi("⛔", "Refus", k["refus"], "#ef4444"),
        _kpi("🕒", "Attente moy.", f'{k["attente_moyenne"]:.1f}', "#a78bfa"),
        _kpi("📈", "Utilisation", f'{k["taux_utilisation"]:.0f}%', "#38bdf8", k["taux_utilisation"]),
        _kpi("🚗", "Entrés / Sortis", f'{k["entres"]} / {k["sortis"]}', "#e5e7eb"),
    ])
    logs = "".join(
        f'<div class="pk-log" style="border-left-color:{c}"><span>[T{t}]</span>{html.escape(txt)}</div>'
        for t, txt, c in m.messages_log[:12]
    ) or '<div class="pk-sub">لا رسائل بعد</div>'
    return (f'<div class="pk-kpis">{kpis}</div>'
            '<div class="pk-cols">'
            f'<div class="pk-card"><h4>📈 Taux d\'occupation</h4>{_graphique(m.surveillance.historique)}</div>'
            f'<div class="pk-card"><h4>💬 Messages entre agents</h4>{logs}</div>'
            '</div>')


# ---------------------------------------------------------------------- point d'entrée
def construire_html(m):
    sw, sh = m.LARGEUR * CW, m.HAUTEUR * CH
    svg = (f'<svg class="pk-stage" viewBox="0 0 {sw} {sh}" xmlns="http://www.w3.org/2000/svg">'
           + _decor(m) + _places(m) + _agents_fixes(m)
           + "".join(_voiture(m, v) for v in m.vehicules)
           + _messages(m) + '</svg>')
    return f'<style>{CSS}</style><div class="pk-root">{_entete(m)}{svg}{_tableau_de_bord(m)}</div>'
