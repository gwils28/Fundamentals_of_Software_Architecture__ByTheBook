# %% [markdown]
# # Chapitre 4 - Cours 1 : qu'est-ce qu'une caractéristique d'architecture ?
#
# [English version](../../en/04_characteristics_defined/04_lecture_1_what_is_a_characteristic.ipynb)
#
# Le directeur de Backbeat a rédigé son cahier des charges : vendre des billets, placer les gens, encaisser, reverser leur part
# aux salles. Deux équipes pourraient le respecter à la lettre et livrer deux logiciels sans rapport. Le premier s'écroule à
# la première grosse ouverture de ventes. Le second tient, mais coûte dix fois plus cher et demande six mois pour changer un
# bouton. Les **fonctions** sont les mêmes. Ce sont les **qualités** qui diffèrent, et personne n'en a parlé.
#
# Ces qualités s'appellent des **caractéristiques d'architecture**. Les trouver est le travail de l'architecte. Ce chapitre
# apprend à les reconnaître ; le suivant, à les extraire d'un besoin.
#
# Plan :
# 1. Deux questions pour une solution
# 2. Trois critères pour reconnaître une caractéristique
# 3. Conception ou structure ?
# 4. L'explicite et l'implicite
# 5. Quatre familles
# 6. Des mots qui se ressemblent
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 4. Les textes, figures,
# code et données de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
from archkit import ch04_characteristics as c4
from archkit.diagrams import Diagram
from archkit.plotting import set_style
set_style()

# %% [markdown]
# ## 1. Deux questions pour une solution
#
# Un logiciel répond à un problème, et ce problème a deux moitiés : *que doit-il faire ?* (le **domaine**) et *avec quelles
# qualités doit-il le faire ?* (les **caractéristiques**).

# %%
d = Diagram(14, 6.2, title=t("c4_sol_title"), subtitle=t("c4_sol_sub"))
domain = d.box(3, 4.2, t("c4_sol_domain"), w=5, h=1.7, kind="blue", fontsize=11)
char = d.box(3, 1.6, t("c4_sol_char"), w=5, h=1.7, kind="primary", fontsize=11)
solution = d.box(7.9, 2.9, t("c4_sol_solution"), w=2.6, h=1.7, kind="dark", bold=True, fontsize=13)
d.arrow(domain, solution, src="right", dst="left")
d.arrow(char, solution, src="right", dst="left")
for y, key in ((4.6, "team"), (2.9, "law"), (1.2, "tech")):
    d.arrow(d.box(12.2, y, t(f"c4_sol_{key}"), w=2.8, h=0.9, kind="ghost"), solution, src="left", dst="right")
d.show()

# %% [markdown]
# **Lecture.** À gauche, les deux moitiés du problème. À droite, ce qui contraint encore la solution : l'équipe, le budget, la
# loi, l'existant. L'architecte partage la moitié bleue avec le métier. La moitié verte lui revient, car personne d'autre
# ne la défendra.
#
# ### Pourquoi ce nom ?
#
# On rencontre d'autres termes pour la même idée. Les mots orientent la discussion, alors autant savoir ce qu'ils suggèrent.
#
# | Terme | Ce qu'il suggère | Limite |
# |---|---|---|
# | Exigences **non fonctionnelles** | tout ce qui n'est pas une fonction | défini par une négation : difficile à défendre dans un budget |
# | **Attributs de qualité** | un contrôle à la fin | laisse croire qu'on peut ajouter la qualité après coup |
# | **Caractéristiques d'architecture** | ce que la structure doit porter | moins connu, il faut l'expliquer |
#
# Richards et Ford préfèrent le troisième. Essayez en réunion : « il reste du *non fonctionnel* à financer » et « il reste à
# financer *ce qui fera tenir le site samedi* » n'obtiennent pas la même réponse. Dans votre entreprise, gardez le mot déjà
# compris de tous si vous ne pouvez pas le changer : l'idée compte plus que l'étiquette.
#
# ## 2. Trois critères pour reconnaître une caractéristique
#
# Tout ce qui ressemble à une qualité n'est pas une caractéristique d'architecture. Le livre demande que trois conditions
# soient réunies.
#
# 1. **Elle est hors du domaine.** Elle dit *comment* réussir, et non *quoi* faire.
# 2. **Elle influence la structure.** Une bonne conception ne suffit pas : il faut des composants, des frontières ou des
#    déploiements particuliers.
# 3. **Elle est critique ou importante pour le succès.** Chaque caractéristique coûte, alors on en choisit peu.
#
# Passons au crible dix phrases entendues chez Backbeat, au stade où l'entreprise sert 150 salles.

