# Glossary / Glossaire FR-EN

Reference terminology of the French and English notebooks. / Terminologie de référence des notebooks.

## 01 - Introduction: what is software architecture?

| Français | English | Note |
|---|---|---|
| architecture logicielle | software architecture | caractéristiques, composants logiques, style et décisions |
| caractéristique d'architecture | architectural characteristic | qualité que le système doit avoir (« -ilité ») |
| composant logique | logical component | brique du comportement de l'application |
| style d'architecture | architecture style | forme générale du système |
| décision d'architecture | architecture decision | règle de construction, que l'on peut violer et vérifier |
| principe de conception | design principle | préférence qui guide les cas non couverts par une règle |
| compromis | trade-off | gagner sur un critère en perdant sur un autre |
| point de bascule | tipping point | valeur à partir de laquelle on changerait de décision |
| centile | percentile | 95e centile : 95 % des mesures sont en dessous |
| fil rouge | running example | ici, Backbeat |

## 02 - Architectural thinking

| Français | English | Note |
|---|---|---|
| conception | design | choix locaux, faciles à changer ; à l'autre bout de la gamme se trouve l'architecture |
| pyramide des connaissances | knowledge pyramid | ce que je sais faire, ce que je connais sans savoir le faire, ce dont j'ignore l'existence |
| largeur technique | technical breadth | nombre de sujets que l'on connaît assez pour y penser au bon moment |
| profondeur technique | technical depth | degré de maîtrise d'un sujet |
| homme des cavernes congelé | frozen caveman | architecte qui ramène chaque projet à une vieille frayeur |
| règle des vingt minutes | 20-minute rule | apprendre un peu chaque jour, avant d'ouvrir sa messagerie |
| radar personnel | personal radar | techniques classées en adopter, essayer, évaluer, éviter |
| sujet | topic | canal de messages lu par tous les abonnés |
| file | queue | canal de messages où chaque message est lu une seule fois |
| aiguillage | exchange | point d'entrée AMQP qui recopie les messages vers des files |
| destinataire | consumer, recipient | module qui lit les messages |
| objectifs du métier | business drivers | ce qui fait réussir l'entreprise, à traduire en caractéristiques |
| piège du goulot d'étranglement | bottleneck trap | l'architecte garde le code critique et l'équipe l'attend |
| chemin critique | critical path | travail dont dépend tout le reste |

## 03 - Modularity

| Français | English | Note |
|---|---|---|
| module | module | regroupement logique de code lié (paquet, classe, ensemble de fonctions) |
| modularité | modularity | fait de découper un système en morceaux, et choix des frontières |
| granularité | granularity | taille des morceaux |
| cohésion | cohesion | degré auquel les parties d'un module méritent d'être ensemble |
| manque de cohésion (LCOM) | lack of cohesion in methods (LCOM) | mesure des méthodes d'une classe qui ne partagent aucun champ |
| couplage entrant, ou afférent | afferent coupling | nombre de modules qui dépendent de moi |
| couplage sortant, ou efférent | efferent coupling | nombre de modules dont je dépends |
| instabilité | instability | part du couplage sortant dans le couplage total ; élevée = facile à changer |
| abstraction | abstractness | part des classes abstraites dans un module |
| séquence principale | main sequence | droite A + I = 1, équilibre entre abstraction et instabilité |
| zone de douleur | zone of pain | code concret dont tout le monde dépend |
| zone d'inutilité | zone of uselessness | abstractions que personne n'utilise |
| connascence | connascence | lien qui oblige à modifier deux morceaux ensemble |
| localité | locality | distance entre deux morceaux connascents |
| situation de compétition, ou course | race condition | le résultat dépend de l'ordre d'arrivée de deux exécutions |

## 04 - Architectural characteristics defined

