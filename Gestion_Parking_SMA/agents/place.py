from mesa import Agent


class PlaceAgent(Agent):
    """Agent représentant une place de stationnement.

    États : "libre" -> "réservée" -> "occupée" -> "libre".
    Règles R2, R3, R4 : une place non libre refuse toute nouvelle réservation.
    Règle R7 : chaque changement d'état est communiqué au Gestionnaire.
    """

    def __init__(self, model, indice, case):
        super().__init__(model)
        self.indice = indice
        self.label = f"P{indice}"
        self.nom = self.label
        self.case = case          # position (x, y) dans la grille
        self.case_prec = case
        self.etat = "libre"
        self.vehicule_associe = None

    # ------------------------------------------------------------------ requêtes
    def est_libre(self):
        return self.etat == "libre"

    def reserver(self, vehicule):
        """Réserve la place si (et seulement si) elle est libre."""
        if self.etat != "libre":
            return False
        self._changer_etat("réservée", vehicule)
        return True

    def occuper(self, vehicule):
        """Le véhicule réservataire est arrivé : la place devient occupée."""
        if self.etat == "réservée" and self.vehicule_associe is vehicule:
            self._changer_etat("occupée", vehicule)
            return True
        return False

    def liberer(self):
        """Le véhicule est parti : la place redevient disponible (R6)."""
        self._changer_etat("libre", None)

    # ------------------------------------------------------------------ interne
    def _changer_etat(self, nouvel_etat, vehicule):
        ancien = self.etat
        concerne = vehicule or self.vehicule_associe
        self.etat = nouvel_etat
        self.vehicule_associe = vehicule
        
        # R7 : on prévient l'agent concerné
        if nouvel_etat == "réservée":
            self.model.reserver.notifier_reservation(self, concerne)
        else:
            self.model.gestionnaire.notifier_changement(self, ancien, nouvel_etat, concerne)


    def step(self):
        pass
