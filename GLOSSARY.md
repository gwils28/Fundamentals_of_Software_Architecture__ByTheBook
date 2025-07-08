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
