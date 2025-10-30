# %% [markdown]
# # Chapitre 13 - Exercices
#
# [English version](../../en/13_microkernel/13_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre (reformulées). La partie B propose des exercices originaux
# sur Backbeat : **énoncé, rappels, solution, vérification, à retenir**. Cherchez d'abord seul.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A8 | Questions du livre | vocabulaire, dépendances, quantum, isomorphisme |
# | B1 | Brancher une septième salle | extension sans modification |
# | B2 | Réparer le prix négatif | où placer une garantie ? |
# | B3 | Placer cinq systèmes sur une carte | degré de micronoyau |
# | B4 | Greffon local ou distant ? | budget de temps, disponibilité |
# | B5 | Retrouver le point de bascule | cœur volatil |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch13_microkernel as c13
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, PLUM, RED, INK, INK2, PRIMARY, SECONDARY
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Sous quel autre nom connaît-on ce style ?**
#
# L'architecture à **greffons**, *plug-in architecture*. Le terme « micronoyau » vient des systèmes d'exploitation, où
# il désigne un noyau réduit au minimum, le reste vivant à l'extérieur.
#
# **A2. Quand un greffon peut-il dépendre d'un autre ?**
#
# Le moins souvent possible. C'est acceptable quand trois conditions sont réunies : la dépendance est **déclarée** (le
# registre refuse de brancher B sans A), elle passe par un **contrat** publié par A et non par ses entrailles, et le
# cœur sait **résoudre les versions**. Les grands environnements de développement le font, au prix d'un mécanisme
# complexe. Si deux greffons sont toujours branchés ensemble, il vaut mieux n'en faire qu'un.
#
# **A3. Quels outils aident à gérer des greffons ?**
#
# OSGi et le système de modules Jigsaw en Java, Prism en .NET, les *entry points* en Python. Quand les greffons sont
# des services distants, un annuaire comme Consul ou ZooKeeper joue le rôle de registre. Et pour des greffons
# compilés avec le cœur, une convention de nommage et un simple dictionnaire suffisent.
#
# **A4. Que faire d'un greffon tiers qui ne respecte pas le contrat ?**
#
# Écrire un **adaptateur** : un greffon ordinaire aux yeux du cœur, qui traduit vers l'interface du tiers. Il
# convertit les noms, les unités et les erreurs. On évite surtout deux tentations : tordre le contrat pour ce seul
# tiers, ou ajouter un cas particulier dans le cœur.
#
# **A5. Deux exemples de ce style ?**
#
# Un outil : un environnement de développement dont le cœur n'est qu'un éditeur, tout le reste venant de greffons. Une
# application métier : le traitement de sinistres d'assurance, où chaque juridiction a ses règles. Backbeat et ses
# règles de salle appartiennent à la seconde famille, sans doute la plus fréquente et la moins reconnue.
#
# **A6. Qu'est-ce qui détermine le degré de micronoyau d'un système ?**
#
# La quantité de **fonctions utiles sans aucun greffon**. Moins le cœur en a, plus le système est un micronoyau. La
# **volatilité** du cœur entre aussi en compte : un cœur qui change beaucoup supporte mal d'être entouré d'un contrat
# rigide, et l'on se contentera alors d'une application extensible.
#
# **A7. Pourquoi n'y a-t-il jamais qu'un seul quantum ?**
#
# Parce que toute demande traverse le cœur. Même si les greffons deviennent des services distants, le cœur limite leur
# charge (cours 2, courbe du débit) et sa panne les rend inaccessibles. Ils ne peuvent pas avoir de qualités de
# service vraiment indépendantes.
#
# **A8. Qu'est-ce que l'isomorphisme entre domaine et architecture ?**
#
# Une ressemblance de forme entre le problème et le style. Un métier qui se décrit par « la même procédure partout,
# avec des variantes par pays » a déjà la forme cœur et greffons. À l'inverse, forcer un problème dans un style d'une
# autre forme se paie en contorsions. L'isomorphisme est un **indice** pour choisir, pas une preuve.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Brancher une septième salle
#
# **Énoncé.** Le Phare ouvre dans une tour. Le billet coûte 10 % de plus le deuxième soir et les suivants (on y dort),
# les jeunes paient au plus 15 € par soir, et la tour prélève 2 € par billet. Le code d'accès est `PH` suivi du numéro
# du billet. Écrivez le greffon, branchez-le, vendez un billet jeune à 30 € pour deux soirs.
#
# **Rappels.** Le contrat demande `api`, `quote(request)` et `gate_code(ticket)`. Les prix sont des entiers, en
# centimes. Aucune ligne du cœur ne doit changer.

