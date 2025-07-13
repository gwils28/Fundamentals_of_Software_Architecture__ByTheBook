# %% [markdown]
# # Chapitre 3 - Cours 2 : couplage, séquence principale et connascence
#
# [English version](../../en/03_modularity/03_lecture_2_coupling_and_connascence.ipynb)
#
# La cohésion regarde *à l'intérieur* d'un module. Le **couplage** regarde *entre* les modules. On ne cherche pas à le
# supprimer : un système sans couplage est un ensemble de programmes qui s'ignorent. On cherche à savoir où il se trouve,
# s'il est du bon type, et s'il pointe dans la bonne direction.
#
# Plan :
# 1. Lire les dépendances dans le code
# 2. Couplage entrant et couplage sortant
# 3. Abstraction, instabilité et séquence principale
# 4. Corriger : placer un contrat
# 5. La connascence : un vocabulaire plus fin
# 6. La forme la plus traître : le temps
# 7. Force, distance, degré : quand s'inquiéter
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 3. Les textes, figures,
# code et données de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch03_modularity as c3
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, PLUM, INK2, NEUTRAL, RED
set_style()

# %% [markdown]
# ## 1. Lire les dépendances dans le code
#
# Voici un vrai petit programme : une version minuscule de Backbeat, en onze modules Python. Il fonctionne (les tests du
# dépôt l'exécutent et achètent un billet). Regardons le module Commandes.

# %%
print(c3.SOURCES["orders"])

# %% [markdown]
# Cinq lignes `import` : cinq dépendances. Un programme de quelques lignes peut les lire dans tous les modules et en tirer
# une carte. C'est une bonne habitude en arrivant sur un projet : **le code ne ment pas, le schéma du wiki parfois**.

