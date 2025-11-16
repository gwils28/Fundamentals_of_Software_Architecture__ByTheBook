# %% [markdown]
# # Chapitre 14 - Exercices
#
# [English version](../../en/14_service_based/14_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre (reformulées). La partie B propose des exercices originaux :
# **énoncé, rappels, solution, vérification, à retenir**. Cherchez d'abord seul.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A8 | Questions du livre | domaines, risques, topologies, quanta |
# | B1 | Compter les quanta de quatre variantes | couplage synchrone |
# | B2 | Affiner le découpage du schéma | bibliothèques d'entités |
# | B3 | Échanger deux sièges sans rien perdre | transaction ACID |
# | B4 | Comparer trois disponibilités à la main | base partagée ou non |
# | B5 | Kata : « Le Bec et l'Anche » | conception complète |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import sqlite3
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch14_service_based as c14
from archkit.sim import availability_series, downtime_minutes
from archkit.plotting import set_style, title, GREEN, AMBER, INK2
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Pourquoi parle-t-on de services « de domaine » ?**
#
# Parce que chaque service couvre un domaine du métier, ou une grande part de celui-ci (vendre, placer, reverser), et
# non une couche technique. Il est donc à gros grain, et une demande du métier tombe en général dans un seul service.
#
# **A2. Citez deux risques courants de ce style.**
#
# Des services qui **s'appellent trop** entre eux, signe de frontières mal placées ou d'un style mal choisi. Et **trop
# de services** autour d'une même base : au-delà d'une douzaine, les connexions, les tests, les déploiements et les
# changements de schéma deviennent pénibles. On peut ajouter un troisième : la bibliothèque d'entités unique, qui
# oblige à tout redéployer.
#
# **A3. Quelles topologies de base de données peut-on utiliser ?**
#
# Les trois : une base **partagée** par tous (la plus fréquente), des bases **par groupe de domaines**, ou une base
# **dédiée** à chaque service. Peu de styles distribués acceptent aussi bien la première.
#
# **A4. Comment maîtriser les changements de la base partagée ?**
#
# Découper le schéma en parties logiques, associer à chacune sa bibliothèque d'entités, verrouiller la partie commune
# et confier ses changements à une équipe précise. Procéder par ajouts, puis migrer, puis supprimer. Et versionner les
# bibliothèques, pour que chaque service avance à son rythme.
#
# **A5. Un service de domaine a-t-il besoin d'un conteneur ?**
#
# Non. Il se déploie comme toute application : sur un serveur, dans une machine virtuelle ou dans un conteneur. Le
# conteneur devient confortable quand le nombre d'instances varie, mais ce n'est pas une condition du style.
#
# **A6. Quelles caractéristiques ce style soutient-il bien ?**
#
# Maintenabilité, testabilité, déployabilité et évolutivité, chacune notée 4 : un domaine se modifie, se teste et se
# livre seul. S'y ajoutent une bonne isolation des pannes entre services, une simplicité et un coût modérés **pour un
# style distribué**, et une qualité rare dans cette famille : les transactions ACID.
#
# **A7. Pourquoi l'élasticité est-elle modeste ?**
#
# Parce que l'on copie de gros morceaux. Une instance de plus embarque des modules qui n'en avaient pas besoin, prend
# plus de mémoire et démarre plus lentement. Face à une hausse soudaine, l'aide arrive tard. La base partagée ajoute
# une limite : la multiplier est bien plus difficile que multiplier les services.
#
# **A8. Comment augmenter le nombre de quanta ?**
#
# Séparer **à la fois** la base et l'interface pour un groupe de services, et remplacer les appels synchrones entre les
# groupes par des messages ou des copies. Séparer les seuls services ne suffit pas : ils restent liés par ce qu'ils
# partagent. L'exercice B1 le montre.

# %% [markdown]
# ## Partie B - Exercices
#
# ### Exercice B1 - Compter les quanta de quatre variantes
#
# **Énoncé.** Combien de quanta comptent ces quatre variantes de Backbeat ?
#
# 1. Cinq services, une base, une interface.
# 2. Cinq services, une base, trois interfaces.
# 3. Finance reçoit sa propre base et sa propre interface.
# 4. Comme la 3, et Billets aussi ; mais Ventes appelle Billets de façon synchrone.
#
# Que faut-il changer dans la variante 4 pour en obtenir un de plus ?
#
# **Rappels.** Deux services appartiennent au même quantum s'ils sont liés par quelque chose qu'ils partagent (base,
# interface) ou par un appel synchrone. Sur un graphe, on compte les **groupes reliés**.

