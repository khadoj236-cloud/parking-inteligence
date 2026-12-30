from mesa import Agent

PALETTE = [
    "#ef4444", "#3b82f6", "#f59e0b", "#a855f7", "#14b8a6", "#ec4899",
    "#84cc16", "#06b6d4", "#f97316", "#6366f1", "#e11d48", "#10b981",
]


class VehiculeAgent(Agent):
    """Agent véhicule : arrive, demande une place, roule jusqu'à elle,
    stationne pendant une durée déterminée puis quitte le parking.

    etat  : "en attente" | "en route" | "stationné" | "sorti"
    phase : "demande" | "vers_attente" | "vers_place" | "stationne" | "vers_sortie" | "sorti" | "refus"
    """

    def __init__(self, model, numero, duree_stationnement=20, patience=30):
        super().__init__(model)
        self.numero = numero
        self.label = f"C{numero}"
        self.nom = self.label
        self.couleur = PALETTE[numero % len(PALETTE)]

        self.etat = "en attente"
        self.phase = "demande"
        self.heure_arrivee = model.tick
        self.duree_stationnement = duree_stationnement
        self.temps_restant = duree_stationnement
        self.patience = patience
        self.attente = 0                 # nombre de pas passés dans la file
        self.place_attribuee = None
        self.route = []                  # liste de cases restant à parcourir
        self.refuse = False

        # position / animation (renseignées par le modèle)
        self.case = None
        self.case_prec = None
        self.phase_prec = self.phase
        self.cap = 0                     # direction en degrés (0 = vers la droite)
        self.cap_prec = 0

    # ---------------------------------------------------------------- déplacement
    def aller_vers(self, case, phase):
        self.phase = phase
        self.route = self.model.chemin(self.case, case)

    # ---------------------------------------------------------------- décisions
    def accepter_place(self, place):
        """Réception de l'attribution du Gestionnaire : on roule vers la place."""
        self.place_attribuee = place
        self.etat = "en route"
        self.aller_vers(place.case, "vers_place")

    def mettre_en_attente(self):
        self.etat = "en attente"
        self.phase = "vers_attente"

    def refuser(self):
        """Parking complet et file pleine : le véhicule fait demi-tour."""
        self.refuse = True
        self.etat = "sorti"
        self.phase = "refus"
        self.route = []

    def abandonner(self):
        """Patience épuisée : le véhicule quitte la file et sort du parking."""
        self.refuse = True
        self.etat = "en route"
        self.aller_vers(self.model.SORTIE, "vers_sortie")

    def arriver(self):
        """Appelé quand la route est terminée."""
        m = self.model
        if self.phase == "vers_place" and self.place_attribuee is not None:
            place = self.place_attribuee
            m.envoyer(self, place, "ARRIVEE", f"{self.label} est arrive a {place.label}")
            if place.occuper(self):
                self.etat = "stationné"
                self.phase = "stationne"
                self.temps_restant = self.duree_stationnement
        elif self.phase == "vers_sortie":
            self.etat = "sorti"
            self.phase = "sorti"

    def quitter_parking(self):
        """Fin du stationnement : libère la place et prend la route de sortie."""
        m = self.model
        place = self.place_attribuee
        if place is not None:
            m.envoyer(self, m.gestionnaire, "DEPART", f"{self.label} a quitte {place.label}")
            place.liberer()               # R6 (la place prévient le gestionnaire)
            self.place_attribuee = None
        self.etat = "en route"
        self.aller_vers(m.SORTIE, "vers_sortie")

    # ---------------------------------------------------------------- cycle
    def step(self):
        if self.etat == "sorti":
            return
        if self.etat == "stationné":
            self.temps_restant -= 1
            if self.temps_restant <= 0:
                self.quitter_parking()
            return
        if self.route:
            self.model.deplacer(self, self.route.pop(0))
            if not self.route:
                self.arriver()
