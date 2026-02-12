"""Labels of chapter 21, written as ``key: (fr, en)``, and the decision records of Backbeat."""

_PAIRS = {
    # vocabulary of the records (used by the parser)
    "c21_sec_status": ("Statut", "Status"),
    "c21_sec_context": ("Contexte", "Context"),
    "c21_sec_decision": ("Décision", "Decision"),
    "c21_sec_consequences": ("Conséquences", "Consequences"),
    "c21_sec_compliance": ("Conformité", "Compliance"),
    "c21_sec_notes": ("Notes", "Notes"),
    "c21_state_proposed": ("Proposée", "Proposed"),
    "c21_state_rfc": ("Appel à commentaires", "Request for comments"),
    "c21_state_accepted": ("Acceptée", "Accepted"),
    "c21_state_superseded": ("Remplacée", "Superseded"),
    "c21_word_supersedes": ("remplace", "supersedes"),
    "c21_word_by": ("par", "by"),
    "c21_word_we": ("Nous", "We"),
    "c21_words_soft": ("je pense|peut-être|il faudrait|semble|sans doute|on pourrait",
                       "i think|maybe|perhaps|should probably|seems|we could"),
    # the records
    "c21_adr_1": ("""# 1. Construire une application en couches avec une seule base
## Statut
Remplacée par 2
## Contexte
Quatre développeurs, douze clubs, deux mois avant la première vente. Options :
application en couches, monolithe modulaire.
## Décision
Nous construirons une application en trois couches avec une base relationnelle. L'équipe connaît déjà cette forme,
et l'entreprise a besoin de vendre avant l'automne.
## Conséquences
- (+) première version en huit semaines
- (-) une évolution traverse les trois couches
## Conformité
Test automatique : la couche de présentation n'importe pas le module d'accès aux données.
## Notes
Année 1, mois 02. Auteur : Nadia. Approuvée par : Nadia.
""", """# 1. Build a layered application with a single database
## Status
Superseded by 2
## Context
Four developers, twelve clubs, two months before the first sale. Options: layered application, modular monolith.
## Decision
We will build a three-layer application with a relational database. The team already knows this shape, and
the company needs to sell before the autumn.
## Consequences
- (+) first version in eight weeks
- (-) every change crosses the three layers
## Compliance
Automated test: the presentation layer does not import the data access module.
## Notes
Year 1, month 02. Author: Nadia. Approved by: Nadia.
"""),
    "c21_adr_2": ("""# 2. Découper l'application en modules par domaine
## Statut
Remplacée par 6, remplace 1
## Contexte
Dix-huit développeurs se gênent dans les mêmes couches. Options : rester en couches, monolithe modulaire, services.
## Décision
Nous découperons l'application en neuf modules par domaine, chacun avec son schéma. Le déploiement reste unique :
nous n'avons personne pour exploiter des services.
## Conséquences
- (+) une évolution reste le plus souvent dans un module
- (-) un seul déploiement pour tous, le mardi
## Conformité
Test automatique : aucun cycle entre modules, aucun accès au schéma d'un autre module.
## Notes
Année 2, mois 09. Auteur : Nadia. Approuvée par : comité technique.
""", """# 2. Split the application into domain modules
## Status
Superseded by 6, supersedes 1
## Context
Eighteen developers get in each other's way in the same layers. Options: stay layered, modular monolith, services.
## Decision
We will split the application into nine domain modules, each with its own schema. There is still one
deployment: we have nobody to operate services.
## Consequences
- (+) a change usually stays within one module
- (-) one deployment for everyone, on Tuesdays
## Compliance
Automated test: no cycle between modules, no access to another module's schema.
## Notes
Year 2, month 09. Author: Nadia. Approved by: technical committee.
"""),
    "c21_adr_3": ("""# 3. Envoyer l'e-mail de confirmation après l'achat
## Statut
Remplacée par 8
## Contexte
Une panne du fournisseur d'e-mail a bloqué les ventes pendant deux heures. Options : appel direct, file d'attente.
## Décision
Nous déposerons l'e-mail dans une file durable, lue par un processus à part.
Une vente ne doit plus dépendre d'un e-mail.
## Conséquences
- (+) la vente continue si le fournisseur est en panne
- (-) le client peut recevoir sa confirmation avec quelques minutes de retard
## Conformité
Alerte si un e-mail attend plus de dix minutes.
## Notes
Année 2, mois 11. Auteur : Karim. Approuvée par : Nadia.
""", """# 3. Send the confirmation e-mail after the purchase
## Status
Superseded by 8
## Context
A failure of the e-mail provider blocked sales for two hours. Options: direct call, queue.
## Decision
We will put the e-mail in a durable queue, read by a separate process. A sale must no longer depend on an e-mail.
## Consequences
- (+) sales go on when the provider is down
- (-) the customer may receive the confirmation a few minutes late
## Compliance
Alert if an e-mail waits for more than ten minutes.
## Notes
Year 2, month 11. Author: Karim. Approved by: Nadia.
"""),
    "c21_adr_4": ("""# 4. Placer les règles propres à chaque salle dans des greffons
## Statut
Acceptée
## Contexte
Chaque salle a son contrôle d'accès, ses taxes et son plan. Options : conditions dans le code, greffons, réglages.
## Décision
Nous placerons ces règles dans des greffons autour d'un noyau commun. Ouvrir une salle doit prendre deux jours, pas
trois semaines : c'est la promesse commerciale faite au réseau.
## Conséquences
- (+) une salle s'ajoute sans modifier le noyau
- (-) le contrat des greffons devient difficile à changer
## Conformité
Test automatique : aucun greffon n'en importe un autre.
## Notes
Année 3, mois 03. Auteur : Inès. Approuvée par : comité technique.
""", """# 4. Put the rules of each venue in plug-ins
## Status
Accepted
## Context
Each venue has its own access control, taxes and seat map. Options: conditions in the code, plug-ins, settings.
## Decision
We will put these rules in plug-ins around a common core. Opening a venue must take two days, not three weeks: this
is the commercial promise made to the network.
## Consequences
- (+) a venue is added without changing the core
- (-) the plug-in contract becomes hard to change
## Compliance
Automated test: no plug-in imports another one.
## Notes
Year 3, month 03. Author: Inès. Approved by: technical committee.
"""),
    "c21_adr_5": ("""# 5. Calculer les reversements de nuit par un pipeline
## Statut
Acceptée
## Contexte
Le calcul bloque la base une heure chaque matin. Options : tâche unique, pipeline, calcul à chaque vente.
## Décision
Nous calculerons les reversements la nuit, par une suite de filtres qui reprennent où ils se sont arrêtés. Les
salles attendent leur argent le lendemain, pas à la seconde.
## Conséquences
- (+) chaque étape se teste et se relance seule
- (-) une erreur de la veille n'est visible que le matin
## Conformité
Rapprochement automatique : somme des ventes égale somme des reversements et des commissions.
## Notes
Année 3, mois 06. Auteur : Karim. Approuvée par : Nadia et la direction financière.
""", """# 5. Compute the settlement at night with a pipeline
## Status
Accepted
## Context
The calculation blocks the database for an hour every morning. Options: a single
job, a pipeline, a calculation at each sale.
## Decision
We will compute the settlement at night, with a chain of filters that resume where they stopped. Venues expect their
money the next day, not within the second.
## Consequences
- (+) each step is tested and restarted alone
- (-) an error made in the evening is only visible in the morning
## Compliance
Automatic reconciliation: the sum of sales equals the sum of settlements and commissions.
## Notes
Year 3, month 06. Author: Karim. Approved by: Nadia and the finance department.
"""),
    "c21_adr_6": ("""# 6. Répartir l'application en cinq services sur une base partagée
## Statut
Acceptée, remplace 2
## Contexte
Trois équipes attendent le même déploiement du mardi. Une correction urgente des tarifs a pris huit jours, en pleine
saison. Les modules de la décision 2 sont bien séparés, mais livrés ensemble.
Options : garder le monolithe et livrer plus souvent, cinq services sur une
base partagée, un microservice par module.
## Décision
Nous répartirons l'application en cinq services : Catalogue, Placement, Ventes, Billets, Finance. Ils gardent une
base commune, où chaque table a un seul service propriétaire.
Raison technique : un service se livre sans attendre les autres, et les transactions restent simples.
Raison métier : corriger un prix en une heure au lieu de huit jours, donc ne plus perdre de ventes en saison.
Nous n'allons pas jusqu'aux microservices : ils coûteraient plus cher à exploiter, pour une fréquence de
livraison dont personne n'a besoin aujourd'hui.
## Conséquences
- (+) chaque équipe livre quand elle est prête
- (+) la transaction d'un achat reste locale au service Ventes
- (-) un changement de schéma peut encore toucher plusieurs services
- (-) cinq déploiements à surveiller au lieu d'un
- (-) à revoir si une équipe doit livrer plusieurs fois par jour
## Conformité
Fonction d'aptitude quotidienne : le journal des requêtes ne contient aucun accès à la table d'un autre service,
sauf exception écrite ici. Exception accordée : Finance lit « payments ».
## Notes
Année 4, mois 02. Auteur : Nadia. Approuvée par : comité d'architecture. Modifiée : année 4, mois 05 (exception).
""", """# 6. Spread the application over five services on a shared database
## Status
Accepted, supersedes 2
## Context
Three teams wait for the same Tuesday deployment. An urgent price fix took eight days, at the height of the season.
The modules of decision 2 are well separated, but released together.
Options: keep the monolith and release more often, five services on a shared database, one microservice per module.
## Decision
We will spread the application over five services: Catalogue, Seating, Sales, Tickets, Finance. They keep a common
database, in which each table has a single owning service.
Technical reason: a service ships without waiting for the others, and transactions stay simple.
Business reason: fix a price in an hour instead of eight days, so that we stop losing sales in season.
We do not go as far as microservices: they would cost more to operate, for a release frequency nobody needs today.
## Consequences
- (+) each team ships when it is ready
- (+) the transaction of a purchase stays inside the Sales service
- (-) a schema change can still affect several services
- (-) five deployments to watch instead of one
- (-) to be reviewed if a team has to release several times a day
## Compliance
Daily fitness function: the query log contains no access to another service's table, except for the exceptions
written here. Exception granted: Finance reads "payments".
## Notes
Year 4, month 02. Author: Nadia. Approved by: architecture board. Updated: year 4, month 05 (exception).
"""),
    "c21_adr_7": ("""# 7. Retenir les sièges par un verrou en base de données
## Statut
Remplacée par 9
## Contexte
Deux clients ne doivent jamais obtenir le même siège. Options : verrou en base,
mémoire partagée, vérification au paiement.
## Décision
Nous retiendrons chaque siège par une ligne verrouillée pendant dix minutes. C'est la solution la plus simple, et
elle tient les 600 requêtes par seconde du réseau de clubs.
## Conséquences
- (+) aucune pièce nouvelle à exploiter
- (-) la base devient la limite au-delà d'environ 1 000 requêtes par seconde
## Conformité
Essai de charge mensuel à 600 requêtes par seconde.
## Notes
Année 4, mois 03. Auteur : Inès. Approuvée par : Nadia.
""", """# 7. Hold seats with a lock in the database
## Status
Superseded by 9
## Context
Two customers must never get the same seat. Options: lock in the database, shared memory, check at payment time.
## Decision
We will hold each seat with a row locked for ten minutes. It is the simplest solution, and it copes with the
600 requests per second of the club network.
## Consequences
- (+) no new part to operate
- (-) the database becomes the limit beyond about 1,000 requests per second
## Compliance
Monthly load test at 600 requests per second.
## Notes
Year 4, month 03. Author: Inès. Approved by: Nadia.
"""),
    "c21_adr_8": ("""# 8. Publier « achat confirmé » pour tout ce qui suit une vente
## Statut
Acceptée, remplace 3
## Contexte
Après un achat, Ventes appelle Billets, Notifications, Rapports et Reversements. Chaque nouvelle réaction demande de
modifier Ventes, et une lenteur de l'un ralentit le paiement.
Options : appels directs, une file par destinataire, un sujet auquel on s'abonne.
## Décision
Nous publierons un événement « achat confirmé » dans un sujet durable. Chaque service intéressé s'y abonne.
Raison technique : Ventes ne connaît plus ses destinataires, et leur panne ne l'arrête pas.
Raison métier : ajouter une offre de fidélité ne demandera plus de toucher au paiement, donc plus de gel en saison.
## Conséquences
- (+) une réaction s'ajoute sans modifier Ventes
- (+) les messages attendent pendant une panne
- (-) un billet peut arriver quelques secondes après le paiement : l'écran doit le dire
- (-) chaque abonné doit supporter de recevoir deux fois le même événement
- (-) tous les abonnés voient les mêmes champs : aucune donnée bancaire dans l'événement
## Conformité
Test de contrat sur le format de l'événement, à chaque livraison. Contrôle
automatique : seul Ventes a le droit de publier.
## Notes
Année 4, mois 09. Auteur : Karim. Approuvée par : comité d'architecture.
""", """# 8. Publish "purchase confirmed" for everything that follows a sale
## Status
Accepted, supersedes 3
## Context
After a purchase, Sales calls Tickets, Notifications, Reporting and Settlement. Each new reaction means changing
Sales, and slowness in one of them slows the payment down.
Options: direct calls, one queue per recipient, a topic to subscribe to.
## Decision
We will publish a "purchase confirmed" event in a durable topic. Each interested service subscribes to it.
Technical reason: Sales no longer knows its recipients, and their failures do not stop it.
Business reason: adding a loyalty offer will no longer touch payments, so no more freeze in season.
## Consequences
- (+) a reaction is added without changing Sales
- (+) messages wait during a failure
- (-) a ticket may arrive a few seconds after the payment: the screen must say so
- (-) each subscriber must cope with receiving the same event twice
- (-) every subscriber sees the same fields: no bank data in the event
## Compliance
Contract test on the format of the event, at each release. Automatic check: only Sales is allowed to publish.
## Notes
Year 4, month 09. Author: Karim. Approved by: architecture board.
"""),
    "c21_adr_9": ("""# 9. Retenir les sièges en mémoire pendant les ouvertures
## Statut
Acceptée, remplace 7
## Contexte
Backbeat vend désormais des festivals. Une ouverture amène 6 000 requêtes par seconde ; les verrous de la décision 7
en tiennent environ 1 000. L'été dernier, la page de placement est restée bloquée onze minutes.
Options : une base plus puissante, une salle d'attente virtuelle, une grille de données en mémoire.
## Décision
Nous retiendrons les sièges dans une grille en mémoire, répartie sur plusieurs machines, allumée avant chaque
ouverture et éteinte le lendemain. La base reçoit les changements en différé.
Raison technique : la mémoire absorbe le pic, et l'on ajoute des machines sans arrêter le service.
Raison métier : un festival qui échoue à l'ouverture change de billetterie l'année suivante.
Une base plus puissante repoussait la limite sans la supprimer. La salle d'attente reste prévue en secours.
## Conséquences
- (+) l'ouverture ne ralentit plus le reste du site
- (+) coût limité aux jours d'ouverture
- (-) si toutes les copies tombent ensemble, les sièges retenus depuis la dernière écriture sont perdus
- (-) deux machines peuvent, un bref instant, accepter le même siège : Ventes vérifie avant d'encaisser
- (-) l'équipe doit apprendre une technologie nouvelle
## Conformité
Essai de charge à 8 000 requêtes par seconde avant chaque ouverture.
Contrôle quotidien : aucun siège vendu deux fois.
## Notes
Année 5, mois 01. Auteur : Inès. Approuvée par : comité d'architecture et direction financière.
""", """# 9. Hold seats in memory during openings
## Status
Accepted, supersedes 7
## Context
Backbeat now sells festivals. An opening brings 6,000 requests per second; the
locks of decision 7 cope with about 1,000.
Last summer, the seating page was stuck for eleven minutes.
Options: a more powerful database, a virtual waiting room, an in-memory data grid.
## Decision
We will hold seats in an in-memory grid, spread over several machines, switched on
before each opening and off the next day.
The database receives the changes later.
Technical reason: memory absorbs the peak, and machines are added without stopping the service.
Business reason: a festival whose opening fails changes ticketing company the following year.
A more powerful database would push the limit back without removing it. The
waiting room is still planned as a fallback.
## Consequences
- (+) an opening no longer slows down the rest of the site
- (+) cost limited to opening days
- (-) if all the copies fail together, the seats held since the last write are lost
- (-) two machines may, for a brief moment, accept the same seat: Sales checks before taking the money
- (-) the team must learn a new technology
## Compliance
Load test at 8,000 requests per second before each opening. Daily check: no seat sold twice.
## Notes
Year 5, month 01. Author: Inès. Approved by: architecture board and finance department.
"""),
    "c21_adr_10": ("""# 10. Donner aux Reversements leur propre base
## Statut
Appel à commentaires, date limite : année 5, mois 05
## Contexte
Les auditeurs demandent que les données de paiement ne soient lisibles que par deux services. Options : droits
d'accès par table, base séparée alimentée par « achat confirmé ».
## Décision
Nous donnerons aux Reversements leur propre base, alimentée par l'événement « achat confirmé ». L'audit devient
simple, et le calcul de nuit ne charge plus la base des ventes.
## Conséquences
- (+) périmètre d'audit réduit à une base
- (-) les montants existent en deux endroits : un rapprochement quotidien devient obligatoire
## Conformité
Rapprochement automatique chaque nuit entre les deux bases.
## Notes
Année 5, mois 04. Auteur : Karim. Approbation attendue : comité d'architecture (sécurité).
""", """# 10. Give Settlement its own database
## Status
Request for comments, deadline: year 5, month 05
## Context
The auditors ask that payment data be readable by two services only. Options: access rights per table, a
separate database fed by "purchase confirmed".
## Decision
We will give Settlement its own database, fed by the "purchase confirmed" event. The audit becomes simple, and the
nightly calculation no longer loads the sales database.
## Consequences
- (+) audit scope reduced to one database
- (-) the amounts exist in two places: a daily reconciliation becomes mandatory
## Compliance
Automatic reconciliation every night between the two databases.
## Notes
Year 5, month 04. Author: Karim. Approval expected from: architecture board (security).
"""),
    "c21_adr_draft": ("""# 11. Moderniser l'API
## Statut
En cours
## Contexte
L'application mobile est lente.
## Décision
Je pense qu'il faudrait sans doute passer à un protocole binaire entre l'application mobile et Catalogue.
## Conséquences
- (+) plus rapide
- (+) plus moderne
## Notes
Année 5, mois 04. Auteur : Tom.
""", """# 11. Modernise the API
## Status
In progress
## Context
The mobile application is slow.
## Decision
I think we should probably move to a binary protocol between the mobile application and Catalogue.
## Consequences
- (+) faster
- (+) more modern
## Notes
Year 5, month 04. Author: Tom.
"""),
    "c21_adr_fixed": ("""# 11. Échanger en binaire entre l'application mobile et Catalogue
## Statut
Proposée
## Contexte
Sur le réseau d'un festival, la liste des concerts met 4 secondes à s'afficher. Les deux tiers du temps passent à
transférer 900 kilo-octets de texte. Options : compresser le texte, paginer, passer à un protocole binaire.
## Décision
Nous échangerons la liste des concerts dans un format binaire décrit par un contrat partagé.
Raison technique : le message passe de 900 à environ 200 kilo-octets.
Raison métier : au-delà de 3 secondes d'attente, un visiteur sur trois quitte l'application.
La pagination a été écartée : les recherches hors connexion ont besoin de la liste entière.
## Conséquences
- (+) affichage attendu en moins de 2 secondes sur un réseau chargé
- (-) les messages ne se lisent plus à l'œil nu : il faut un outil pour déboguer
- (-) l'application et Catalogue partagent un contrat : un champ ne se supprime plus sans prévenir
## Conformité
Mesure continue : 95 % des affichages en moins de 2 secondes. Test de compatibilité du contrat à chaque livraison.
## Notes
Année 5, mois 04. Auteur : Tom. Approbation attendue : comité d'architecture (deux équipes concernées).
""", """# 11. Exchange binary messages between the mobile application and Catalogue
## Status
Proposed
## Context
On a festival network, the list of concerts takes 4 seconds to appear. Two thirds of that time go into transferring
900 kilobytes of text. Options: compress the text, paginate, move to a binary protocol.
## Decision
We will exchange the list of concerts in a binary format described by a shared contract.
Technical reason: the message goes from 900 to about 200 kilobytes.
Business reason: beyond 3 seconds of waiting, one visitor in three leaves the application.
Pagination was ruled out: offline searches need the whole list.
## Consequences
- (+) display expected in less than 2 seconds on a busy network
- (-) messages can no longer be read with the naked eye: debugging needs a tool
- (-) the application and Catalogue share a contract: a field can no longer be removed without warning
## Compliance
Continuous measurement: 95% of displays in less than 2 seconds. Compatibility test of the contract at each release.
## Notes
Year 5, month 04. Author: Tom. Approval expected from: architecture board (two teams affected).
"""),
    # lecture 1
    "c21_anti_title": ("Trois pièges à la suite : sortir de l'un fait tomber dans le suivant",
                       "Three traps in a row: escaping one leads into the next"),
    "c21_anti_sub": ("Rouge : l'antipattern. Vert : ce qui permet d'en sortir",
                     "Red: the antipattern. Green: what gets you out of it"),
    "c21_anti_0": ("Se couvrir\n« on verra plus tard »", "Covering your assets\n\"we will see later\""),
    "c21_anti_1": ("Le jour sans fin\n« pourquoi a-t-on fait ça ? »", "Groundhog Day\n\"why did we do that?\""),
    "c21_anti_2": ("L'architecture par e-mail\n« quelle décision ? »", "Email-driven architecture\n\"what decision?\""),
    "c21_anti_c0": ("décider au dernier\nmoment raisonnable,\navec les équipes",
                    "decide at the last\nresponsible moment,\nwith the teams"),
    "c21_anti_c1": ("écrire la raison\ntechnique et la\nraison métier",
                    "write the technical\nand the business\nreason"),
    "c21_anti_c2": ("un seul registre,\net un lien pour\ny renvoyer", "one single register,\nand a link\nto it"),
    "c21_lrm_title": ("Attendre fait baisser le risque, puis ne fait plus que coûter",
                      "Waiting lowers the risk, then only costs money"),
    "c21_lrm_sub": ("Choisir entre deux options : 200 k€ d'enjeu, 4 k€ par semaine d'attente (modèle inventé)",
                    "Choosing between two options: €200k at stake, €4k per week of waiting (invented model)"),
    "c21_lrm_x": ("semaines d'étude avant de décider", "weeks of study before deciding"),
    "c21_lrm_y": ("k€", "€k"),
    "c21_lrm_risk": ("risque de se tromper", "risk of being wrong"),
    "c21_lrm_wait": ("coût de l'attente", "cost of waiting"),
    "c21_lrm_sum": ("total", "total"),
    "c21_lrm_cross": ("croisement : {w} semaines", "crossing: {w} weeks"),
    "c21_lrm_min": ("total minimal : {w} semaines", "lowest total: {w} weeks"),
    "c21_heat_title": ("Une décision lourde mérite des semaines, une petite se prend tout de suite",
                       "A heavy decision deserves weeks, a small one is taken at once"),
    "c21_heat_sub": ("Nombre de semaines d'étude qui minimise le total",
                     "Number of weeks of study that minimises the total"),
    "c21_heat_x": ("enjeu de la décision (k€)", "what is at stake (€k)"),
    "c21_heat_y": ("coût d'une semaine d'attente (k€)", "cost of one week of waiting (€k)"),
    "c21_ground_title": ("Une raison écrite se paie une fois, une raison oubliée se paie toujours",
                         "A written reason is paid for once, a forgotten one is paid for again and again"),
    "c21_ground_sub": ("Heures cumulées passées à écrire, relire ou rediscuter les décisions (une par mois, moyenne "
                       "de 400 tirages)",
                       "Cumulative hours spent writing, reading or rediscussing decisions (one a month, mean of 400 "
                       "draws)"),
    "c21_ground_x": ("mois", "months"),
    "c21_ground_y": ("heures-personnes", "person-hours"),
    "c21_ground_none": ("rien d'écrit", "nothing written"),
    "c21_ground_tech": ("raison technique seule", "technical reason only"),
    "c21_ground_both": ("raisons technique et métier", "technical and business reasons"),
    "c21_why_title": ("Remonter jusqu'à ce que l'entreprise y gagne", "Go up until the company gains something"),
    "c21_why_sub": ("On lit de bas en haut, en demandant « et pourquoi est-ce utile ? »",
                    "Read from bottom to top, asking \"and why is that useful?\""),
    "c21_why_0": ("Cinq services au lieu d'un bloc", "Five services instead of one block"),
    "c21_why_1": ("Chaque service se livre seul", "Each service ships alone"),
    "c21_why_2": ("Déployabilité, testabilité", "Deployability, testability"),
    "c21_why_3": ("Un prix corrigé en une heure, pas en huit jours", "A price fixed in an hour, not in eight days"),
    "c21_why_4": ("Moins de ventes perdues en pleine saison", "Fewer sales lost at the height of the season"),
    "c21_why_l0": ("la décision", "the decision"),
    "c21_why_l1": ("raison technique", "technical reason"),
    "c21_why_l2": ("raison métier", "business reason"),
    "c21_mail_a": ("Le texte dans l'e-mail : autant de versions que de boîtes",
                   "The text in the e-mail: as many versions as mailboxes"),
    "c21_mail_b": ("Un lien dans l'e-mail : une seule version", "A link in the e-mail: a single version"),
    "c21_mail_archi": ("Architecte", "Architect"),
    "c21_mail_v1": ("copie v1", "copy v1"),
    "c21_mail_v2": ("copie v2", "copy v2"),
    "c21_mail_none": ("nouvelle : rien", "newcomer: nothing"),
    "c21_mail_link": ("lien", "link"),
    "c21_mail_new": ("nouvelle : lien", "newcomer: link"),
    "c21_mail_reg": ("Registre\ndes décisions", "Decision\nregister"),
    "c21_spread_title": ("Sans registre, l'ancienne décision survit à la nouvelle",
                         "Without a register, the old decision outlives the new one"),
    "c21_spread_sub": ("Part des 40 personnes qui appliquent la décision en vigueur ; elle change au mois 10",
                       "Share of the 40 people who apply the decision in force; it changes in month 10"),
    "c21_spread_y": ("part (%)", "share (%)"),
    "c21_spread_mail": ("texte dans l'e-mail", "text in the e-mail"),
    "c21_spread_reg": ("lien vers le registre", "link to the register"),
    "c21_spread_change": ("la décision est remplacée", "the decision is replaced"),
    "c21_sig_title": ("Sept décisions d'architecture, trois qui n'en sont pas",
                      "Seven architecture decisions, three that are not"),
    "c21_sig_sub": ("Point plein : la décision touche ce facteur (les cinq facteurs de Michael Nygard)",
                    "Filled dot: the decision affects this factor (Michael Nygard's five factors)"),
    "c21_f_structure": ("Structure", "Structure"),
    "c21_f_characteristics": ("Caractéristiques", "Characteristics"),
    "c21_f_dependencies": ("Dépendances", "Dependencies"),
    "c21_f_interfaces": ("Interfaces", "Interfaces"),
    "c21_f_construction": ("Techniques de\nconstruction", "Construction\ntechniques"),
    "c21_d_split": ("Répartir en cinq services", "Split into five services"),
    "c21_d_grid": ("Retenir les sièges en mémoire", "Hold seats in memory"),
    "c21_d_event": ("Publier « achat confirmé »", "Publish \"purchase confirmed\""),
    "c21_d_contract": ("Prévenir six mois avant de retirer un champ d'API",
                       "Give six months' notice before removing an API field"),
    "c21_d_binary": ("Protocole binaire pour le mobile", "Binary protocol for the mobile app"),
    "c21_d_shared_lib": ("Partager le code des tarifs entre services", "Share pricing code between services"),
    "c21_d_pipeline_ci": ("Livrer seulement si les essais de charge passent", "Release only if load tests pass"),
    "c21_d_json_lib": ("Changer de bibliothèque JSON", "Change the JSON library"),
    "c21_d_button": ("Couleur du bouton d'achat", "Colour of the buy button"),
    "c21_d_sort": ("Algorithme de tri d'une liste de 50 concerts", "Sorting algorithm for a list of 50 concerts"),
    # lecture 2
    "c21_sheet_title": ("Une décision tient sur une page", "A decision fits on one page"),
    "c21_sheet_sub": ("Vert : les cinq sections d'origine (Nygard). Ambre : les deux ajouts conseillés par Richards "
                      "et Ford",
                      "Green: the five original sections (Nygard). Amber: the two additions advised by Richards and "
                      "Ford"),
    "c21_sheet_t": ("Titre", "Title"),
    "c21_sheet_q_t": ("un numéro et une phrase sans ambiguïté", "a number and an unambiguous phrase"),
    "c21_sheet_q_status": ("où en est-on ? remplace quoi, remplacée par quoi ?",
                           "where are we? replaces what, replaced by what?"),
    "c21_sheet_q_context": ("quelle situation nous oblige à décider ? quelles options ?",
                            "what situation forces us to decide? which options?"),
    "c21_sheet_q_decision": ("« Nous ferons... », et surtout POURQUOI", "\"We will...\", and above all WHY"),
    "c21_sheet_q_consequences": ("ce que l'on gagne, ce que l'on perd", "what we gain, what we lose"),
    "c21_sheet_q_compliance": ("comment saura-t-on que la décision est suivie ?",
                               "how will we know that the decision is followed?"),
    "c21_sheet_q_notes": ("auteur, dates, qui a approuvé", "author, dates, who approved"),
    "c21_life_title": ("La vie d'une décision", "The life of a decision"),
    "c21_life_sub": ("On ne modifie pas une décision acceptée : on en écrit une nouvelle qui la remplace",
                     "An accepted decision is not edited: a new one is written to replace it"),
    "c21_life_yes": ("approuvée", "approved"),
    "c21_life_deadline": ("date limite atteinte", "deadline reached"),
    "c21_life_change": ("le contexte a changé", "the context has changed"),
    "c21_life_edit": ("on corrige le texte", "the text is corrected"),
    "c21_life_note": ("raccourci si l'architecte\npeut décider seul", "shortcut if the architect\nmay decide alone"),
    "c21_hist_title": ("Cinq ans de décisions : quatre ont été remplacées, aucune effacée",
                       "Five years of decisions: four were replaced, none was erased"),
    "c21_hist_sub": ("Flèche : la nouvelle décision remplace l'ancienne",
                     "Arrow: the new decision replaces the old one"),
    "c21_hist_x": ("année de Backbeat", "Backbeat year"),
    "c21_lane_structure": ("Structure", "Structure"),
    "c21_lane_after": ("Après l'achat", "After the purchase"),
    "c21_lane_seat": ("Placement", "Seating"),
    "c21_lane_venue": ("Salles", "Venues"),
    "c21_lane_money": ("Reversements", "Settlement"),
    "c21_h_1": ("1. Couches", "1. Layers"),
    "c21_h_2": ("2. Modules", "2. Modules"),
    "c21_h_3": ("3. File d'e-mails", "3. E-mail queue"),
    "c21_h_4": ("4. Greffons par salle", "4. Plug-ins per venue"),
    "c21_h_5": ("5. Pipeline de nuit", "5. Nightly pipeline"),
    "c21_h_6": ("6. Cinq services", "6. Five services"),
    "c21_h_7": ("7. Verrou en base", "7. Database lock"),
    "c21_h_8": ("8. Achat confirmé", "8. Purchase confirmed"),
    "c21_h_9": ("9. Grille en mémoire", "9. In-memory grid"),
    "c21_h_10": ("10. Base séparée", "10. Separate database"),
    "c21_path": ("Décision {n} aujourd'hui : {path}", "Decision {n} today: {path}"),
    "c21_lint_title": ("Le brouillon 11 échoue à quatre contrôles sur six", "Draft 11 fails four checks out of six"),
    "c21_lint_sub": ("Une ligne par décision, une colonne par règle. Rouge : règle non respectée",
                     "One row per decision, one column per rule. Red: broken rule"),
    "c21_r_sections": ("toutes les\nsections", "all the\nsections"),
    "c21_r_state": ("statut\nconnu", "known\nstatus"),
    "c21_r_links": ("liens dans\nles deux sens", "links in\nboth directions"),
    "c21_r_voice": ("voix\nferme", "firm\nvoice"),
    "c21_r_drawback": ("un\ninconvénient", "a\ndrawback"),
    "c21_r_length": ("moins de\n400 mots", "under\n400 words"),
    "c21_ok": ("oui", "yes"),
    "c21_no": ("non", "no"),
    "c21_acc_title": ("Billets lit la table des commandes : la décision 6 n'est pas suivie",
                      "Tickets reads the orders table: decision 6 is not followed"),
    "c21_acc_sub": ("Milliers de requêtes par jour. Vert : table du service. Ambre : exception écrite. Rouge : "
                    "violation",
                    "Thousands of queries per day. Green: own table. Amber: written exception. Red: violation"),
    "c21_s_catalogue": ("Catalogue", "Catalogue"),
    "c21_s_seating": ("Placement", "Seating"),
    "c21_s_sales": ("Ventes", "Sales"),
    "c21_s_tickets": ("Billets", "Tickets"),
    "c21_s_settlement": ("Finance", "Finance"),
    "c21_acc_line": ("{service} lit {table} : {n} 000 requêtes par jour",
                     "{service} reads {table}: {n},000 queries per day"),
    "c21_euros": ("{v} €", "€{v}"),
    "c21_tree_title": ("Ranger selon la portée, pas selon la date", "File by scope, not by date"),
    "c21_tree_sub": ("Organisation inspirée de celle que propose le livre, avec des exemples de Backbeat",
                     "Layout inspired by the one suggested in the book, with Backbeat examples"),
    "c21_tree_root": ("decisions/", "decisions/"),
    "c21_tree_app": ("applications/", "applications/"),
    "c21_tree_common": ("common/", "common/"),
    "c21_tree_ticketing": ("ticketing/", "ticketing/"),
    "c21_tree_radio": ("radio/", "radio/"),
    "c21_tree_integration": ("integration/", "integration/"),
    "c21_tree_company": ("company/", "company/"),
    "c21_tree_e_common": ("« Tout service expose son état de santé »", "\"Every service exposes its health\""),
    "c21_tree_e_ticketing": ("« Retenir les sièges en mémoire »", "\"Hold seats in memory\""),
    "c21_tree_e_radio": ("« Traiter les concerts par un pipeline »", "\"Process concerts with a pipeline\""),
    "c21_tree_e_integration": ("« Publier achat confirmé »", "\"Publish purchase confirmed\""),
    "c21_tree_e_company": ("« Seul le propriétaire d'une base y accède »",
                           "\"Only the owner of a database accesses it\""),
    "c21_pop_title": ("La réponse la plus fréquente est rarement la bonne",
                      "The most frequent answer is seldom the right one"),
    "c21_pop_sub": ("20 000 projets tirés au hasard, trois besoins moteurs chacun : style qui convient (méthode du "
                    "chapitre 19)",
                    "20,000 random projects with three driving needs each: style that fits (method of chapter 19)"),
    "c21_pop_x": ("part des projets (%)", "share of the projects (%)"),
    "c21_pop_none": ("Aucun style seul", "No single style"),
    "c21_ai_title": ("Le modèle élargit la liste, l'équipe pèse et décide",
                     "The model widens the list, the team weighs and decides"),
    "c21_ai_sub": ("Le contexte et la décision restent du côté des personnes",
                   "The context and the decision stay with people"),
    "c21_ai_team": ("Équipe et métier", "Team and business"),
    "c21_ai_archi": ("Architecte", "Architect"),
    "c21_ai_model": ("Modèle de langage", "Language model"),
    "c21_ai_1": ("besoins, budget, priorités", "needs, budget, priorities"),
    "c21_ai_2": ("première analyse, sans aide", "first analysis, unaided"),
    "c21_ai_3": ("« quels compromis ai-je oubliés ? »", "\"which trade-offs did I miss?\""),
    "c21_ai_4": ("liste de compromis possibles", "list of possible trade-offs"),
    "c21_ai_5": ("vérifier, trier, mesurer", "check, sort, measure"),
    "c21_ai_6": ("proposition de décision", "proposed decision"),
    "c21_ai_7": ("décision et raisons", "decision and reasons"),
    # exercises
    "c21_x_stakes": ("Enjeu de {s} k€", "€{s}k at stake"),
    "c21_x_proto_sub": ("Total (attente, risque, prototype) selon le nombre de semaines d'étude",
                        "Total (waiting, risk, prototype) by number of weeks of study"),
    "c21_x_study": ("étude sur papier", "paper study"),
    "c21_x_proto": ("prototype (10 k€)", "prototype (€10k)"),
    "c21_x_proto_line": ("{name} : {w} semaines, total {c} k€", "{name}: {w} weeks, total €{c}k"),
    "c21_x_opts": ("Décision {n} : {k} options citées", "Decision {n}: {k} options listed"),
    "c21_x_opts_word": ("Options", "Options"),
    "c21_x_rules": ("{name} : règles non respectées : {rules}", "{name}: broken rules: {rules}"),
    "c21_x_none": ("aucune", "none"),
    "c21_x_draft": ("Brouillon", "Draft"),
    "c21_x_fixed": ("Version corrigée", "Corrected version"),
}

LABELS = {k: {"fr": fr, "en": en} for k, (fr, en) in _PAIRS.items()}