# %%
base = {s: ["db", "ui"] for s in c14.SERVICES}
v2 = {**base, "access": ["db", "ui_gates"], "finance": ["db", "ui_office"]}
v3 = {**base, "finance": ["db_finance", "ui_office"]}
v4 = {**v3, "access": ["db_access", "ui_gates"], "sales": ["db", "ui", "access"]}
for name, (needs, soft) in {"1": (base, ()), "2": (v2, ()), "3": (v3, ()), "4": (v4, ()),
                            "5": (v4, (("sales", "access"),))}.items():
    groups = c14.quanta(needs, soft)
    text = "  |  ".join(" + ".join(t(f"c14_s_{s}") for s in g) for g in groups)
    print(t("c14_x_quanta", v=name, n=len(groups), groups=text))

# %% [markdown]
# **Solution.** Un, un, deux, deux.
#
# - Variante 2 : trois interfaces, mais une seule base. Elle relie tout le monde : toujours **un** quantum.
# - Variante 4 : Billets a tout ce qu'il faut pour être indépendant, sauf que Ventes l'attend à chaque achat. Tant que
#   l'appel est synchrone, leurs sorts sont liés.
#
# Pour gagner un quantum (variante 5), Ventes dépose un **message** au lieu d'appeler : Billets peut être lent ou arrêté
# sans gêner la vente. Ce sera l'objet du chapitre 15.
#
# **Vérification.** Le programme cherche les groupes reliés dans le graphe et trouve les mêmes nombres.
#
# > **À retenir.** On ne compte pas les services pour compter les quanta. On cherche ce qui les **relie** : une base, une
# > interface, un appel où l'un attend l'autre.
#
# ### Exercice B2 - Affiner le découpage du schéma
#
# **Énoncé.** Aujourd'hui, un changement de schéma redéploie 2,4 services en moyenne. La partie « ventes » reçoit 25 %
# des changements et sert à trois services : Ventes, Billets et Finance. En regardant de près, 15 points concernent les
# commandes (utiles aux trois) et 10 points les paiements (utiles à Ventes et Finance seulement).
#
# a) Quel est le gain si l'on sépare ces deux parties ?
# b) Et si, en plus, l'on vidait la partie « commun » en rendant ses tables à leur domaine (ses 5 points vont à
#    « catalogue ») ?
# c) Faut-il continuer jusqu'à une bibliothèque par table ?
#
# **Rappels.** Le nombre moyen de redéploiements est la somme, sur les parties, de la fréquence de changement multipliée
# par le nombre de services qui utilisent la partie.

# %%
def expected(uses, frequency):
    return {p: f * len(c14.redeployed(p, uses)) for p, f in frequency.items()}


finer = {p: f for p, f in c14.CHANGES.items() if p != "orders"} | {"orders": 0.15, "payments": 0.10}
uses = {s: parts | ({"payments"} if s in ("sales", "finance") else set()) for s, parts in c14.USES.items()}
emptied = {**finer, "common": 0.0, "catalogue": 0.35}
cases = {"now": expected(c14.USES, c14.CHANGES), "finer": expected(uses, finer),
         "nocommon": expected(uses, emptied)}
for name, parts in cases.items():
    print(t("c14_x_gain", name=t(f"c14_x_{name}"), n=fmt(sum(parts.values()), 2)))
order = ["common", "catalogue", "seats", "orders", "payments", "tickets", "finance"]
fig, ax = plt.subplots(figsize=(9, 4.1))
for k, (name, color) in enumerate((("now", AMBER), ("nocommon", GREEN))):
    values = [cases[name].get(p, 0) for p in order]
    bars = ax.bar(np.arange(7) + 0.4 * k - 0.2, values, width=0.37, color=color,
                  label=t("c14_x_after") if k else t("c14_x_before"))
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.015, fmt(b.get_height(), 2), ha="center",
                fontsize=8.5, color=INK2)
