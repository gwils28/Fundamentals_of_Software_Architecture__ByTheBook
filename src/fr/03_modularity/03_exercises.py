# %% [markdown]
# # Chapitre 3 - Exercices
#
# [English version](../../en/03_modularity/03_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre pour ce chapitre (reformulées). La partie B propose des
# exercices originaux sur Backbeat : **énoncé, rappels, solution, vérification, à retenir**. Prenez un papier : trois
# d'entre eux se résolvent à la main avant de se vérifier par le code.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A7 | Questions du livre | granularité, couplage, cohésion, connascence |
# | B1 | Sept voisinages à nommer | niveaux de cohésion |
# | B2 | Le guichet qui fait tout | LCOM à la main, puis découpage |
# | B3 | Quatre nouveaux modules | instabilité, abstraction, distance |
# | B4 | Des billets refusés à l'entrée | connascence d'algorithme |
# | B5 | Le serpent qui se mord la queue | cycle de dépendances |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import matplotlib.pyplot as plt
from archkit import ch03_modularity as c3
from archkit import metrics
from archkit.plotting import set_style, title, BLUE
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Quelle différence entre modularité et granularité ? Un exemple de chacune.**
#
# La modularité, c'est le fait de découper un système en morceaux. La granularité, c'est la taille de ces morceaux.
# *Modularité* : Backbeat sépare Paiements et Billets, qui changeaient pour des raisons différentes. *Granularité* : faut-il
# un seul module Paiements, ou un pour l'encaissement et un pour les remboursements ? La première question porte sur les
# frontières, la seconde sur leur nombre.
#
# **A2. Quelle différence entre couplage et cohésion ?**
#
# La cohésion mesure à quel point les parties *d'un même module* ont besoin les unes des autres. Le couplage mesure les liens
# *entre des modules différents*. On cherche en général une cohésion forte et un couplage faible, et les deux vont de pair :
# couper un module cohésif crée du couplage.
#
# **A3. Que signifie « connascence » ?**
#
# Deux morceaux sont connascents si modifier l'un oblige à modifier l'autre pour que le système reste correct. C'est un
# vocabulaire qui décrit le *type* d'un couplage, et pas seulement son existence.
#
# **A4. Quelle différence entre connascence statique et dynamique ?**
#
# La statique se voit en lisant le code (un nom, un type, un ordre d'arguments). La dynamique ne se révèle qu'à l'exécution (un
# ordre d'appels, un délai, des valeurs qui doivent changer ensemble, un objet partagé).
#
# **A5. Quelle est la forme la plus forte ?** La connascence **d'identité** : plusieurs composants doivent désigner exactement
# le même objet, par exemple une même file partagée.
#
# **A6. Quelle est la forme la plus faible ?** La connascence **de nom** : s'accorder sur le nom d'une méthode. C'est aussi la
# plus souhaitable, car les outils renomment partout d'un seul geste.
#
# **A7. Dans un même code, laquelle préférer : statique ou dynamique ?** La **statique**. On la détecte par simple analyse du
# code, et on l'améliore avec des outils courants. Une connascence dynamique peut rester cachée des mois, comme la course sur
# un siège du cours 2.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Sept voisinages à nommer
#
# **Énoncé.** Quel est le niveau de cohésion de chacun de ces regroupements ?
#
# 1. Un module qui vérifie qu'une place est libre, la bloque dix minutes et la libère.
# 2. Un module `utils.py` : convertir une date, redimensionner une image, calculer une TVA.
# 3. Un module « nuit » : à 3 h, purger les paniers, sauvegarder la base, envoyer les rapports.
# 4. Un module qui lit un relevé bancaire, puis transmet les lignes lues au rapprochement avec les ventes.
# 5. Un module « notifications » : e-mail, SMS, courrier papier.
# 6. Un module qui, à partir d'une même fiche de concert, met à jour l'affiche et le contrat de l'artiste.
# 7. Un module « ouverture de salle » : désactiver l'alarme, puis allumer, puis ouvrir les portes.
#
# **Rappels.** Demandez-vous *ce que les parties partagent* : un but, des données qui circulent, des données communes, un ordre,
# un moment, une ressemblance, ou rien.
#
# **Solution.**
#
# | # | Niveau | Ce qui est partagé |
# |---|---|---|
# | 1 | Fonctionnelle | un seul but |
# | 2 | Fortuite | rien |
# | 3 | Temporelle | l'heure |
# | 4 | Séquentielle | la sortie de l'un nourrit l'autre |
# | 5 | Logique | une ressemblance |
# | 6 | Communicationnelle | les mêmes données |
# | 7 | Procédurale | un ordre |
#
# **Vérification.** Le cas 5 se discute, et c'est voulu. Si ces trois envois partagent un même mécanisme (choisir le canal,
# réessayer, garder une trace), le module sert un but unique : « prévenir quelqu'un ». Il devient fonctionnel. La cohésion
# dépend de ce que le module *fait*, pas de son titre.
#
# > **À retenir.** Un nom en *-s* (« exports », « outils », « notifications ») est un indice de cohésion logique. Il mérite la
# > question : ces éléments changent-ils ensemble ?
#
# ### Exercice B2 - Le guichet qui fait tout
#
# **Énoncé.** Voici la classe `BoxOffice`. a) À la main, calculez LCOM 1, LCOM 96b et le nombre de groupes. b) Proposez un
# découpage. c) Recalculez pour la classe principale obtenue.
#
# **Rappels.** $\mathrm{LCOM}_1 = \max(0, P - Q)$ ; $\mathrm{LCOM}_{96b}$ est la moyenne, sur les champs, de la part des
# méthodes qui n'utilisent pas le champ. On ignore le constructeur.

