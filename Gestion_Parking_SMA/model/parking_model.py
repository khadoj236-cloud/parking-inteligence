"""Modèle global du parking intelligent (SMA) avec Mesa.

Plan de la grille (12 x 4 cases, y=0 en bas) :

    y=3 | Gest.| P1  P2  P3  P4  P5  P6  P7  P8  P9  P10 | Surv.|
    y=2 |ENTRÉE ==================== ROUTE ============== SORTIE |
    y=1 | lien | P11 P12 P13 P14 P15 P16 P17 P18 P19 P20 |      |
    y=0 | lien | file d'attente (8 emplacements)         |      |
"""
import random
from collections import deque

import mesa.space
from mesa import Model

from agents.vehicule import VehiculeAgent
from agents.gestionnaire import GestionnaireAgent
from agents.place import PlaceAgent
from agents.reserver import ReserverAgent
from agents.surveillance import SurveillanceAgent

# type de message : (icône, étiquette courte affichée sur la carte, couleur)
TYPES_MSG = {
    "DEMANDE":      ("📨", "DEMANDE", "#38bdf8"),
    "RECHERCHE":    ("🔎", "RECHERCHE", "#a78bfa"),
    "CONFIRMATION": ("✅", "RECHERCHE", "#34d399"),
    "ATTRIBUTION":  ("🎫", "ATTRIBUTION", "#fbbf24"),
    "ATTENTE":      ("⏳", "ATTENTE", "#facc15"),
    "COMPLET":      ("⛔", "COMPLET", "#ef4444"),
    "ARRIVEE":      ("🅿️", "ARRIVEE", "#fb923c"),
    "OCCUPEE":      ("🔴", "OCCUPEE", "#f87171"),
    "DEPART":       ("👋", "DEPART", "#94a3b8"),
    "LIBERE":       ("🟢", "LIBERE", "#4ade80"),
    "STATS":        ("📡", "STATS", "#22d3ee"),
    "RESERVATION": ("📝", "RESERVATION", "#c084fc"),
    "RESERVE_OK": ("📌", "RESERVE_OK", "#f472b6"),
}