| Français | English | Note |
|---|---|---|
| caractéristique d'architecture | architectural characteristic | qualité hors du domaine, qui influence la structure et compte pour le succès |
| exigence non fonctionnelle | non-functional requirement | autre nom courant, que Richards et Ford évitent |
| caractéristique explicite | explicit characteristic | écrite dans le besoin |
| caractéristique implicite | implicit characteristic | jamais demandée, mais son absence fait échouer le projet |
| caractéristique d'exploitation | operational characteristic | se voit quand le système tourne (disponibilité, performance) |
| caractéristique structurelle | structural characteristic | se voit quand le code change (maintenabilité, extensibilité) |
| caractéristique transversale | cross-cutting characteristic | traverse tous les modules (sécurité, confidentialité) |
| disponibilité | availability | part du temps où le service peut être utilisé |
| fiabilité | reliability | le service rendu est correct, sans perte ni erreur |
| reprise | recoverability | capacité à repartir après une panne, avec quelles données |
| langage omniprésent | ubiquitous language | vocabulaire défini en commun et utilisé par toute l'équipe |
| front de Pareto | Pareto front | ensemble des compromis qu'on ne peut améliorer sans perdre ailleurs |
| la moins mauvaise architecture | least worst architecture | celle dont le point le plus faible reste acceptable |
| équité | fairness | caractéristique inventée pour la vente d'un festival (exercice B5) |

## 05 - Identifying architectural characteristics