ax.set_xticks(range(7), [t(f"c14_part_{p}") for p in order])
ax.set(ylabel=t("c14_x_part_y"), ylim=(0, 1.2))
ax.legend()
ax.grid(axis="x", visible=False)
title(ax, t("c14_x_part_title"), t("c14_x_part_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) Avant : $0{,}25 \times 3 = 0{,}75$. Après : $0{,}15 \times 3 + 0{,}10 \times 2 = 0{,}65$. La moyenne passe de 2,40
# à **2,30**. Un petit gain.
#
# b) Le commun coûtait $0{,}05 \times 5 = 0{,}25$ ; ses 5 points coûtent maintenant $0{,}05 \times 3 = 0{,}15$. La
# moyenne descend à **2,20**.
#
# c) Non. Le vrai coût restant est « catalogue » : il change souvent et sert à trois services. Le découper plus finement
# n'y changera rien si chacun a besoin de tout. Il vaut mieux se demander **pourquoi** Ventes et Placement lisent autant
# le catalogue. Et des dizaines de bibliothèques ont leur propre coût de gestion.
#
# **Vérification.** Le programme retrouve 2,40, puis 2,30, puis 2,20. À gauche de chaque paire, l'état initial ; à
# droite, l'état final.
#
# > **À retenir.** Découper le schéma suit une courbe de rendement décroissant. Commencez par les parties qui sont à la
# > fois **souvent modifiées** et **largement partagées**.
#
# ### Exercice B3 - Échanger deux sièges sans rien perdre
#
# **Énoncé.** Ana (siège 7) et Bo (siège 21) veulent échanger leurs places. L'échange est refusé si l'un des deux billets
# a déjà été scanné à l'entrée. Écrivez l'opération pour que, dans tous les cas, personne ne se retrouve avec deux
# sièges ou sans siège.
#
# **Rappels.** En Python, `with db:` valide la transaction à la sortie du bloc, ou l'annule si une exception survient.

# %%
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE seats (id INTEGER PRIMARY KEY, holder TEXT, scanned INTEGER)")
db.executemany("INSERT INTO seats VALUES (?, ?, 0)", [(7, "Ana"), (21, "Bo")])
db.commit()


def give(seat, holder):
    done = db.execute("UPDATE seats SET holder = ? WHERE id = ? AND scanned = 0", (holder, seat)).rowcount
    if not done:
        raise ValueError(f"seat {seat} already scanned")


def swap(a, b):
    with db:
        who = dict(db.execute("SELECT id, holder FROM seats"))
        give(a, who[b])
        give(b, who[a])


for scanned in (None, 21):
    if scanned:
        db.execute("UPDATE seats SET scanned = 1 WHERE id = ?", (scanned,))
        db.commit()
    try:
        swap(7, 21)
        print(t("c14_x_swap_ok"))
    except ValueError as error:
        print(t("c14_x_swap_ko", why=error))
    for person in ("Ana", "Bo"):
        print("   ", t("c14_x_state", who=person,
                       seats=[r[0] for r in db.execute("SELECT id FROM seats WHERE holder = ?", (person,))]))

# %% [markdown]
# **Solution.** Le premier échange réussit : Ana passe au 21, Bo au 7. Puis le siège 21 est scanné. Au second essai, la
# première écriture (donner le 7 à Ana) a bien lieu, la seconde échoue, et la transaction **annule la première**. Chacun
# garde exactement un siège.
#
# Remarquez que la condition « pas encore scanné » est écrite *dans* la mise à jour. La vérifier avant, par une lecture
# séparée, laisserait une fenêtre pendant laquelle le billet pourrait être scanné.
#
# **Vérification.** Retirez `with db:` et validez après chaque `give` : au second essai, Ana détient les sièges 7 et 21,
# et Bo aucun.
#
# > **À retenir.** Une transaction protège une règle qui porte sur **plusieurs lignes** (« un siège par personne »). Si
# > ces lignes vivaient dans deux services, cette règle deviendrait un vrai projet.
#
# ### Exercice B4 - Comparer trois disponibilités à la main
#
# **Énoncé.** Chaque service est disponible 99,9 % du temps, chaque base 99,95 %. Un achat a besoin de Ventes et de
# Billets. Calculez la disponibilité de l'achat dans trois cas :
#
# 1. base partagée, Ventes appelle Billets ;
# 2. une base par service : Ventes appelle Catalogue, Placement et Billets, chacun avec sa base ;
# 3. comme le 2, mais Ventes garde des copies locales et prévient les autres par messages.
#
# **Rappels.** Quand tout est nécessaire, les disponibilités se multiplient (pannes supposées indépendantes). Une année
# compte 8 760 heures.

# %%
service, database = 0.999, 0.9995
for name, elements in (("shared", [service] * 2 + [database]), ("own", [service] * 4 + [database] * 4),
                       ("fallback", [service, database])):
    a = availability_series(elements)
    print(t("c14_x_av", name=t(f"c14_x_v_{name}"), a=fmt(a, 2, pct=True), h=fmt(downtime_minutes(a) / 60, 0)))

# %% [markdown]
# **Solution.** $0{,}999^2 \times 0{,}9995 \approx 99{,}75\ \%$ ; $0{,}999^4 \times 0{,}9995^4 \approx 99{,}40\ \%$ ;
# $0{,}999 \times 0{,}9995 \approx 99{,}85\ \%$.
#
# Surprise : donner une base à chaque service **réduit** la disponibilité de l'achat (cas 2), car il dépend désormais de
# huit éléments. L'isolation ne paie que si l'on supprime aussi les appels synchrones (cas 3), au prix de copies
# légèrement en retard.
#
# **Vérification.** En première approximation, on additionne les indisponibilités : cas 1, $0{,}1 + 0{,}1 + 0{,}05 =
# 0{,}25\ \%$. C'est bien le résultat.
#
# > **À retenir.** Séparer les données sans changer la communication dégrade la situation. Une base par service et des
# > échanges asynchrones vont ensemble.
#
# ### Exercice B5 - Kata : « Le Bec et l'Anche »
#
# **Énoncé.** *Le Bec et l'Anche* loue et répare des instruments à vent, dans six boutiques. Les clients réservent en
# ligne ou au comptoir. Une location bloque un instrument, encaisse une caution et la première mensualité. Les
# réparations durent plusieurs semaines ; l'atelier suit ses propres étapes. La facturation part chaque mois. En
# septembre, à la rentrée des conservatoires, le trafic du site est multiplié par dix pendant deux semaines. Six
# développeurs. Proposez une architecture : services, interfaces, bases, quanta. Quel est le point le plus discutable ?
#
# **Rappels.** Chercher d'abord ce qui doit être **dans la même transaction**, puis ce qui a **des besoins différents**
# (charge, horaires, public).

# %%
c14.fig_kata()

# %% [markdown]
# **Une solution.**
#
# - **Transaction.** Louer = bloquer l'instrument + créer le contrat + encaisser. Locations écrit donc dans le stock, au
#   sein d'une base commune à la boutique.
# - **Besoins différents.** Le site subit le pic de septembre ; l'atelier et la facturation, non. D'où deux quanta, chacun
#   avec sa base et ses interfaces. On ne copie que Stock et Locations pendant deux semaines.
# - **Le lien.** Un instrument part à l'atelier ou en revient : un message ou une copie régulière suffit, car personne
#   n'attend la réponse à la seconde.
# - **La taille.** Cinq services pour six développeurs, c'est déjà beaucoup.
#
# **Le point discutable.** Avec six personnes, un **monolithe modulaire** ferait peut-être l'affaire : un trafic décuplé
# deux semaines par an se règle avec quelques copies de plus. L'argument décisif serait la liberté de livrer l'atelier
# sans toucher au site. Si personne ne la réclame, commencez plus simple.
#
# **Vérification.** Relisez votre proposition avec trois questions. Quelle action a besoin de deux services à la fois ?
# Quel service change en même temps qu'un autre ? Que se passe-t-il un samedi si la base de l'atelier s'arrête ?
#
# > **À retenir.** Un kata n'a pas de réponse unique. Une bonne réponse dit ses raisons, son point faible, et ce qui
# > ferait changer d'avis.
#
# **Retour aux cours :** [1](14_lecture_1_domain_services.ipynb), [2](14_lecture_2_data_failures_evolution.ipynb).