# %%
c4.criteria_figure()

# %% [markdown]
# **Lecture.** Quatre phrases sur dix passent les trois tests. Les autres ne sont pas sans valeur, elles se traitent ailleurs.
#
# - **HTTPS** est indispensable, mais se règle par configuration. Aucune frontière ne bouge.
# - **Deux hébergeurs à la fois** changerait toute la structure. Mais la survie de Backbeat n'en dépend pas : c'est un luxe.
#   Le troisième critère sert surtout à dire non.
# - **Bloquer un siège dix minutes** a bien un effet sur la structure, comme nous l'avons vu avec la course sur un siège
#   du chapitre 3. Cela reste pourtant une règle métier : elle est déjà dans le cahier des charges.
#
# Le verdict dépend du contexte. Au stade « club », avec un pic de 40 requêtes par seconde, un simple programme suffit : la
# première phrase échouerait au deuxième critère. Une caractéristique n'est jamais vraie dans l'absolu, elle l'est
# **pour un système, à un moment donné**.
#
# ## 3. Conception ou structure ?
#
# Le deuxième critère est le plus délicat. Quand peut-on se contenter de mieux écrire le code ? Comparons quatre façons de
# construire Backbeat. Les hypothèses sont inventées, mais d'un ordre de grandeur plausible.
#
# | Construction | Hypothèse | Nature du changement |
# |---|---|---|
# | un seul programme | 16 requêtes en parallèle, 40 ms chacune | point de départ |
# | le même, optimisé | 25 ms par requête (index, cache, moins d'allers-retours) | **conception** |
# | copies, base partagée | chaque copie ajoute sa capacité, la base plafonne à 4 000 requêtes par seconde | **structure** |
# | données divisées par festival | chaque serveur a ses données, 10 % de capacité perdue en répartition | **structure** |
#
# Le calcul de départ tient en une ligne. Un serveur qui traite $w$ requêtes à la fois, en $s$ secondes chacune, en sert
# $w / s$ par seconde : $16 / 0{,}040 = 400$, puis $16 / 0{,}025 = 640$ après optimisation.

# %%
c4.capacity_figure()

# %% [markdown]
# **Lecture.** Les pointillés sont les pics des trois stades de Backbeat.
#
# - **Le pic « club » (40)** passe partout. Investir dans la structure serait du gaspillage.
# - **Le pic « réseau » (600)** dépasse le programme de départ (400). Le programme optimisé (640) passe, mais sur le papier
#   seulement : une machine occupée à 94 % voit ses files d'attente s'envoler. Il faut déjà une deuxième copie, donc un début
#   de structure. Voilà pourquoi la première phrase du tableau est cochée au deuxième critère.
# - **Le pic « festival » (6 000)** est hors d'atteinte pour ces deux-là, et *aussi* pour les copies : au septième serveur,
#   c'est la base commune qui bloque. Seule une autre organisation des données passe, à partir de 11 serveurs.
#
# Voilà ce que « influencer la structure » veut dire : **aucune quantité de bon code** ne fait franchir le dernier palier.
#
# | | Agir par la conception | Agir par la structure |
# |---|---|---|
# | Avantages | rapide, local, réversible | repousse la limite de beaucoup |
# | Inconvénients | plafonne | coûteux, difficile à défaire, ajoute des pannes possibles |
# | Quand | la marge manque de peu | l'objectif dépasse le plafond d'un facteur 2 ou plus |
# | Piège | optimiser sans fin | découper avant d'en avoir besoin |
#
# La **sécurité** montre bien cette frontière. Chiffrer, hacher, vérifier les droits : c'est de la conception, et tout
# système en a besoin. Isoler le traitement des cartes bancaires dans un service à part, avec sa propre base : c'est de la
# structure. La même qualité peut donc être, ou non, une caractéristique d'architecture. La **scalabilité**, elle, finit
# toujours par toucher la structure.
#
# *Ce que le modèle ignore :* les requêtes ne coûtent pas toutes le même prix, et bien avant 100 % de charge, les files
# d'attente s'allongent. Les vraies limites sont donc plus basses.
#
# ## 4. L'explicite et l'implicite
#
# Certaines caractéristiques sont écrites dans le besoin : elles sont **explicites**. D'autres n'y figurent pas, parce que
# tout le monde les croit évidentes : elles sont **implicites**.