# %%
class Lighthouse:
    api = "1.0"

    def quote(self, r):
        evening = min(r.price, 1500) if r.youth else r.price
        later = evening * 110 // 100 * (r.nights - 1)
        return c13.Quote((("ticket", evening + later), ("tower", 200)))

    def gate_code(self, ticket):
        return f"PH{ticket}"


kernel = c13.new_kernel()
kernel.registry.register("lighthouse", Lighthouse())
quote, code = kernel.sell(c13.Request("lighthouse", 3000, youth=True, nights=2))
print(t("c13_x_new", total=fmt(quote.total / 100), code=code))
print(c13.contract_report(Lighthouse()))

# %% [markdown]
# **Solution.** Premier soir : 15 €. Deuxième : 15 € × 1,1 = 16,50 €. Tour : 2 €. Total : **33,50 €**.
#
# L'énoncé contenait une ambiguïté : le plafond des jeunes s'applique-t-il avant ou après la hausse de 10 % ? Ici,
# avant. Avec un plafond appliqué après, le total serait de 32 €. C'est à la salle de répondre, et sa réponse
# restera dans *son* greffon.
#
# **Vérification.** Les tests de contrat passent, et le cœur n'a pas été ouvert.
#
# > **À retenir.** Ajouter sans modifier : c'est la promesse du style, et elle est vérifiable. Si l'ajout d'une salle
# > vous oblige à toucher au cœur, notez pourquoi : vous venez de trouver une faiblesse du contrat.
#
# ### Exercice B2 - Réparer le prix négatif
#
# **Énoncé.** Les tests de contrat ont révélé qu'une invitation (prix nul) au balcon du Harbour Hall donne un total
# négatif.
#
# a) Corrigez le greffon.
# b) Un collègue propose plutôt d'écrire `max(0, total)` dans le cœur, « comme ça, c'est réglé pour tout le monde ».
#    Qu'en pensez-vous ?
#
# **Rappels.** Le cœur ne doit rien savoir des règles d'une salle, mais il a le droit d'imposer le contrat.

