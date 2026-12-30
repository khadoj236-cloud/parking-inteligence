# Gestion intelligente d'un parking — Système multi-agents (Mesa)

## Installation
```
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
python -m pip install mesa solara matplotlib
```

## Lancer
- Visualisation graphique (navigateur) : `solara run visualization/parking_visualisation.py`
  puis **STEP** (un pas) ou **▶** (lecture continue). Les curseurs permettent de changer le taux d'arrivée,
  le nombre de véhicules et la durée de stationnement (puis **RESET**).
- Console + export CSV/graphique dans `results/` : `python main.py`

## Agents
| Agent | Fichier | Rôle |
|---|---|---|
| Véhicule | agents/vehicule.py | arrive, demande une place, roule jusqu'à elle, stationne, repart |
| Gestionnaire | agents/gestionnaire.py | reçoit les demandes, choisit la place (la plus proche), gère la file d'attente |
| Place | agents/place.py | libre → réservée → occupée → libre, refuse les doubles réservations |
| Surveillance | agents/surveillance.py | taux d'occupation, alerte « presque complet », statistiques |

## Messages échangés (affichés en flèches animées + journal)
Véhicule → Gestionnaire (demande) → Place (réservation) → Gestionnaire (confirmation) → Véhicule (attribution)
→ Place (arrivée) → Gestionnaire (place occupée) … départ → Place libérée → Gestionnaire → Surveillance (statistiques).

## Règles de gestion (R1–R7) et indicateurs
Respectées dans `agents/place.py` (R2–R4, R6, R7) et `agents/gestionnaire.py` (R1, R5).
Indicateurs : taux d'occupation, temps moyen d'attente, véhicules servis, refus, taux d'utilisation.