class ParkingModel(Model):
    """Modèle spatial de simulation du parking intelligent (SMA)."""

    LARGEUR = 12
    HAUTEUR = 4
    Y_HAUT = 3          # rangée de places P1..P10
    Y_ROUTE = 2         # route principale
    Y_BAS = 1           # rangée de places P11..P20
    Y_ATTENTE = 0       # zone d'attente
    ENTREE = (0, 2)
    SORTIE = (11, 2)
    CASE_GESTIONNAIRE = (0, 3)
    CASE_SURVEILLANCE = (11, 3)
    CASE_RESERVER = (11,0)
    CAPACITE_ATTENTE = 8
    PLACES_PAR_RANGEE = 10

    def __init__(self, num_places=20, arrival_rate=0.6, total_vehicules=50,
                 duree_moyenne=24, strategie="proche", seed=None):
        super().__init__()
        self.alea = random.Random(seed)
        self.num_places = max(1, min(int(num_places), 2 * self.PLACES_PAR_RANGEE))
        self.arrival_rate = float(arrival_rate)
        self.total_vehicules = int(total_vehicules)
        self.duree_moyenne = int(duree_moyenne)

        self.tick = 0
        self.running = True
        self.termine = False
        self.vehicules = []                 # tous les véhicules présents sur la grille
        self.vehicules_en_attente = []      # file d'attente (FIFO)
        self.vehicules_crees = 0
        self.sorties = 0
        self.messages_log = []              # (tick, texte, couleur), le plus récent en premier
        self.messages_step = []             # messages échangés pendant le pas courant

        self.space = mesa.space.MultiGrid(self.LARGEUR, self.HAUTEUR, torus=False)
        self._roulables = self._calculer_cases_roulables()

        # 1. Gestionnaire (kiosque d'entrée)
        self.gestionnaire = GestionnaireAgent(self)
        self._placer(self.gestionnaire, self.CASE_GESTIONNAIRE)
        # 2. bis . Reserver (guichet de reservation)
        self.reserver = ReserverAgent(self,strategie)
        self._placer(self.reserver, self.CASE_RESERVER)
        # 3. Surveillance (tour de contrôle)
        self.surveillance = SurveillanceAgent(self)
        self._placer(self.surveillance, self.CASE_SURVEILLANCE)
        # 4. Places de stationnement
        self.places = []
        for i in range(self.num_places):
            if i < self.PLACES_PAR_RANGEE:
                case = (1 + i, self.Y_HAUT)
            else:
                case = (1 + i - self.PLACES_PAR_RANGEE, self.Y_BAS)
            place = PlaceAgent(self, i + 1, case)
            self.places.append(place)
            self._placer(place, case)

        self.log("🟢 Systeme pret : le gestionnaire et la surveillance sont en place , et le parking est ouvert", "#22c55e")

    # ------------------------------------------------------------------ utilitaires
    def _placer(self, agent, case):
        self.space.place_agent(agent, case)
        agent.case = case
        agent.case_prec = case

    def _calculer_cases_roulables(self):
        cases = {(x, self.Y_ROUTE) for x in range(self.LARGEUR)}
        cases |= {(0, self.Y_BAS), (0, self.Y_ATTENTE)}
        cases |= {(x, self.Y_ATTENTE) for x in range(self.CAPACITE_ATTENTE + 1)}
        return cases

    def chemin(self, depart, arrivee):
        """Plus court chemin (BFS) sur les cases roulables ; renvoie la liste des
        cases à parcourir (sans la case de départ)."""
        if depart == arrivee:
            return []
        parent = {depart: None}
        file = deque([depart])
        while file:
            c = file.popleft()
            if c == arrivee:
                break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + dx, c[1] + dy)
                if n in parent:
                    continue
                if n in self._roulables or n == arrivee:
                    parent[n] = c
                    file.append(n)
        if arrivee not in parent:
            return []
        route = []
        c = arrivee
        while c != depart:
            route.append(c)
            c = parent[c]
        route.reverse()
        return route

    def deplacer(self, agent, case):
        """Déplace un agent d'une case et met à jour son cap (pour l'animation)."""
        ancien = agent.case
        agent.case = case
        self.space.move_agent(agent, case)
        dx, dy = case[0] - ancien[0], case[1] - ancien[1]
        if dx > 0:
            agent.cap = 0
        elif dx < 0:
            agent.cap = 180
        elif dy < 0:       # vers le bas de l'écran
            agent.cap = 90
        elif dy > 0:       # vers le haut de l'écran
            agent.cap = 270

    # ------------------------------------------------------------------ communication
    def log(self, texte, couleur="#94a3b8"):
        self.messages_log.insert(0, (self.tick, texte, couleur))
        del self.messages_log[14:]

    def envoyer(self, emetteur, destinataire, type_msg, texte):
        """Un message échangé entre deux agents : tracé dans le journal et
        affiché sous forme de flèche animée sur la carte."""
        icone, tag, couleur = TYPES_MSG[type_msg]
        self.messages_step.append({
            "de": emetteur.case, "vers": destinataire.case,
            "icone": icone, "tag": tag, "couleur": couleur,
        })
        self.log(f"{icone} {emetteur.nom} → {destinataire.nom} : {texte}", couleur)

    # ------------------------------------------------------------------ simulation
    def _retirer(self, v):
        self.space.remove_agent(v)
        self.vehicules.remove(v)
        self.sorties += 1
        retirer = getattr(v, "remove", None)
        if callable(retirer):
            retirer()

    def _arrivee(self):
        if self.vehicules_crees >= self.total_vehicules:
            return
        if self.alea.random() < self.arrival_rate:
            self.vehicules_crees += 1
            duree = max(4, int(self.alea.uniform(0.6, 1.4) * self.duree_moyenne))
            v = VehiculeAgent(self, self.vehicules_crees, duree,
                              patience=self.alea.randint(20, 40))
            self.vehicules.append(v)
            self._placer(v, self.ENTREE)
            self.gestionnaire.traiter_demande(v)

    def step(self):
        self.tick += 1
        self.messages_step = []

        # mémoriser les positions précédentes (sert à animer le déplacement)
        for v in list(self.vehicules):
            v.case_prec, v.cap_prec, v.phase_prec = v.case, v.cap, v.phase
            if v.etat == "sorti":
                self._retirer(v)

        for v in list(self.vehicules):
            v.step()

        self.gestionnaire.step()
        self._arrivee()
        self.surveillance.step()
        if self.messages_step:
            self.envoyer(self.gestionnaire, self.surveillance, "STATS",
                         f"Taux d'occupation = {self.surveillance.taux_occupation:.0f}%")

        if self.vehicules_crees >= self.total_vehicules and not self.vehicules:
            self.termine = True
            self.running = False
            self.log("🏁 Simulation terminee : tous les vehicules sont sortis", "#22c55e")

    # ------------------------------------------------------------------ indicateurs
    def indicateurs(self):
        s, g = self.surveillance, self.gestionnaire
        attente_moy = sum(g.attentes) / len(g.attentes) if g.attentes else 0.0
        return {
            "tick": self.tick,
            "places_libres": s.nb_libres if self.tick else self.num_places,
            "places_reservees": s.nb_reservees,
            "places_occupees": s.nb_occupees,
            "taux_occupation": s.taux_occupation,
            "taux_utilisation": s.taux_utilisation,
            "en_attente": len(self.vehicules_en_attente),
            "vehicules_servis": g.nb_servis,
            "reservation": self.reserver.nb_reservations,
            "refus": g.nb_refus,
            "attente_moyenne": attente_moy,
            "entres": self.vehicules_crees,
            "sortis": self.sorties,
        }
