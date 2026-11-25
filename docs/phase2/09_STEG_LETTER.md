# Draft letter to STEG: the eight questions that decide applicability

**Status.** Draft for the team to send through the IEEE PES Tunisia chapter or a personal contact
(Q-08 in [07_RISKS_AND_OPEN_QUESTIONS.md](07_RISKS_AND_OPEN_QUESTIONS.md)). French version first, an
English summary after it. The questions are the six of
[../tunisia/TUNISIA_EVIDENCE_REVIEW.md](../tunisia/TUNISIA_EVIDENCE_REVIEW.md) Section 6 plus two
added by [03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md). Nothing in the letter asks for customer
data; every answer is a yes, a no, a number or a document reference. Replace the bracketed fields.
Record the date sent; a dated question is worth a slide even without an answer.

---

**Objet :** Projet étudiant SHAHID (IEEE TSYP14, défi EnergyMind Tunisia) : huit questions sur
l'infrastructure de comptage BT

Madame, Monsieur,

Dans le cadre du congrès IEEE TSYP14 (Hammamet, 21 au 23 décembre 2026), notre équipe étudiante
[branche étudiante] développe SHAHID, un prototype de recherche qui, lorsqu'un groupe de compteurs
intelligents cesse de communiquer, distingue une coupure d'alimentation réelle d'une simple perte de
données à partir du bilan d'énergie mesuré au secondaire du poste MT/BT. Tous nos résultats sont
obtenus en simulation sur des réseaux de référence publics ; nous ne détenons aucune donnée de la
STEG et n'en demandons aucune.

La pertinence de la méthode pour le réseau tunisien dépend de huit faits que nous n'avons pas pu
établir à partir des sources publiques. Une réponse même partielle (oui, non, un ordre de grandeur,
ou la référence d'un document) nous permettrait de présenter honnêtement, devant le jury, ce que la
méthode peut et ne peut pas faire en Tunisie.

1. **Comptage au poste MT/BT.** Existe-t-il, dans les zones pilotes du programme Smart Grid (Sfax,
   Kerkennah, Sousse, Béja, Le Kram), un compteur d'énergie au secondaire des postes de
   transformation MT/BT, et sa série de mesures remonte-t-elle au système central ? Est-ce prévu
   pour la phase 2 (2026-2030) ?
2. **Pas de la courbe de charge.** À quel intervalle les compteurs BT enregistrent-ils la courbe de
   charge (15 min, 30 min, 60 min) ?
3. **Cadence de collecte.** Les relevés parviennent-ils au système central en quasi temps réel,
   plusieurs fois par jour, ou en lot quotidien ?
4. **Technologie de communication.** Quelle technologie relie les compteurs au système central (CPL,
   radio, cellulaire), et les concentrateurs de données sont-ils installés dans les postes MT/BT ?
   En cas de coupure du lien, les compteurs conservent-ils et retransmettent-ils les relevés
   manqués ?
5. **Messages de perte d'alimentation.** Les compteurs émettent-ils un message de dernier souffle
   (« last gasp ») à la coupure, et ce message est-il visible des opérateurs ?
6. **Taille des postes.** Quel est l'ordre de grandeur du nombre de clients BT par poste MT/BT dans
   les zones pilotes urbaines, et quelle est la part de postes sur poteau ?
7. **Pertes non techniques.** Quel ordre de grandeur de consommation non comptabilisée (en part de
   l'énergie injectée au poste) faut-il attendre sur un départ BT résidentiel ordinaire ? Notre
   méthode a une limite mesurée sur ce point et nous souhaitons la situer par rapport à la réalité.
8. **Clients monophasés.** Quelle est la part de clients monophasés sur un poste résidentiel type,
   et une coupure d'une seule phase est-elle un événement fréquent ?

Nous nous engageons à citer toute réponse avec son auteur et sa date, à n'utiliser aucune donnée
nominative, et à vous transmettre le rapport final du projet.

Avec nos remerciements et l'expression de notre considération,

[Nom], pour l'équipe SHAHID, [branche étudiante], [contact]

---

**English summary (for the team).** The letter asks STEG eight yes/no or order-of-magnitude
questions: LV-side substation metering in the pilot zones and its plan; load-curve interval;
collection cadence; communication stack, concentrator location and store-and-forward; last-gasp
messages; customers per substation and share of pole-mounted substations; expected non-technical
losses on an ordinary residential feeder; single-phase customer share and single-phase outage
frequency. It states that no STEG data is held or requested and that answers will be cited with
author and date.
