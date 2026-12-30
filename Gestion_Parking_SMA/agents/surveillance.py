from mesa import Agent


class SurveillanceAgent(Agent):
    """Agent Surveillance : observe l'état général du parking, calcule le taux
    d'occupation, signale quand le parking est presque complet et produit des
    statistiques. Il n'attribue aucune place (rôle du Gestionnaire)."""

    SEUIL_ALERTE = 85.0

    def __init__(self, model):
        super().__init__(model)
        self.nom = "Surveillance"
        self.label = self.nom
        self.case = None
        self.case_prec = None
        self.taux_occupation = 0.0
        self.nb_libres = 0
        self.nb_reservees = 0
        self.nb_occupees = 0
        self.alerte = False
        self.historique = []          # taux d'occupation à chaque pas
        self._cumul_occupees = 0
        self._nb_mesures = 0

    def calculer_statistiques(self, liste_places):
        total = len(liste_places)
        if total == 0:
            return 0.0
        self.nb_libres = sum(1 for p in liste_places if p.etat == "libre")
        self.nb_reservees = sum(1 for p in liste_places if p.etat == "réservée")
        self.nb_occupees = sum(1 for p in liste_places if p.etat == "occupée")
        self.taux_occupation = self.nb_occupees / total * 100
        return self.taux_occupation

    @property
    def taux_utilisation(self):
        """Proportion moyenne du temps pendant laquelle les places sont occupées."""
        total = len(self.model.places)
        if self._nb_mesures == 0 or total == 0:
            return 0.0
        return self._cumul_occupees / (self._nb_mesures * total) * 100

    def step(self):
        taux = self.calculer_statistiques(self.model.places)
        self._cumul_occupees += self.nb_occupees
        self._nb_mesures += 1
        self.historique.append(taux)
        if taux >= self.SEUIL_ALERTE and not self.alerte:
            self.alerte = True
            self.model.log(f"⚠️ Surveillance : parking presque plein ({taux:.0f}%)", "#f97316")
        elif taux < self.SEUIL_ALERTE and self.alerte:
            self.alerte = False
            self.model.log(f"✅ Surveillance : occupation revenue a un niveau normal ({taux:.0f}%)", "#22c55e")