# %%
class FixedHarbourHall(c13.HarbourHall):
    def quote(self, r):
        price = max(0, r.price + {"front": 600, "balcony": -400}.get(r.zone, 0))
        return c13.Quote((("ticket", price), ("tax", price * 55 // 1000)))


guest = c13.Request("harbour_hall", 0, zone="balcony")
before, after = c13.HarbourHall().quote(guest), FixedHarbourHall().quote(guest)
print(t("c13_x_neg", a=fmt(before.total / 100), b=fmt(after.total / 100)))
print(c13.contract_report(FixedHarbourHall()))

# %% [markdown]
# **Solution.**
#
# a) Le prix est borné à zéro avant le calcul de la taxe.
#
# b) Corriger en silence dans le cœur **cache** le défaut : les lignes (« billet : -4 € ») et le total ne concordent
# plus, et la salle ne saura jamais que sa règle est fausse. En revanche, le cœur peut **refuser** une réponse
# contraire au contrat : une erreur claire, qui nomme le greffon fautif. Bonne répartition : le greffon calcule juste,
# le contrat dit ce qui est acceptable, les tests de contrat le vérifient avant la mise en service, le cœur refuse ce
# qui passe malgré tout.
#
# **Vérification.** Le total passe de -4,22 € à 0 €. Le rapport de contrat est entièrement positif.
#
# > **À retenir.** Un cœur qui répare les erreurs des greffons finit par connaître leurs règles. Un cœur qui les refuse
# > reste stable.
#
# ### Exercice B3 - Placer cinq systèmes sur une carte
#
# **Énoncé.** Placez sur deux axes (*que sait faire le cœur seul ?* et *à quelle fréquence le cœur change-t-il ?*) : un
# analyseur de code, un environnement de développement, un navigateur, les prix par salle de Backbeat, le prototype
# d'une start-up qui cherche encore son métier. Lesquels appellent un micronoyau ?
#
# **Rappels.** Un micronoyau suppose un cœur peu utile seul **et** stable.

# %%
systems = {"linter": (0.07, 0.15, AMBER), "ide": (0.20, 0.32, AMBER), "backbeat": (0.33, 0.22, GREEN),
           "browser": (0.85, 0.45, BLUE), "startup": (0.45, 0.88, RED)}
fig, ax = plt.subplots(figsize=(8.8, 5))
for (x, y, w, h), color, key in (((0, 0, 0.5, 0.6), SECONDARY[100], "pure"), ((0.5, 0, 0.5, 0.6), "#DCE6F1", "ext"),
                                 ((0, 0.6, 1, 0.4), "#F2DAD8", "bad")):
    ax.add_patch(plt.Rectangle((x, y), w, h, fc=color, ec="white", lw=2, zorder=0))
    ax.text(x + 0.015, y + h - 0.02, t(f"c13_x_z_{key}"), va="top", fontsize=10.5, fontweight="bold", color=INK)
for name, (x, y, color) in systems.items():
    ax.scatter(x, y, s=90, color=color, zorder=3)
    ax.text(x + 0.02, y, t(f"c13_x_s_{name}"), va="center", fontsize=9.5, color=INK)
ax.set_xticks([0.03, 0.97], [t("c13_x_none"), t("c13_x_all")])
ax.set_yticks([0.05, 0.95], [t("c13_x_rare"), t("c13_x_often")])
ax.set(xlabel=t("c13_x_map_x"), ylabel=t("c13_x_map_y"), xlim=(0, 1), ylim=(0, 1))
ax.grid(False)
title(ax, t("c13_x_map_title"), t("c13_x_map_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** L'analyseur, l'environnement de développement et Backbeat ont un cœur stable qui ne suffit pas à
# lui seul : micronoyau. Le navigateur est complet sans extension : c'est une application extensible. Le prototype
# change trop vite, quel que soit son contenu : un contrat figerait des idées qui ne sont pas mûres.
#
# **Vérification.** Changez la question : « dans deux ans ? ». Si la start-up trouve son métier et découvre que chaque
# client veut une variante, elle glissera vers la zone ambre. La carte décrit un moment, pas une nature.
#
# > **À retenir.** La bonne question n'est pas « avons-nous des greffons ? » mais « **savons-nous ce qui varie, et ce
# > qui ne varie pas ?** ».
#
# ### Exercice B4 - Greffon local ou distant ?
#
# **Énoncé.** Le plan de salle de l'Aréna est calculé par un gros programme. On hésite : le garder dans le processus,
# ou l'héberger chez son éditeur, à 25 ms de réseau. Le cœur travaille 40 ms. Le budget d'une vente est de 100 ms en
# moyenne. Le cœur est disponible 99,9 % du temps, l'éditeur 99,5 %.
#
# a) Combien d'appels au greffon distant tiennent dans le budget ?
# b) Que devient la disponibilité des ventes à l'Aréna ? Et dans les autres salles ?
# c) Le greffon actuel est appelé quatre fois par vente. Que proposez-vous ?
#
# **Rappels.** Les durées moyennes s'ajoutent. Quand deux éléments sont nécessaires, leurs disponibilités se
# multiplient (si les pannes sont indépendantes).

# %%
for calls in (1, 2, 4):
    ms = c13.CORE_MS + calls * c13.LINKS["over_internet"]
    print(t("c13_x_remote", calls=calls, ms=fmt(ms, 0), a=fmt(0.999 * 0.995, 2, pct=True)))
calls = np.arange(1, 7)
fig, ax = plt.subplots(figsize=(8.6, 4.2))
ax.axhspan(100, 200, color=SECONDARY[100], zorder=0)
for link, color, dy in (("over_internet", PLUM, 0), ("same_cloud", BLUE, 7), ("local", GREEN, -6)):
    ms = [c13.sale_latency(k, link, np.random.default_rng(6)).mean() for k in calls]
    ax.plot(calls, ms, color=color, marker="o")
    ax.annotate(t(f"c13_link_{link}"), (6, ms[-1]), xytext=(8, dy), textcoords="offset points", color=color,
                va="center", fontsize=9.5)
ax.set(xlabel=t("c13_lat_x"), ylabel=t("c13_ms"), ylim=(0, 200), xlim=(0.7, 7.9), xticks=calls)
title(ax, t("c13_x_budget_title"), t("c13_x_budget_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) $40 + 25k \le 100$ donne $k \le 2{,}4$ : **deux** appels au plus.
#
# b) $0{,}999 \times 0{,}995 \approx 99{,}4\ \%$ pour l'Aréna, soit plus de quatre heures d'arrêt par mois au lieu
# de quarante-trois minutes. Les autres salles restent à 99,9 % : leur greffon est local. C'est un vrai
# avantage du découpage par salle : la fragilité est confinée.
#
# c) Regrouper les quatre questions en **un seul appel** (65 ms en moyenne). Puis prévoir une réponse de secours quand
# l'éditeur ne répond pas : dernier plan connu, ou vente en placement libre.
#
# **Vérification.** Les moyennes simulées suivent la droite $40 + 25k$. Rappelez-vous toutefois le cours : le 95e
# centile est bien plus haut que la moyenne. Un budget moyen respecté laisse des clients attendre bien plus.
#
# > **À retenir.** Déporter un greffon échange du confort de déploiement contre du temps et de la disponibilité. Le
# > premier remède n'est pas un réseau plus rapide, c'est un **contrat moins bavard**.
#
# ### Exercice B5 - Retrouver le point de bascule
#
# **Énoncé.** Le cours affirme qu'avec 30 salles, le micronoyau cesse d'être rentable quand 49 % des changements touchent
# le cœur. Retrouvez ce chiffre par le calcul. Que devient-il avec 6 salles ? Avec un nombre immense de salles ? Et si
# le contrat ne changeait jamais ?
#
# **Rappels.** Écrire : 1 jour. Tester une salle : $T = 0{,}25$. Adapter un greffon : $A = 0{,}5$. Une part $c = 0{,}5$
# des changements du cœur modifie le contrat. $n$ salles, $p$ la part des changements qui touchent le cœur.

# %%
venues = np.arange(2, 151)
fig, ax = plt.subplots(figsize=(8.4, 3.9))
ax.plot(venues, [c13.tipping_core_part(n) for n in venues], color=GREEN)
ax.axhline(0.5, color=INK2, ls="--", lw=1)
for n in (6, 30, 150):
    ax.scatter(n, c13.tipping_core_part(n), color=PRIMARY[700], zorder=3, s=45)
    ax.annotate(fmt(c13.tipping_core_part(n), 1, pct=True), (n, c13.tipping_core_part(n)), xytext=(6, -16),
                textcoords="offset points", ha="left" if n < 150 else "center", fontsize=9.5)
ax.yaxis.set_major_formatter(lambda x, _: fmt(x, 0, pct=True))
ax.set(xlabel=t("c13_cc_x"), ylabel=t("c13_vol_x"), ylim=(0.3, 0.54), xlim=(0, 156))
title(ax, t("c13_x_tip_title"), t("c13_x_tip_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** La fonction unique coûte $1 + Tn$. Le micronoyau coûte en moyenne
# $1 + (1-p)\,T + p\,(Tn + cAn)$. L'égalité donne
#
# $$p^* = \frac{T(n-1)}{T(n-1) + cAn}.$$
#
# Avec $n = 30$ : $7{,}25 / (7{,}25 + 7{,}5) \approx 49\ \%$. Avec $n = 6$ : $1{,}25 / 2{,}75 \approx 45{,}5\ \%$. Quand $n$
# grandit, $p^*$ tend vers $T / (T + cA) = 50\ \%$. Et si $c = 0$, alors $p^* = 100\ \%$ : le micronoyau ne perd
# **jamais**.
#
# **Vérification.** La courbe retrouve ces valeurs, et la simulation du cours croise au même endroit.
#
# > **À retenir.** Ce n'est pas le nombre de salles qui fragilise le style, c'est l'**instabilité du contrat**. L'effort
# > se place donc là : un contrat petit, réfléchi, qui évolue par ajouts plutôt que par ruptures.
#
# **Retour aux cours :** [1](13_lecture_1_core_and_plugins.ipynb), [2](13_lecture_2_living_with_plugins.ipynb).