# %%
print(c3.BOX_OFFICE)

# %% [markdown]
# **Solution.**
#
# a) Cinq méthodes, donc $5 \times 4 / 2 = 10$ paires. Deux paires partagent un champ : `is_free` avec `sell` (les sièges),
# `sell` avec `refund` (la caisse). Donc $Q = 2$, $P = 8$, et $\mathrm{LCOM}_1 = 6$.
#
# Les sièges et la caisse sont chacun ignorés par 3 méthodes sur 5, l'imprimante et le lecteur de badges par 4 sur 5 :
#
# $$\mathrm{LCOM}_{96b} = \frac{0{,}6 + 0{,}6 + 0{,}8 + 0{,}8}{4} = 0{,}70$$
#
# Trois groupes : la vente (sièges et caisse, reliés par `sell`), l'impression, la porte du personnel.
#
# b) Trois classes, une par groupe.

# %%
parts = {"BoxOffice": c3.BOX_OFFICE, "SeatSales": c3.BOX_OFFICE_AFTER, "TicketPrinter": c3.BOX_OFFICE_AFTER,
         "StaffDoor": c3.BOX_OFFICE_AFTER}
fig, axes = plt.subplots(2, 2, figsize=(11.5, 6), height_ratios=(5, 2.4))
for ax, (name, source) in zip(axes.flat, parts.items()):
    c3.class_panel(ax, source, name)
    uses = c3.method_fields(source, name)
    print(t("c3_x_lcom", name=name, a=c3.lcom1(uses), b=fmt(c3.lcom96b(uses)), c=len(c3.groups(uses))))
fig.tight_layout()
plt.show()

# %% [markdown]
# c) `SeatSales` a 3 méthodes : deux paires sur trois partagent un champ, donc $\mathrm{LCOM}_1 = 0$, et un seul groupe.
#
# **Vérification.** Les nombres imprimés doivent confirmer 6, 0,70 et 3 pour `BoxOffice`, puis 0, 0,33 et 1 pour `SeatSales`.
#
# Faut-il aller plus loin, et séparer les sièges de la caisse ? La méthode `sell` touche les deux : les séparer obligerait à les
# coordonner. C'est le test de Constantine : ici, la coupe ferait mal.
#
# > **À retenir.** Le nombre de groupes donne directement le découpage. LCOM 1 et 96b disent *qu'il y a* un problème, les groupes
# > disent *où couper*.
#
# ### Exercice B3 - Quatre nouveaux modules
#
# **Énoncé.** Calculez à la main $I$, $A$ et $D$ pour ces modules, puis donnez un diagnostic.
#
# | Module | Dépendants $C_a$ | Dépendances $C_e$ | Classes abstraites | Classes concrètes | Changements par trimestre |
# |---|---|---|---|---|---|
# | Contrôle d'accès | 1 | 3 | 1 | 3 | 5 |
# | Taxes | 8 | 0 | 0 | 6 | 9 |
# | Interfaces de salle | 6 | 2 | 6 | 2 | 1 |
# | Pages web | 0 | 9 | 0 | 12 | 30 |
#
# **Rappels.** $I = C_e / (C_a + C_e)$, $A = m_a / (m_a + m_c)$, $D = |A + I - 1|$.