| Français | English | Note |
|---|---|---|
| caractéristique implicite | implicit characteristic | attendue sans que personne la demande (sécurité, disponibilité) |
| caractéristique explicite | explicit characteristic | écrite ou chiffrée dans l'expression du besoin |
| caractéristique composite | composite characteristic | se décompose en caractéristiques mesurables (l'agilité, par exemple) |
| préoccupation du domaine | domain concern | but métier à traduire en caractéristiques |
| scalabilité | scalability | supporter une charge qui grandit |
| élasticité | elasticity | supporter une charge qui varie brusquement |
| kata d'architecture | architecture kata | exercice court de conception, en groupe |
| caractéristiques déterminantes | driving characteristics | les trois ou quatre qui orientent vraiment la structure |

## 06 - Measuring and governing characteristics

| Français | English | Note |
|---|---|---|
| centile (p95, p99) | percentile (p95, p99) | valeur sous laquelle se trouvent 95 % ou 99 % des mesures |
| complexité cyclomatique | cyclomatic complexity | nombre de chemins indépendants dans une fonction |
| graphe de flot | control flow graph | instructions et branchements d'une fonction |
| couverture de code | code coverage | part du code exécutée par les tests |
| test de mutation | mutation testing | abîmer le code pour vérifier que les tests le voient |
| gouvernance de l'architecture | architecture governance | s'assurer que les règles décidées restent vraies |
| fonction d'aptitude | fitness function | contrôle objectif et automatique d'une caractéristique |
| budget de latence | latency budget | temps maximal réparti entre les étapes |
| ingénierie du chaos | chaos engineering | provoquer des pannes pour vérifier la résistance |

## 07 - The scope of characteristics: architectural quanta

| Français | English | Note |
|---|---|---|
| quantum d'architecture (pl. quanta) | architecture quantum (pl. quanta) | plus petite partie du système qui fonctionne seule |
| portée | scope | périmètre auquel s'applique une caractéristique |
| couplage sémantique | semantic coupling | imposé par le métier |
| couplage d'implémentation | implementation coupling | créé par nos choix techniques |
| couplage statique | static coupling | câblage : ce qu'il faut pour exister et démarrer |
| couplage dynamique | dynamic coupling | né d'un échange pendant l'exécution |
| synchrone / asynchrone | synchronous / asynchronous | l'appelant attend la réponse, ou non |
| contexte borné | bounded context | domaine qui garde son propre vocabulaire et ses données |
| cloison | bulkhead | part de capacité réservée pour contenir une panne |
| disjoncteur | circuit breaker | cesse d'appeler un service qui échoue |
| file de messages | message queue | tampon entre un producteur et un consommateur |

## 08 - Component-based thinking

| Français | English | Note |
|---|---|---|
| composant logique | logical component | bloc du système qui remplit une fonction du métier ; un dossier de code |
| architecture logique | logical architecture | les composants et leurs échanges, sans la technique |
| architecture physique | physical architecture | services, bases, interfaces et protocoles |
| approche par parcours | workflow approach | un composant candidat par étape d'un parcours |
| approche acteur / action | actor/action approach | un composant candidat par action de chaque acteur, système compris |
| piège des entités | entity trap | antipattern : un « gestionnaire » par donnée |
| récit utilisateur | user story | demande courte écrite du point de vue de celui qui en a besoin |
| couplage afférent (CA) | afferent coupling (CA) | nombre de composants qui dépendent de moi |
| couplage efférent (CE) | efferent coupling (CE) | nombre de composants dont je dépends |
| couplage temporel | temporal coupling | dépendance d'ordre, de délai ou de transaction, absente du graphe d'appels |
| loi de Déméter | Law of Demeter | principe de moindre connaissance : en savoir le moins possible sur les autres |
| granularité | granularity | taille des composants ou des services |
| matrice de structure des dépendances | dependency structure matrix (DSM) | tableau croisé : qui dépend de qui |

## 09 - Foundations of architecture styles

| Français | English | Note |
|---|---|---|
| style d'architecture | architecture style | forme générale du système : composants, déploiement, communication, données |
| pattern | pattern | solution éprouvée à un problème précis dans un contexte précis |
| grosse boule de boue | big ball of mud | absence de structure : tout dépend de tout |
| partitionnement technique | technical partitioning | premier niveau du code rangé par technique (écrans, métier, données) |
| partitionnement par domaine | domain partitioning | premier niveau du code rangé par activité du métier |
| architecture monolithique | monolithic architecture | tout le code se déploie en une seule unité |
| architecture distribuée | distributed architecture | plusieurs unités de déploiement qui se parlent par le réseau |
| illusions de l'informatique distribuée | fallacies of distributed computing | croyances fausses sur le réseau, listées chez Sun à partir de 1994 |
| couplage par tampon | stamp coupling | recevoir une structure entière pour n'en utiliser que quelques champs |
| idempotence | idempotence | propriété d'une opération que l'on peut répéter sans changer le résultat |
| compensation | compensating update | opération inverse qui annule une étape déjà validée |
| trace distribuée | distributed trace | parcours d'une demande à travers les services, relié par un identifiant |
| loi de Conway | Conway's law | un système copie la structure de communication de l'organisation |
| manœuvre de Conway inversée | inverse Conway maneuver | former d'abord les équipes qui produiront l'architecture voulue |
| équipe alignée sur un flux | stream-aligned team | équipe responsable d'une activité de bout en bout |

## 10 - Layered architecture

| Français | English | Note |
|---|---|---|
| architecture en couches | layered architecture (n-tier) | code rangé par nature technique |
| couche de présentation | presentation layer | pages et saisies |
| couche métier | business layer | règles de gestion |
| couche de persistance | persistence layer | traduction des demandes en SQL |
| couche fermée | closed layer | ne peut pas être sautée |
| couche ouverte | open layer | facultative sur le trajet |
| couches d'isolation | layers of isolation | un changement n'atteint pas les autres couches si le contrat tient |
| gouffre | architecture sinkhole | requêtes transmises de couche en couche sans aucun travail |
| passe-plat | hand-over (pass-through) | fonction qui transmet ses arguments sans rien faire |
| unité de déploiement | deployment unit | ce qui se livre et s'arrête d'un seul coup |
| double de test | test double | remplaçant d'un composant pendant un test |

## 11 - Modular monolith

| Français | English | Note |
|---|---|---|
| monolithe modulaire | modular monolith | un seul bloc livré, rangé par domaine |
| module | module | domaine ou sous-domaine du monolithe |
| structure monolithique | monolithic structure | un dépôt, un dossier par module |
| structure modulaire | modular structure | un paquet par module, assemblés à la livraison |
| de pair à pair | peer to peer | un module en appelle un autre directement |
| médiateur | mediator | composant qui appelle les modules à leur place |
| porte publique | public door (public API) | ce qu'un module accepte de montrer aux autres |
| accès privé | private access | import d'un fichier interne d'un autre module |
| nœud de modules | knot of modules | modules qui dépendent les uns des autres en rond |
| érosion | erosion | dérive progressive du code par rapport au plan |
| grosse boule de boue | big ball of mud | système sans structure lisible |
| extraire un service | extract a service | sortir un module du monolithe pour le déployer seul |

## 12 - Pipeline architecture

| Français | English | Note |
|---|---|---|
| pipeline, tuyaux et filtres | pipeline, pipes and filters | suite d'étapes reliées à sens unique |
| filtre | filter | étape à tâche unique, indépendante des autres |
| tuyau | pipe | lien à sens unique entre deux filtres |
| producteur | producer (source) | fait entrer les données |
| transformateur | transformer | un enregistrement entre, un sort |
| testeur | tester | laisse passer un enregistrement, ou non |
| consommateur | consumer (sink) | termine le flux |
| par lots | in batches | chaque étape finit tout avant la suivante |
| au fil de l'eau | streaming | chaque enregistrement avance seul jusqu'au bout |
| goulet | bottleneck | étape la plus lente, qui fixe le débit |
| débit | throughput | nombre d'enregistrements traités par seconde |
| contre-pression | backpressure | un tuyau plein bloque l'étape précédente |
| idempotent | idempotent | même résultat si l'opération est faite deux fois |
| embranchement | fork | un filtre qui alimente plusieurs tuyaux |

## 13 - Microkernel architecture

| Français | English | Note |
|---|---|---|
| micronoyau, architecture à greffons | microkernel, plug-in architecture | un cœur minimal entouré de composants qui portent les cas particuliers |
| cœur | core system | ce qui est commun et stable ; le déroulement ordinaire |
| greffon | plug-in | composant autonome qui ajoute ou spécialise un comportement |
| registre | registry | annuaire qui dit quel greffon répond à quel besoin |
| contrat | contract | ce que le cœur envoie, ce qu'il reçoit, et les opérations attendues |
| adaptateur | adapter | traduit une interface étrangère vers le contrat du système |
| degré de micronoyau | microkern-ality | moins le cœur est utile seul, plus le système est un micronoyau |
| cœur volatil | volatile core | cœur qui change souvent ; annule le bénéfice du style |
| test de contrat | contract test | mêmes vérifications jouées sur toutes les implémentations d'un contrat |
| enfer des dépendances | dependency hell | exigences de versions incompatibles entre composants |
| isomorphisme domaine / architecture | domain/architecture isomorphism | la forme du problème ressemble à celle du style |

## 14 - Service-based architecture

| Français | English | Note |
|---|---|---|
| architecture basée sur des services | service-based architecture | quelques services à gros grain, souvent autour d'une base partagée |
| service de domaine | domain service | service qui couvre un domaine entier du métier |
| façade | API facade | entrée d'un service, qui enchaîne les étapes d'une demande |
| transaction ACID | ACID transaction | tout ou rien, isolé, durable |
| mise à jour compensatoire | compensating update | action qui annule une écriture déjà validée ailleurs |
| cohérence à terme | eventual consistency | les données finissent par concorder, pas immédiatement |
| base partagée | shared (monolithic) database | une seule base pour tous les services |
| bibliothèque d'entités | entity library | code partagé qui décrit les tables |
| passerelle d'API | API gateway | point d'entrée commun : sécurité, mesures, répartition |
| répartiteur de charge | load balancer | distribue les demandes entre plusieurs instances |
| palier | stepping stone | style intermédiaire d'une migration |

## 15 - Event-driven architecture

| Français | English | Note |
|---|---|---|
| architecture pilotée par les événements | event-driven architecture (EDA) | des processeurs réagissent à des faits publiés sur un broker |
| événement initiateur | initiating event | vient de l'extérieur et démarre le flux |
| événement dérivé | derived event | publié par un processeur pour dire ce qu'il a fait |
| processeur d'événements | event processor | service qui réagit à un type d'événement |
| broker (courtier de messages) | event broker | transporte événements et messages dans des canaux |
| charge utile | payload | contenu d'un événement : clé seule ou données |
| événement anémique | anaemic event | trop pauvre pour que l'abonné sache quoi faire |
| événement empoisonné | poison event | événement que des processeurs se renvoient sans fin |
| nuée de moucherons | swarm of gnats | trop d'événements minuscules pour une seule action |
| chorégraphie / médiateur | choreography / mediator | flux sans chef / flux dirigé par un composant |
| accusé de réception | acknowledgement | confirme au broker qu'un message est traité |
| consommateur idempotent | idempotent consumer | traiter deux fois le même message ne change rien |
| numéro de corrélation | correlation id | relie une réponse à sa question |
| couplage par la structure | stamp coupling | partager une structure dont on n'utilise qu'une partie |
| cohérence à terme | eventual consistency | les copies finissent par être à jour, avec un délai |

## 16 - Space-based architecture

| Français | English | Note |
|---|---|---|
| architecture basée sur l'espace | space-based architecture | données en mémoire dans des unités répliquées, base en arrière-plan |
| espace de tuples | tuple space | mémoire partagée où des processeurs déposent et lisent des données |
| unité de traitement | processing unit | code métier et cache en mémoire, répliqués selon la charge |
| intergiciel virtualisé | virtualized middleware | grilles de messages, de données, de traitement et gestionnaire de déploiement |
| grille de données | data grid | tient les caches des unités synchronisés |
| pompe de données | data pump | file asynchrone qui emporte les mises à jour vers la base |
| écrivain / lecteur de données | data writer / data reader | seuls composants qui connaissent la base |
| cache répliqué | replicated cache | chaque unité possède toutes les données |
| cache distribué | distributed cache | données dans un cache extérieur, interrogé par le réseau |
| cache de proximité | near cache | petit extrait local devant un cache central |
| collision de données | data collision | deux mises à jour qui se croisent pendant la réplication |
| latence de réplication | replication latency | temps pour qu'une mise à jour atteigne les autres copies |
| démarrage à froid | cold start | rechargement du cache quand plus aucune unité ne le détient |
| verrou optimiste | optimistic lock | écriture refusée si la donnée a changé depuis la lecture |

## 17 - Orchestration-driven SOA

| Français | English | Note |
|---|---|---|
| SOA pilotée par l'orchestration | orchestration-driven SOA | services rangés par nature technique, reliés par un bus central |
| bus de services d'entreprise | enterprise service bus (ESB) | route, traduit et enchaîne les messages entre systèmes |
| moteur d'orchestration | orchestration engine | exécute les enchaînements d'étapes et les transactions |
| service métier | business service | point d'entrée sans code : un nom et des données |
| service d'entreprise | enterprise service | brique fine partagée par toute l'organisation |
| service applicatif | application service | utile à une seule application, non partagé |
| service d'infrastructure | infrastructure service | sécurité, journaux, surveillance |
| modèle canonique | canonical model | format unique imposé à tous pour une même notion |
| contexte délimité | bounded context | zone où une notion a un seul sens (DDD) |
| couche anticorruption | anti-corruption layer | traduit un modèle étranger à la frontière du système |
| hub d'intégration | integration hub | point central qui relie des systèmes hétérogènes |
| SOA accidentelle | accidental SOA | antipatron : le métier glisse peu à peu dans le bus |

## 18 - Microservices

| Français | English | Note |
|---|---|---|
| contexte délimité | bounded context | frontière où les mots, le code et les données ont un seul sens |
| désintégrateurs / intégrateurs | disintegrators / integrators | raisons de séparer / de regrouper des services |
| grains de sable | grains of sand | antipatron : services trop fins |
| couche d'API | API layer, API gateway | aiguillage et sécurité, sans règle métier |
| side-car | sidecar | processus voisin du service, porte les fonctions techniques |
| maillage de services | service mesh | side-cars reliés à un plan de contrôle |
| micro-interface | micro-frontend | morceau d'écran livré par l'équipe du domaine |
| disjoncteur | circuit breaker | cesse d'appeler un service malade, puis essaie de nouveau |
| cloison | bulkhead | ressources réservées pour qu'une panne ne se propage pas |
| délai maximal | timeout | durée au-delà de laquelle on n'attend plus |
| chorégraphie | choreography | chaque service réagit aux événements, sans chef |
| orchestration | orchestration | un service dédié déroule les étapes |
| saga | saga | suite de transactions locales, défaites en cas d'échec |
| compensation | compensating transaction | action qui défait une étape déjà validée |
| monolithe distribué | distributed monolith | plusieurs services, un seul quantum |

## 19 - Choosing the appropriate style

| Français | English | Note |
|---|---|---|
| style d'architecture | architecture style | forme générale d'un système : découpage, déploiement, communication |
| critère de décision | decision criterion | ce qui départage deux styles : caractéristiques, données, organisation, communication |
| isomorphisme domaine/architecture | domain/architecture isomorphism | la forme du problème ressemble à celle du style |
| quantum d'architecture | architecture quantum | partie déployable seule, avec ses propres caractéristiques |
| analyse de sensibilité | sensitivity analysis | vérifier si le choix change quand les poids changent |
| note pondérée | weighted score | moyenne des étoiles selon l'importance des critères |
| seuil éliminatoire | cut-off threshold | un style trop faible sur un critère vital est écarté |
| architecture hybride | hybrid architecture | plusieurs styles réunis dans un même système |
| grille en mémoire | in-memory data grid | copies de données partagées entre machines, sans base sur le chemin |

## 20 - Architectural patterns

| Français | English | Note |
|---|---|---|
| patron d'architecture | architectural pattern | réponse connue à un problème, dans un contexte |
| architecture hexagonale (ports et adaptateurs) | hexagonal architecture (ports and adapters) | le métier au centre, les techniques autour |
| side-car | sidecar | programme voisin d'un service, qui porte l'exploitation |
| maillage de services | service mesh | ensemble des side-cars et de leur plan de contrôle |
| plan de contrôle | control plane | configure tous les side-cars |
| couplage orthogonal | orthogonal coupling | deux préoccupations indépendantes qui doivent se croiser |
| disjoncteur | circuit breaker | cesse d'appeler un service en panne pendant un moment |
| orchestration | orchestration | un service dirige le flux et en garde l'état |
| CQRS | CQRS (command-query responsibility segregation) | modèles séparés pour écrire et pour lire |
| modèle de lecture | read model | table préparée pour un écran, mise à jour avec un retard |
| un broker par domaine | domain-broker pattern | chaque domaine possède son infrastructure d'événements |

## 21 - Architectural decisions

| Français | English | Note |
|---|---|---|
| décision d'architecture | architecture decision | touche la structure, les caractéristiques, les dépendances, les interfaces ou la construction |
| se couvrir | Covering Your Assets | antipattern : repousser une décision par peur de se tromper |
| jour sans fin | Groundhog Day | antipattern : rediscuter sans cesse, faute de raisons écrites |
| architecture par e-mail | Email-Driven Architecture | antipattern : décision perdue dans les messageries |
| dernier moment raisonnable | last responsible moment | attendre d'en savoir assez, sans bloquer l'équipe |
| fiche de décision (ADR) | architecture decision record (ADR) | titre, statut, contexte, décision, conséquences |
| registre des décisions | decision log | l'ensemble des fiches, numérotées |
| remplacée par | superseded by | statut d'une décision annulée par une plus récente |
| demande d'avis (RFC) | request for comments (RFC) | brouillon ouvert aux avis jusqu'à une date fixée |
| conformité | compliance | comment on vérifie que la décision est appliquée |
| justification | justification | la raison technique **et** la valeur pour le métier |

## 22 - Analyzing architecture risk

| Français | English | Note |
|---|---|---|
| matrice des risques | risk matrix | gravité × probabilité, de 1 à 9 |
| gravité | impact | effet du risque s'il se réalise, de 1 à 3 |
| probabilité | likelihood | chances qu'il se réalise, de 1 à 3 |
| évaluation des risques | risk assessment | tableau critères × domaines |
| direction du risque | direction of risk | en hausse, en baisse ou stable, d'après des mesures |
| risk storming | risk storming | atelier : identifier seul, s'accorder, réduire ensemble |
| réduction du risque | risk mitigation | changer l'architecture pour baisser gravité ou probabilité |
| ancrage | anchoring | une première estimation entendue attire les suivantes |
| engagement de service | service-level agreement (SLA) | contractuel, souvent avec des pénalités |
| objectif de service | service-level objective (SLO) | visé, sans engagement contractuel |
| patron de l'ambulance | Ambulance pattern | une voie prioritaire pour les demandes urgentes |
| salle d'attente virtuelle | virtual waiting room | fait entrer les visiteurs par vagues |

## 23 - Diagramming architecture

| Français | English | Note |
|---|---|---|
| cohérence de représentation | representational consistency | montrer la partie dans l'ensemble avant de changer de vue |
| attachement irrationnel à l'artefact | irrational artifact attachment | défendre un objet à proportion du temps passé à le fabriquer |
| modèle C4 | C4 model | quatre niveaux de zoom : contexte, conteneurs, composants, code |
| contexte (C4) | context (C4) | le système en une boîte, avec ses acteurs et ses voisins |
| conteneur (C4) | container (C4) | chose qui s'exécute ou stocke des données séparément ; rien à voir avec Docker |
| diagramme de séquence | sequence diagram | montre l'ordre des échanges et qui attend qui |
| légende | key | explique formes, couleurs et traits d'un schéma |
| calque sémantique | semantic layer | couche de dessin qui porte un sens, ajoutée à la topologie |
| schéma comme code | diagram as code | schéma décrit par du texte, versionné et dessiné par un outil |
| schéma périmé | stale diagram | schéma dont les liens ne correspondent plus au code |

## 24 - Making teams effective

| Français | English | Note |
|---|---|---|
| contraintes, limites (la « pièce ») | constraints, boundaries (the "room") | espace de liberté laissé à l'équipe par l'architecte |
| architecte contrôleur | control-freak architect | décide de tout, limites trop serrées |
| architecte de salon | armchair architect | absent, loin du code, limites trop lâches |
| leadership élastique | elastic leadership | présence ajustée à l'équipe (Roy Osherove) |
| perte de processus | process loss | écart entre production potentielle et réelle d'une équipe |
| loi de Brooks | Brooks's law | ajouter des personnes à un projet en retard le retarde encore |
| ignorance pluraliste | pluralistic ignorance | chacun approuve en public ce qu'il rejette en privé |
| dilution de la responsabilité | diffusion of responsibility | chacun suppose qu'un autre s'en charge |
| liste de contrôle | checklist | points indépendants, importants, faciles à oublier |
| effet Hawthorne | Hawthorne effect | on change de comportement quand on se sait observé |
| droits de décision | decision rights | qui décide seul, qui propose, qui valide |

## 25 - Negotiation and leadership

| Français | English | Note |
|---|---|---|
| position, intérêt | position, interest | ce que l'on réclame, et pourquoi on le réclame (Fisher et Ury) |
| les « neuf » de disponibilité | nines of availability | trois neuf = 99,9 %, soit 8 h 46 min d'arrêt par an |
| diviser pour régner | divide and conquer | réserver une exigence à la partie qui en a besoin |
| panne de cause commune | common-cause failure | panne qui touche toutes les copies à la fois |
| la démonstration l'emporte sur la discussion | demonstration defeats discussion | mesurer ensemble plutôt que débattre |
| les 4 C de l'architecture | the 4 Cs of architecture | communication, collaboration, clarté, concision |
| complexité essentielle | essential complexity | complexité qui vient du problème |
| complexité accidentelle | accidental complexity | complexité ajoutée par nos choix |
| goulot d'étranglement | bottleneck | ressource qui limite la capacité de l'ensemble |
| travail profond, flux | deep work, flow | concentration longue, sans interruption |
| délai de mise sur le marché | time to market | temps entre l'idée et sa disponibilité pour les clients |

## 26 - Architectural intersections

| Français | English | Note |
|---|---|---|
| intersection de l'architecture | architectural intersection | point de contact entre l'architecture et son environnement |
| désalignement | misalignment | l'architecture et son environnement poursuivent des buts différents |
| cache répliqué, cache réparti | replicated cache, partitioned cache | copie complète partout, ou une part par instance |
| contrainte d'architecture | architectural constraint | restriction sans laquelle l'architecture n'atteint pas son but |
| topologie de données | data topology | une base, une par domaine ou une par service |
| manœuvre de Conway inversée | inverse Conway manoeuvre | organiser les équipes pour obtenir l'architecture voulue |
| congruence socio-technique | socio-technical congruence | accord entre dépendances du code et conversations des équipes |
| cloisonnement | bulkhead | réserver des ressources pour contenir une panne |
| isomorphisme domaine-architecture | domain-to-architecture isomorphism | la forme de la solution correspond à celle du problème |
| inconnues inconnues | unknown unknowns | ce que l'on ignore ignorer |
| théorie de la résidualité | residuality theory | éprouver l'architecture par des chocs et noter ce qui reste (O'Reilly) |
| garde-fou | guardrail | vérification déterministe de la sortie d'un modèle |
| évaluation d'un modèle | evals | exemples annotés, rejoués à chaque changement de modèle |

## 27 - The laws of software architecture, revisited

| Français | English | Note |
|---|---|---|
| compromis | trade-off | ce que l'on gagne et ce que l'on paie en même temps |
| bibliothèque partagée | shared library | code intégré à chaque application à la compilation |
| service partagé | shared service | code appelé par le réseau à l'exécution |
| hors-contexte (antipattern) | Out of Context (antipattern) | analyse juste, mais sans les poids propres à la situation |
| pondération | weighting | importance donnée à chaque critère dans un contexte |
| point de bascule | tipping point | valeur à partir de laquelle le verdict s'inverse |
| réutilisation | reuse | effort économisé contre coordination ajoutée |
| gamme | spectrum | positions intermédiaires entre deux extrêmes |
| seuil de révision | review threshold | valeur qui rouvre une décision |
| corollaire | corollary | conséquence directe d'une loi |
| rattrapage | catch-up | vidage de la file après une panne |
| étude de cas (kata) | kata | exercice de conception sans corrigé unique |
