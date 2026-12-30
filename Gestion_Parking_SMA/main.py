"""Point de démarrage : simulation en console + export des résultats.

    python main.py                 -> simulation complète (50 véhicules)
    python main.py --total 80 --arrivee 0.7

Pour la visualisation graphique :
    solara run visualization/parking_visualisation.py
"""
import argparse
import csv
import os

from model.parking_model import ParkingModel


def run_simulation(total=50, arrivee=0.6, duree=24, pas_max=1000, verbose=True):
    print("=== Début de la simulation du Parking Intelligent (SMA) ===")
    model = ParkingModel(num_places=20, arrival_rate=arrivee,
                         total_vehicules=total, duree_moyenne=duree)
    lignes = []
    while model.running and model.tick < pas_max:
        model.step()
        k = model.indicateurs()
        lignes.append(k)
        if verbose:
            print(f"Étape {k['tick']:>3} | Libres: {k['places_libres']:>2} | "
                  f"Réservées: {k['places_reservees']:>2} | Occupées: {k['places_occupees']:>2} | "
                  f"Taux: {k['taux_occupation']:>5.1f}% | En attente: {k['en_attente']}")

    k = model.indicateurs()
    print("\n=== Indicateurs de performance ===")
    print(f"Taux d'occupation moyen (utilisation) : {k['taux_utilisation']:.1f}%")
    print(f"Véhicules servis                      : {k['vehicules_servis']}")
    print(f"Refus                                 : {k['refus']}")
    print(f"Temps moyen d'attente (pas)           : {k['attente_moyenne']:.1f}")
    print("=== Fin de la simulation ===")

    os.makedirs("results", exist_ok=True)
    with open(os.path.join("results", "resultats.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0].keys()))
        w.writeheader()
        w.writerows(lignes)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.figure(figsize=(9, 4))
        plt.plot([l["tick"] for l in lignes], [l["taux_occupation"] for l in lignes])
        plt.xlabel("Étape")
        plt.ylabel("Taux d'occupation (%)")
        plt.title("Évolution du taux d'occupation")
        plt.grid(alpha=.3)
        plt.savefig(os.path.join("results", "taux_occupation.png"), dpi=120, bbox_inches="tight")
        print("Résultats enregistrés dans results/ (csv + png)")
    except ImportError:
        print("Résultats enregistrés dans results/resultats.csv (matplotlib absent : pas de graphique)")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--total", type=int, default=50, help="nombre de véhicules à simuler")
    p.add_argument("--arrivee", type=float, default=0.6, help="probabilité d'arrivée par pas")
    p.add_argument("--duree", type=int, default=24, help="durée moyenne de stationnement")
    p.add_argument("--quiet", action="store_true")
    a = p.parse_args()
    run_simulation(a.total, a.arrivee, a.duree, verbose=not a.quiet)