# %%
data = {"access": (1, 3, 1, 3, 5), "tax": (8, 0, 0, 6, 9), "ports": (6, 2, 6, 2, 1), "web": (0, 9, 0, 12, 30)}
fig, ax = plt.subplots(figsize=(8, 6.4))
c3.main_sequence_axes(ax)
beside = {"access": (-0.05, "right"), "tax": (0.05, "left"), "ports": (0.04, "left"), "web": (-0.06, "right")}
for name, (ca, ce, abstract, concrete, changes) in data.items():
    i, a = ce / (ca + ce), abstract / (abstract + concrete)
    ax.scatter(i, a, s=60 + 14 * changes, color=BLUE, zorder=4)
    ax.text(i + beside[name][0], a + 0.05, t(f"c3_x_{name}"), ha=beside[name][1], va="center", fontsize=10)
    distance = metrics.main_sequence_distance(a, i)
    print(t("c3_x_row", name=t(f"c3_x_{name}"), i=fmt(i), a=fmt(a), d=fmt(distance)))
title(ax, t("c3_x_seq_title"), t("c3_x_seq_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# | Module | $I$ | $A$ | $D$ | Diagnostic |
# |---|---|---|---|---|
# | Contrôle d'accès | 0,75 | 0,25 | 0 | sur la droite : ne rien faire |
# | Taxes | 0 | 0 | 1 | zone de douleur, *et* 9 changements par trimestre : **à traiter en premier** |
# | Interfaces de salle | 0,25 | 0,75 | 0 | sur la droite, mais il dépend de deux modules : lesquels ? |
# | Pages web | 1 | 0 | 0 | change trente fois, ne dérange personne : parfait |
#
# Pour Taxes, chaque pays a ses règles et elles changent souvent. Un contrat (« quelle taxe pour ce billet ? ») et une
# réalisation par pays règlent le problème. C'est l'idée du micronoyau, au chapitre 13.
#
# **Vérification.** Trois modules sur quatre ont $D = 0$ avec des positions très différentes. La distance ne récompense pas
# une place, mais un *équilibre*.
#
# > **À retenir.** « Change souvent » et « très utilisé » sont deux qualités, séparément. C'est leur combinaison, sans
# > abstraction, qui fait mal.
#
# ### Exercice B4 - Des billets refusés à l'entrée
#
# **Énoncé.** Chaque code-barres se termine par une clé de contrôle : un chiffre calculé à partir des autres. L'imprimerie la
# calcule, et le portique de la salle la recalcule pour détecter les faux. Un soir, un développeur « corrige » l'imprimerie :
# les poids alternent désormais 3 et 1, au lieu de 1 et 3.
#
# a) Que se passe-t-il à l'entrée ? b) Quelle est la forme de connascence ? c) Comment l'affaiblir, sachant que le portique est
# un autre programme, dans un autre bâtiment ?
#
# **Rappels.** La clé complète la somme pondérée jusqu'à la dizaine suivante.

# %%
def key_printer(digits):
    return -sum(d * (3, 1)[i % 2] for i, d in enumerate(digits)) % 10


def key_gate(digits):
    return -sum(d * (1, 3)[i % 2] for i, d in enumerate(digits)) % 10


def digits_of(number):
    return [int(c) for c in f"{number:06d}"]


for number in (120457, 120458):
    print(t("c3_x_scan", code=number, a=key_printer(digits_of(number)), b=key_gate(digits_of(number))))
refused = sum(key_printer(digits_of(n)) != key_gate(digits_of(n)) for n in range(100_000)) / 100_000
print(t("c3_x_share", share=fmt(refused, 0, pct=True)))

# %% [markdown]
# **Solution.**
#
# a) Quatre billets valables sur cinq sont refusés. Un sur cinq passe *par hasard*, ce qui rend la panne déroutante : « chez
# moi, ça marche ».
#
# b) Une connascence **d'algorithme**, entre deux **services**. C'est la forme statique la plus forte, à la plus grande
# distance.
#
# c) Trois options, sans gagnante absolue :
#
# | Option | Ce que devient le lien | Prix |
# |---|---|---|
# | Bibliothèque partagée | de nom (une fonction) | il faut mettre à jour les deux programmes ; deux versions peuvent coexister |
# | Le portique demande au service Billets | de nom et de type (un contrat) | une panne de réseau bloque l'entrée |
# | Numéro de version dans le code-barres | l'algorithme reste double, mais le désaccord est détecté | un caractère de plus, plusieurs algorithmes à conserver |
#
# Pour une salle qui doit fonctionner hors connexion, la première et la troisième se combinent bien.
#
# **Vérification.** Écrivez un test qui compare les deux fonctions sur mille numéros. Il aurait échoué avant la livraison, à
# condition que quelqu'un sache que *les deux* existent. C'est tout le problème.
#
# > **À retenir.** Une connascence d'algorithme à distance n'apparaît dans aucun graphe d'imports. Elle se trouve en posant la
# > question : « qui d'autre fait ce calcul ? »
#
# ### Exercice B5 - Le serpent qui se mord la queue
#
# **Énoncé.** Commandes prévient Fidélité pour ajouter des points ; Fidélité utilise les Notifications ; Notifications relit la
# commande pour écrire son message. a) Trouvez le cycle par du code. b) Pourquoi est-ce gênant ? c) Cassez-le.
#
# **Rappels.** Un cycle est un ensemble de modules où l'on peut aller de chacun à chacun en suivant les flèches (une
# *composante fortement connexe*).

# %%
for when, sources in (("before", c3.CYCLE), ("after", c3.CYCLE_BROKEN)):
    found = [", ".join(cycle) for cycle in metrics.cycles(metrics.imports_graph(sources))]
    print(t("c3_x_cyc", when=t("c3_" + when), found="; ".join(found) or t("c3_x_cyc_none")))
spots = {"orders": (3.5, 3.9), "loyalty": (1.2, 2.0), "notifications": (3.5, 0.6), "reporting": (5.9, 3.0)}
spots_after = {"loyalty": (2.3, 3.9), "notifications": (6.0, 3.9), "orders": (3.9, 2.2), "reporting": (1.0, 2.2),
               "events": (3.9, 0.6)}
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
c3.small_map(axes[0], c3.CYCLE, spots, t("c3_x_cyc_before"), t("c3_x_cyc_sub"))
c3.small_map(axes[1], c3.CYCLE_BROKEN, spots_after, t("c3_x_cyc_after"), t("c3_x_cyc_sub_after"),
             sides={("loyalty", "events"): ("bottom", "left"), ("notifications", "events"): ("bottom", "right")})
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) Le contrôle trouve un cycle de trois modules : Commandes, Fidélité et Notifications.
#
# b) Aucun des trois ne se comprend, ne se teste ni ne se livre sans les deux autres. En pratique, **un cycle est un seul module
# qui se fait passer pour plusieurs**. Pire, il grandit : tout module branché sur l'un hérite des autres.
#
# c) La flèche la moins justifiée est celle de Commandes vers Fidélité : vendre un billet n'a pas besoin de points. Commandes
# **publie** un événement « commande confirmée », dans un petit module sans dépendance. Fidélité et Notifications s'y abonnent.
#
# **Vérification.** Le contrôle ne trouve plus aucun cycle. Remarquez que l'on n'a pas moins de flèches : il y en avait 5, il y en
# a 7. Elles vont simplement toutes dans le même sens.
#
# **Le prix.** En lisant Commandes, on ne voit plus ce qui se passe après la vente. C'est le compromis des événements, que nous
# retrouverons au chapitre 15.
#
# > **À retenir.** Pour casser un cycle, cherchez la flèche qui surprendrait un expert du métier, et inversez-la à l'aide d'un
# > contrat ou d'un événement.
#
# **Retour aux** cours [1](03_lecture_1_modules_and_cohesion.ipynb) **et** [2](03_lecture_2_coupling_and_connascence.ipynb).