# %%
c4.iceberg()

# %% [markdown]
# **Lecture.** Les phrases sous l'eau ne sont prononcées qu'*après* l'incident. C'est à l'architecte de les
# dire avant.
#
# Le même mot peut passer d'un côté à l'autre. Dans une application de gestion interne, la disponibilité est implicite. Dans
# un contrat avec un festival qui prévoit des pénalités par heure d'arrêt, elle devient explicite et chiffrée. Une question
# simple aide à faire remonter l'implicite : *« qu'est-ce qui vous ferait honte dans le journal ? »*
#
# | | Explicite | Implicite |
# |---|---|---|
# | D'où elle vient | cahier des charges, contrat, loi | connaissance du métier, expérience |
# | Risque | être prise au mot sans être comprise | être oubliée, puis payée au prix fort |
# | Ce qu'il faut faire | la traduire en mesure | l'écrire, puis la faire valider |
#
# ## 5. Quatre familles
#
# Il n'existe pas de liste officielle et complète. Le livre range les caractéristiques en familles, qui servent surtout
# d'**aide-mémoire** : on les parcourt pour ne rien oublier. Voici, pour chacune, quelques membres et la question qu'ils
# posent chez Backbeat.

# %%
c4.families_figure()

# %% [markdown]
# **Lecture.** Les familles **exploitation** et **nuage** se voient quand le système tourne. La famille **structure** se voit
# quand le code change : elle intéresse les développeurs, et presque jamais le client, d'où la difficulté de la financer. La
# famille **transversale** réunit ce qui n'entre dans aucune case, et c'est souvent là que se cachent les obligations légales.
#
# Quelques voisines méritent d'être distinguées :
#
# - la **disponibilité** (peut-on acheter ?) et la **reprise** (en combien de temps repart-on, et avec quelles données ?) ;
# - l'**extensibilité** (ajouter une fonction nouvelle) et la **configurabilité** (régler sans toucher au code) ;
# - la **scalabilité** (servir une charge qui grandit) et l'**élasticité** (suivre un pic brutal, puis redescendre).
#
# Cette dernière distinction est vitale pour une billetterie : le chapitre 5 la développe.
#
# ### Et les normes ?
#
# La norme ISO/IEC 25010 propose une classification : performance, compatibilité, utilisabilité, fiabilité, sécurité,
# maintenabilité, portabilité, et adéquation fonctionnelle. Les auteurs du livre écartent cette dernière : savoir si le logiciel *fait ce qu'il
# faut* relève du domaine, pas de l'architecture. Notre premier critère arrive à la même conclusion.
#
# | | Liste normalisée | Liste maison |
# |---|---|---|
# | Avantages | départ rapide, vocabulaire partagé avec un client ou un auditeur | parle du métier, tient en une page |
# | Inconvénients | longue, abstraite, en retard sur les pratiques | à construire et à entretenir |
# | Quand | appel d'offres, audit, premier inventaire | travail quotidien de l'équipe |
#
# ## 6. Des mots qui se ressemblent
#
# « Le site est disponible à 97 %. » Est-ce une information ? Simulons trois systèmes qui échouent *exactement* aussi souvent.
# Un achat y demande six requêtes, espacées de 30 secondes : choisir, bloquer, s'identifier, payer, confirmer, télécharger.