# %%
fig, ax = plt.subplots(figsize=(11.5, 6.4))
c3.import_map(ax, c3.SOURCES, t("c3_imp_title"), t("c3_imp_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le plus gros disque est celui des *Outils communs* : cinq modules sur dix les utilisent. *Commandes* est au
# centre du graphe : il dépend de cinq modules, et trois dépendent de lui. *Rapports* est tout en haut : il utilise les
# autres, et personne ne l'utilise.
#
# ## 2. Couplage entrant et couplage sortant
#
# Ces deux nombres ont un nom, hérité des travaux de Yourdon et Constantine :
#
# - le **couplage entrant** ou **afférent** ($C_a$) : combien de modules dépendent de moi. *Combien de personnes vais-je
#   déranger si je change ?*
# - le **couplage sortant** ou **efférent** ($C_e$) : de combien de modules je dépends. *Combien de personnes peuvent me
#   déranger en changeant ?*
#
# > **Pour s'en souvenir.** *Efférent* commence comme *exit*, la sortie.
#
# On en tire l'**instabilité** :
#
# $$I = \frac{C_e}{C_a + C_e}$$
#
# Elle vaut 0 quand tout le monde dépend de moi et que je ne dépends de personne, et 1 dans le cas inverse. Le mot est un
# faux ami : instable ne veut pas dire « buggé », mais **facile à faire bouger**. Un module instable peut changer sans
# gêner personne, et il subit les changements des autres.

# %%
table = c3.module_table(c3.SOURCES)
names = sorted(table, key=lambda n: (table[n]["i"], -table[n]["ca"]), reverse=True)
fig, ax = plt.subplots(figsize=(10, 5))
ax.barh(range(len(names)), [-table[n]["ca"] for n in names], color=GREEN, label=t("c3_but_in"))
ax.barh(range(len(names)), [table[n]["ce"] for n in names], color=AMBER, label=t("c3_but_out"))
for y, n in enumerate(names):
    ax.text(6.0, y, "I = " + fmt(table[n]["i"], 2), va="center", fontsize=9.5, color=INK2, family="monospace")
ax.plot([0, 0], [-0.5, len(names) - 0.5], color=INK2, lw=1)
ax.set_yticks(range(len(names)), [c3.module_name(n) for n in names])
ax.set_xticks(range(-5, 6), [abs(v) for v in range(-5, 6)])
ax.set_xlim(-5.6, 7.4)
ax.set_ylim(-0.6, len(names) + 0.5)
ax.grid(axis="y", visible=False)
ax.legend(loc="upper center", ncols=2)
title(ax, t("c3_but_title"), t("c3_but_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** De haut en bas, on passe des modules que l'on ne peut presque plus déplacer (à gauche, en vert : beaucoup
# de dépendants) à ceux qui peuvent bouger librement.
#
# Aucune valeur de $I$ n'est bonne ou mauvaise en soi : il *faut* des modules stables, sur lesquels on s'appuie, et des
# modules instables, où l'on innove. Ce qui doit alerter, c'est une **flèche dans le mauvais sens** : un module stable qui
# dépend d'un module instable se fait bousculer sans cesse.
#
# ## 3. Abstraction, instabilité et séquence principale
#
# Un module très utilisé est difficile à changer. Comment le faire évoluer quand même ? En le rendant **abstrait** : les
# autres dépendent d'une promesse (« on peut encaisser un montant »), pas de sa réalisation (« par telle banque »).
# Robert C. Martin mesure l'**abstraction** par la part des classes abstraites parmi toutes les classes :
#
# $$A = \frac{m_a}{m_a + m_c}$$
#
# où $m_a$ compte les classes abstraites et interfaces, et $m_c$ les classes concrètes. D'où l'idéal : **plus un module est
# stable, plus il devrait être abstrait**, soit $A + I = 1$. Cette droite est la **séquence principale**, et l'on mesure la
# distance qui en sépare un module :
#
# $$D = |A + I - 1|$$
#
# Deux coins sont à éviter :
#
# - la **zone de douleur** ($A = 0$, $I = 0$) : du concret dont tout le monde dépend. Chaque changement fait mal ;
# - la **zone d'inutilité** ($A = 1$, $I = 1$) : des abstractions que personne n'utilise.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 6.2), width_ratios=(1.25, 1))
c3.main_sequence_axes(axes[0])
c3.main_sequence_points(axes[0], table, c3.CHANGES)
title(axes[0], t("c3_seq_title"), t("c3_seq_sub"))
urgency = {n: table[n]["d"] * c3.CHANGES[n] for n in table}
order = sorted(urgency, key=urgency.get)
axes[1].barh(range(len(order)), [urgency[n] for n in order], color=[RED if n == order[-1] else NEUTRAL[400] for n in order])
for y, n in enumerate(order):
    axes[1].text(urgency[n] + 0.15, y, fmt(urgency[n], 1), va="center", fontsize=9, color=INK2)
axes[1].set_yticks(range(len(order)), [c3.module_name(n) for n in order])
axes[1].set_xlim(0, 10.5)
axes[1].set_xlabel(t("c3_prio_x"))
axes[1].grid(axis="y", visible=False)
title(axes[1], t("c3_prio_title"), t("c3_prio_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture, à gauche.** Un disque regroupe les modules qui ont la même position ; sa taille indique combien de fois ils
# changent.
#
# - *Outils communs* et *Notifications* sont en pleine zone de douleur ($D = 1$).
# - *Fidélité* est dans la zone d'inutilité : trois classes abstraites, écrites « au cas où », et aucune réalisation.
# - *Rapports* est parfaitement placé : concret, et personne n'en dépend.
#
# **Lecture, à droite.** Faut-il réécrire les Outils communs, dont la distance est maximale ? Ils ne changent qu'une fois par
# trimestre : la douleur est théorique. En croisant la distance avec la fréquence des changements, un autre coupable
# apparaît : **Paiements**, avec 14 changements par trimestre et deux modules qui en dépendent directement.
#
# > **La limite principale.** La distance ne connaît que la structure. Les fonctions mathématiques d'un langage sont
# > concrètes, utilisées partout, et ne font souffrir personne. *Une dépendance ne coûte que si elle bouge.* Croiser avec
# > l'historique des changements n'est pas dans la formule d'origine ; c'est une façon simple de la rendre utile. Autre
# > limite, sur un module de deux classes, $A$ saute de 0 à 0,5 : la mesure n'a de sens qu'avec un peu de volume.
#
# ## 4. Corriger : placer un contrat
#
# Backbeat change souvent de prestataire bancaire. Or Commandes et Reversements importent directement `BankPayments`. La
# correction consiste à extraire un **contrat** : une classe abstraite qui dit *quoi*, sans dire *comment*.

# %%
print(c3.AFTER["contracts"])
after = c3.SOURCES | c3.AFTER
fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
c3.import_map(axes[0], c3.SOURCES, t("c3_ref_before"), t("c3_ref_sub"),
              highlight={("orders", "payments"), ("settlement", "payments")})
c3.import_map(axes[1], after, t("c3_ref_after"), t("c3_ref_sub"),
              highlight={("orders", "contracts"), ("settlement", "contracts"), ("payments", "contracts")})
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, deux flèches rouges *arrivent* sur Paiements. À droite, plus aucune : Paiements est devenu un simple
# exécutant du contrat, et la flèche s'est **inversée**. C'est le principe d'inversion des dépendances. Voyons le
# déplacement sur la séquence principale.

# %%
table_after = c3.module_table(after)
fig, ax = plt.subplots(figsize=(8, 6.4))
c3.main_sequence_axes(ax)
c3.main_sequence_points(ax, table, c3.CHANGES, only={"payments"}, color=RED)
c3.main_sequence_points(ax, table_after, c3.CHANGES, only={"payments", "contracts"}, color=BLUE)
ax.annotate("", (0.95, 0), (0.38, 0), arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=2, connectionstyle="arc3,rad=0.12"))
title(ax, t("c3_ref_move_title"), t("c3_ref_move_sub"))
fig.tight_layout()
plt.show()
for name in ("payments", "contracts"):
    old = fmt(table[name]["d"], 2) if name in table else "-"
    print(t("c3_ref_print", name=c3.module_name(name), old=old, new=fmt(table_after[name]["d"], 2)))

# %% [markdown]
# **Lecture.** Paiements passe de $D = 0{,}67$ à 0 : plus personne ne l'importe, il peut changer quatorze fois par trimestre
# sans déranger. Le contrat est stable *et* abstrait : lui aussi est sur la droite.
#
# **Le prix.** Un fichier de plus, une indirection de plus pour qui lit le code, et un endroit supplémentaire (le démarrage du
# programme) où l'on choisit la vraie banque. Pour les Notifications, qui changent peu et n'ont qu'un utilisateur, ce prix ne
# se justifie pas. *On place un contrat là où cela bouge, pas partout.* Sinon, on fabrique le module Fidélité.
#
# ## 5. La connascence : un vocabulaire plus fin
#
# Les flèches disent *que* deux modules sont liés, pas *comment*. Or tous les liens ne se valent pas. Meilir Page-Jones a
# proposé un mot : deux morceaux de code sont **connascents** (« nés ensemble ») si changer l'un oblige à changer l'autre
# pour que le système reste correct. Il en distingue neuf formes :
#
# - cinq **statiques** : on les voit en lisant le code ;
# - quatre **dynamiques** : on ne les découvre qu'à l'exécution.

# %%
c3.connascence_ladder()

# %% [markdown]
# **Lecture.** Plus on monte, plus il est difficile de voir le lien et de s'en défaire. En bas, l'éditeur de code renomme une
# méthode partout en une seconde. En haut, il faut comprendre tout le système.
#
# Voyons trois cas, avec du code.
#
# **De position vers nom.** Les deux arguments sont des textes : rien n'empêche de les inverser.

# %%
def hold(seat, customer):
    return t("c3_hold_ok", seat=seat, customer=customer)


def hold_named(*, seat, customer):          # after: the names are mandatory
    return t("c3_hold_ok", seat=seat, customer=customer)


print(hold("Ella", "B12"))                  # wrong order, no error at all
print(hold_named(customer="Ella", seat="B12"))
try:
    hold_named("Ella", "B12")
except TypeError as error:
    print(t("c3_hold_error", error=error))

# %% [markdown]
# La première ligne est fausse **et silencieuse** : le siège « Ella » est bloqué pour « B12 ». Après correction, l'erreur est
# impossible, ou immédiate.
#
# **De sens vers nom.** Cinq modules de Backbeat savent que le statut 3 veut dire « remboursé ». Personne ne l'a écrit. Un
# petit contrôle lit le code et cherche les valeurs comparées dans plusieurs modules.

# %%
for when, sources in (("before", c3.STATUS_BEFORE), ("after", c3.STATUS_AFTER)):
    found = "; ".join(f"{v} -> {', '.join(m)}" for v, m in c3.shared_literals(sources).items())
    print(t("c3_literals", when=t("c3_" + when), found=found or t("c3_none")))
print("\n" + c3.STATUS_BEFORE["payments"] + "\n" + c3.STATUS_AFTER["payments"])
c3.agreement_figure()

# %% [markdown]
# **Lecture.** Avant, chaque paire de modules doit rester d'accord sur le sens de 3 : dix liens invisibles, qu'aucun `import`
# ne signale. Après, chacun ne dépend que d'un nom. On n'a pas supprimé le couplage : on l'a rendu **visible et unique**.
#
# **D'exécution.** Il faut encaisser *avant* d'imprimer. Tant que l'ordre n'est qu'une consigne, il sera oublié un jour.

# %%
class LoosePurchase:                        # before: the order of the calls is only a convention
    paid = 0

    def charge(self, amount):
        self.paid = amount

    def print_ticket(self):
        return t("c3_free_ticket", ticket="B12", paid=self.paid)


def print_ticket(receipt):                  # after: no receipt, no ticket
    return t("c3_free_ticket", ticket=receipt["seat"], paid=receipt["amount"])


def charge(seat, amount):
    return {"seat": seat, "amount": amount}


print(LoosePurchase().print_ticket())       # charge() was forgotten: a free ticket
print(print_ticket(charge("B12", 25)))

# %% [markdown]
# Après, `print_ticket` **réclame le reçu** que seul `charge` produit. L'ordre n'est plus une consigne : il découle des
# données. La connascence d'exécution est devenue une connascence de type, que des outils savent vérifier.
#
# ## 6. La forme la plus traître : le temps
#
# Deux personnes achètent le même siège à la même seconde. Le code de chacune est correct : vérifier que le siège est libre,
# puis le réserver.

# %%
s = Sequence([t("c3_race_ella"), t("c3_race_seat"), t("c3_race_max")], title=t("c3_race_title"),
             subtitle=t("c3_race_sub"), kinds=["primary", "neutral", "blue"], width=10.5)
s.call(0, 1, t("c3_race_ask")).reply(1, 0, t("c3_race_yes"))
s.call(2, 1, t("c3_race_ask")).reply(1, 2, t("c3_race_yes"))
s.gap(t("c3_race_gap"))
s.call(0, 1, t("c3_race_book")).call(2, 1, t("c3_race_book"))
s.fail(1, t("c3_race_twice"))
s.show()

# %% [markdown]
# C'est la connascence **de temps** : le résultat dépend de *quand* chacun s'exécute. Aucune relecture ne la montre, et aucun
# test simple ne la déclenche. Mesurons-la : 300 sièges, des acheteurs qui préfèrent les premiers rangs, et un délai entre
# la vérification et la réservation.

# %%
gaps = np.array([0, 0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0])
fig, ax = plt.subplots(figsize=(9.5, 4.4))
for rate, color in ((20, RED), (5, PLUM), (1, BLUE)):
    mean = [np.mean([c3.double_sales(g, rate, np.random.default_rng(s)) for s in range(40)]) for g in gaps]
    ax.plot(gaps, mean, color=color, marker="o", label=t("c3_dbl_rate", r=rate))
    print(t("c3_dbl_print", r=rate, n=fmt(mean[3], 1)))
atomic = [np.mean([c3.double_sales(g, 20, np.random.default_rng(s), atomic=True) for s in range(40)]) for g in gaps]
ax.plot(gaps, atomic, color=GREEN, lw=3, label=t("c3_dbl_atomic"))
ax.set_xlabel(t("c3_dbl_x"))
ax.set_ylabel(t("c3_dbl_y"))
ax.legend(loc="upper left")
title(ax, t("c3_dbl_title"), t("c3_dbl_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À un acheteur par seconde, le défaut ne se montre presque jamais. L'équipe déclare que « tout marche ». À
# l'ouverture d'un festival, avec 20 acheteurs par seconde et 0,2 s de délai, quatre sièges environ sont vendus deux fois **en
# deux minutes**.
#
# La ligne verte est la correction : vérifier et réserver **en une seule opération indivisible** (par exemple une contrainte
# d'unicité en base de données). Le résultat est zéro par construction, ce n'est pas la simulation qui le prouve. On n'a pas
# supprimé la course : on a déplacé l'arbitrage à un seul endroit. Le prix : ce point unique deviendra un goulot quand la
# charge montera. Nous y reviendrons au chapitre 16.
#
# ## 7. Force, distance, degré
#
# Toute connascence n'est pas à combattre. Trois propriétés disent quand s'inquiéter :
#
# - la **force** : combien il est difficile de la refactorer (l'échelle ci-dessus) ;
# - la **localité** : à quelle distance se trouvent les morceaux liés ;
# - le **degré** : combien de morceaux sont touchés. Le statut 3 n'aurait gêné personne à deux ; à cinq, il devient un piège.

# %%
c3.distance_map()

# %% [markdown]
# **Lecture.** Le fond est vert quand le lien est faible ou proche, rouge quand il est fort *et* lointain. Le tiret sépare les
# formes statiques (en dessous) des formes dynamiques.
#
# - Les points **bleus** peuvent rester : un total calculé à côté de ses lignes, dans la même classe, est bien rangé.
# - Le **statut 3** et l'**ordre des arguments** descendent vers un nom.
# - La **clé calculée deux fois**, dans deux services, est remplacée par une bibliothèque partagée ou un appel (exercice B4).
# - La **course sur un siège** descend *et* se rapproche : de deux processus à une seule opération.
#
# Page-Jones en tire trois conseils : réduire la connascence en découpant en éléments encapsulés, réduire celle qui franchit
# les frontières, et **regrouper à l'intérieur** celle qui reste. Jim Weirich les a condensés en deux règles : remplacer les
# formes fortes par des formes faibles, et exiger des formes d'autant plus faibles que la distance grandit.
#
# On retrouve la cohésion du premier cours : *une forte connascence locale, c'est de la cohésion ; à distance, c'est du mauvais
# couplage.* Les deux notions sont les deux faces d'une même idée.
#
# | | Couplage ($C_a$, $C_e$, $D$) | Connascence |
# |---|---|---|
# | Nature | des nombres | un vocabulaire |
# | Avantage | automatique, comparable dans le temps | explique *pourquoi* un lien fait mal, et vers quoi aller |
# | Inconvénient | un import vaut un import, anodin ou terrible | demande un œil humain, surtout pour les formes dynamiques |
# | Ne voit pas | le statut 3, la course | l'ampleur globale |
# | Quand l'utiliser | découvrir un code, surveiller une tendance | relire du code, préparer une séparation en services |
#
# **Perspectives.** Ces mesures datent d'avant les services distribués, mais elles s'y appliquent bien : entre deux services,
# un contrat JSON crée de la connascence de nom, de type et de sens ; une transaction répartie, de la connascence de valeurs.
# Le chapitre 7 étend cette idée au *quantum* d'architecture, et le chapitre 6 montre comment surveiller ces mesures en
# continu.
#
# > **À retenir.** Le couplage entrant dit qui je dérange, le couplage sortant qui me dérange. Un module stable gagne à être
# > abstrait. Une mauvaise distance n'est urgente que si le module change. La connascence nomme les liens : on les veut
# > faibles quand ils sont lointains, et proches quand ils sont forts.
#
# **Suite :** [exercices](03_exercises.ipynb), puis [chapitre 4, les caractéristiques d'architecture](../04_characteristics_defined/README.md).