# %%
c4.journeys_figure(np.random.default_rng(4))

# %%
rng = np.random.default_rng(4)
for system in ("outage", "blips", "loses"):
    failed = c4.failing(system, rng.uniform(0, c4.DAY_S, 4_000_000), rng).mean()
    print(t("c4_p_journey", name=t(f"c4_av_{system}").replace("\n", " "), fail=fmt(failed, 1, pct=True),
            ok=fmt(c4.journeys(system, rng), 0, pct=True)))

# %% [markdown]
# **Lecture.** Dans les trois cas, environ 3 % des requêtes échouent. Pourtant :
#
# - avec **une seule panne**, 97 % des achats se passent sans accroc. Les autres clients voient un site fermé, et reviendront ;
# - avec **90 petites coupures**, près d'un achat sur cinq est interrompu en chemin ;
# - le troisième système **répond toujours** : un outil qui vérifie seulement que « le site est en ligne » afficherait 100 %.
#   Il gâche pourtant un achat sur six. Il est *disponible* sans être *fiable*.
#
# Le deuxième et le troisième résultat se retrouvent à la main. Un achat dure $5 \times 30 = 150$ secondes, et une coupure de
# 30 secondes l'atteint s'il commence dans une fenêtre de $150 + 30 = 180$ secondes sur les 960 qui séparent deux coupures :
# $1 - 180/960 \approx 81\ \%$. Pour les pertes au hasard : $(1 - 0{,}031)^6 \approx 83\ \%$.
#
# **Nuance.** La panne unique n'est pas « meilleure » pour autant. Si elle tombe pendant l'ouverture d'un festival, elle ruine
# la journée. Le modèle suppose des achats répartis sur 24 heures, ce qui l'avantage.
#
# Une analogie du monde des réseaux aide à retenir la différence : le protocole IP achemine des paquets sans garantir leur
# arrivée ; TCP, construit au-dessus, vérifie et renvoie ce qui manque. Le premier est disponible, le second est fiable.
#
# ### Fixer son propre vocabulaire
#
# Puisque les mots sont flous, il faut les définir **ensemble, une fois, par écrit**. C'est l'idée du *langage omniprésent*
# d'Eric Evans, dans la conception pilotée par le domaine, appliquée ici aux qualités.

# %%
c4.word_figure()

# %% [markdown]
# **Lecture.** Chacun a raison dans son métier, et personne ne parle de la même chose. La définition du bas ne contient plus
# aucun adjectif : une population (95 % des achats), un seuil (2 s) et une condition (pendant une ouverture).
#
# Voici un extrait du glossaire de Backbeat au stade « réseau ». Les valeurs sont inventées.
#
# | Mot | Notre définition | Ce que nous excluons |
# |---|---|---|
# | Performance | 95 % des achats confirmés en moins de 2 s, pic compris | la vitesse d'affichage des images |
# | Disponibilité | part des achats commencés qui peuvent aboutir | « le serveur répond » |
# | Fiabilité | aucun achat payé sans billet, contrôlé chaque nuit | les e-mails en retard |
# | Déployabilité | une correction en production le jour même | la vitesse d'écriture du code |
#
# Le chapitre 6 montrera comment mesurer ces définitions, puis comment les vérifier automatiquement.
#
# > **À retenir.** Une caractéristique d'architecture est **hors du domaine**, **touche la structure** et **compte pour le
# > succès**. Les plus importantes sont souvent celles dont personne ne parle. Un nom ne suffit pas : il faut une définition
# > mesurable, partagée par l'équipe.
#
# **Suite :** [cours 2, les conflits et l'architecture la moins mauvaise](04_lecture_2_conflicts_and_least_worst.ipynb).
