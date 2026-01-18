# %% [markdown]
# # Chapitre 17 - Exercices
#
# [English version](../../en/17_orchestrated_soa/17_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre (reformulées). La partie B propose des exercices originaux :
# **énoncé, rappels, solution, vérification, à retenir**. Cherchez d'abord seul.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A6 | Questions du livre | origine, taxonomie, échec, usage actuel |
# | B1 | Ranger huit services dans la taxonomie | vocabulaire |
# | B2 | Combien de messages le bus peut-il porter ? | saturation |
# | B3 | Que mettre en commun ? | réutilisation contre couplage |
# | B4 | Chasser le métier caché dans le bus | fonction d'aptitude |
# | B5 | Kata : la fusion « Swing & Co » | intégration de systèmes |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch17_orchestrated_soa as c17
from archkit.plotting import set_style, title, RED, INK2
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Quelle était la principale force derrière la SOA ?**
#
# La **réutilisation** à l'échelle de l'entreprise. Les licences coûtaient cher, les fusions multipliaient les versions
# d'une même notion, et les équipes réécrivaient les mêmes programmes. On a donc cherché à écrire chaque fonction une
# seule fois, et à la partager entre tous.
#
# **A2. Quels sont les quatre principaux types de services ?**
#
# - les services **métier** : le point d'entrée, un nom et des données, sans code ;
# - les services **d'entreprise** : des briques fines, partagées par toute l'organisation ;
# - les services **applicatifs** : utiles à une seule application ;
# - les services **d'infrastructure** : sécurité, journaux, surveillance.
#
# Le bus, avec son moteur d'orchestration, n'est pas un type de service : c'est lui qui les relie tous.
#
# **A3. Qu'est-ce qui a causé le recul de ce style ?**
#
# Plusieurs facteurs qui se renforcent :
#
# - la réutilisation a créé un **couplage** général, donc des changements lents et risqués ;
# - les domaines étaient **éparpillés** sur toutes les couches ;
# - les **transactions** réparties, déclarées dans l'outil, ne tenaient pas leurs promesses ;
# - les projets duraient des années, coûtaient très cher, et leurs résultats décevaient ;
# - la testabilité et la déployabilité, devenues essentielles, y sont très faibles.
#
# **A4. Ce style est-il partitionné selon la technique ou selon le domaine ?**
#
# Selon la **technique**, et plus que tout autre style. Les services sont rangés d'après leur nature. Un domaine comme la
# vente n'a pas de lieu à lui : il est dispersé dans chaque rangée. C'est l'inverse des microservices, où chaque service
# contient toutes les couches d'un petit domaine.
#
# **A5. Que deviennent la réutilisation métier et la réutilisation opérationnelle ?**
#
# La réutilisation **métier** est l'affaire des services d'entreprise : un seul service « client » pour tous. La
# réutilisation **opérationnelle** est l'affaire des services d'infrastructure : une seule façon de journaliser ou
# d'authentifier. L'histoire a tranché : la seconde a bien vieilli (les microservices l'ont gardée sous la forme de
# plateformes et de maillages), la première non.
#
# **A6. À quoi ce style sert-il surtout aujourd'hui ?**
#
# À l'**intégration** : relier des progiciels, des systèmes anciens et des services dans le cloud, router leurs messages
# et traduire leurs formats. On n'y construit plus d'application neuve. Et l'on surveille qu'aucune règle métier ne s'y
# glisse.
#
# ---
#
# ## Partie B - Exercices originaux
#
# ### B1. Ranger huit services dans la taxonomie
#
# **Énoncé.** Dans quelle catégorie le groupe Grand Tempo rangerait-il : `OrganiseTour`, `ConvertCurrency` (utilisé par
# cinq sociétés), `PrintWristband` (festivals seulement), `CollectLogs`, `CreateSupplier`, `SubscribeToMagazine`,
# `CheckAccessToken`, `SuggestSetlist` (radio seulement) ?
#
# **Rappels.** Trois questions, dans cet ordre. Est-ce une phrase que dirait le métier, « notre activité est-elle de... » ?
# Sinon, est-ce sans rapport avec le métier ? Sinon, plusieurs applications s'en servent-elles ?
#
# **Solution.**
#
# | Service | Catégorie | Pourquoi |
# |---|---|---|
# | `OrganiseTour`, `SubscribeToMagazine` | métier | une activité entière, qui enchaîne des étapes |
# | `ConvertCurrency`, `CreateSupplier` | entreprise | une brique fine, partagée |
# | `PrintWristband`, `SuggestSetlist` | applicatif | une seule application en a besoin |
# | `CollectLogs`, `CheckAccessToken` | infrastructure | aucun contenu métier |
#
# **Vérification.** Imaginez que les voyages veuillent aussi des bracelets. `PrintWristband` devrait *monter* chez les
# services d'entreprise, changer d'équipe et de contrat, sans que son code ait changé. La catégorie ne décrit donc pas le
# service lui-même, mais **qui l'utilise**.
#
# **À retenir.** Une taxonomie qui dépend des usages bouge sans cesse. Un découpage par domaine est plus stable : imprimer
# un bracelet reste du contrôle d'accès, quel que soit le client.
#
# ### B2. Combien de messages le bus peut-il porter ?
#
# **Énoncé.** Grand Tempo vise 300 ventes par seconde. Le bus traite 16 messages à la fois, en 4 ms chacun. Combien de
# messages une vente peut-elle échanger au maximum ? Comparez trois conceptions : l'orchestration d'origine (12 appels) ;
# des briques qui n'ont plus besoin de sous-appels (6 appels) ; une vente faite d'un bloc, puis l'émission du billet
# (2 appels).
#
# **Rappels.** Un appel vaut deux messages. La capacité du bus en messages est le nombre de places divisé par la durée
# d'un message : $16 / 0{,}004 = 4\,000$ par seconde.
#
# **Solution.** Avec $m$ messages par vente, le bus porte $4\,000 / m$ ventes par seconde. Il faut donc
# $m \leq 4\,000 / 300 \approx 13{,}3$, soit six appels au plus.

# %%
m = np.arange(2, 31)
fig, ax = plt.subplots(figsize=(8.8, 4.3))
ax.plot(m, [c17.bus_capacity(k) for k in m], color=INK2)
for calls, color in ((12, c17.SOA_COLOR), (6, c17.DOMAIN_COLOR), (2, c17.DOMAIN_COLOR)):
    top = c17.bus_capacity(2 * calls)
    ax.scatter([2 * calls], [top], color=color, s=70, zorder=3)
    ax.annotate(fmt(top, 0), (2 * calls, top), xytext=(7, 8), textcoords="offset points", color=color, fontsize=10)
ax.axhline(300, color=RED, ls="--", lw=1.2)
ax.text(30, 325, t("c17_x_need", n=300), color=RED, ha="right", fontsize=9.5)
ax.yaxis.set_major_formatter(lambda v, _: fmt(v, 0))
ax.set(xlabel=t("c17_x_lat_x"), ylabel=t("c17_lat_x"), ylim=(0, 1500), xlim=(0, 31))
title(ax, t("c17_x_lat_title"), t("c17_x_lat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Vérification.** Simulons la deuxième conception à 300 ventes par seconde, puis à 320 : la première doit tenir, la
# seconde s'approcher de la limite.

# %%
for rate in (150, 300, 320):
    took = c17.bus_latency(rate, np.random.default_rng(6), messages=12)[1]
    print(rate, fmt(np.percentile(took, 95), 2))

# %% [markdown]
# **À retenir.** L'orchestration d'origine plafonne à 167 ventes par seconde, la deuxième conception à 333, la troisième à
# 1 000. La deuxième suffit sur le papier, mais avec 10 % de marge seulement : une campagne du magazine et tout ralentit.
# **Avant d'agrandir un passage obligé, comptez combien de fois on le traverse.**
#
# ### B3. Que mettre en commun ?
#
# **Énoncé.** Reprenez les sept notions du cours 1. On suppose qu'une ligne copiée coûte 0,004 jour de maintenance par an
# et par copie supplémentaire, et qu'un changement d'une notion partagée coûte une demi-journée de coordination par société
# dépendante. Lesquelles méritent d'être partagées ?
#
# **Rappels.** Le gain vient des copies supprimées ; le coût, de la fréquence de changement multipliée par le nombre de
# dépendants. Ces chiffres sont inventés : seul le raisonnement compte.
#
# **Solution.** Pour chaque notion, bilan = $0{,}004 \times \text{lignes} \times (\text{sociétés} - 1) - 0{,}5 \times
# \text{changements} \times \text{sociétés}$.

# %%
fig, ax = plt.subplots(figsize=(8.8, 4.5))
for name, (users, size, _) in c17.NOTIONS.items():
    net, freq = c17.sharing_balance(name), c17.CHANGES_PER_YEAR[name]
    color = c17.DOMAIN_COLOR if net > 0 else c17.SOA_COLOR
    ax.scatter([freq], [len(users)], s=size / 2, color=color, alpha=0.85)
    ax.annotate(t(f"c17_n_{name}"), (freq, len(users)), xytext=(0, 17), textcoords="offset points", ha="center",
                fontsize=9.5)
    print(t("c17_x_share_line", name=t(f"c17_n_{name}"), net=fmt(net, 1)))
ax.text(1.2, 5.6, t("c17_x_gain"), color=c17.DOMAIN_COLOR, fontsize=11, fontweight="bold")
ax.text(11.4, 4.2, t("c17_x_loss"), color=c17.SOA_COLOR, fontsize=11, fontweight="bold", ha="center")
ax.set(xlabel=t("c17_x_share_x"), ylabel=t("c17_x_share_y"), xlim=(0, 13.5), ylim=(1.3, 7), yticks=range(2, 7))
title(ax, t("c17_x_share_title"), t("c17_x_share_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Vérification.** Trois notions ont un bilan positif : Paiement, Adresse et Artiste. Elles changent une à trois fois par
# an. Client est la plus demandée des sept, et pourtant la **pire** à partager : douze changements par an, six dépendants,
# trente-six jours de coordination pour dix-huit jours économisés.
#
# Changez l'hypothèse la plus fragile, la demi-journée de coordination. À un quart de jour, le bilan de Client tombe juste
# à zéro, et Facture devient rentable. La conclusion dépend donc du coût de coordination, que de bons contrats et de bons
# tests réduisent.
#
# **À retenir.** Popularité n'est pas raison. On partage ce qui est **stable**, on duplique ce qui **diverge**.
#
# ### B4. Chasser le métier caché dans le bus
#
# **Énoncé.** Les transformations configurées dans le bus sont de petits scripts. Écrivez une fonction d'aptitude qui
# repère ceux qui contiennent du métier.
#
# **Rappels.** Le bus peut savoir où et sous quel format, jamais si ni combien. Traduisons : une condition sur un champ
# non technique est suspecte, un calcul sur un montant aussi. Le module `ast` de Python permet de lire un script sans
# l'exécuter.
#
# **Solution.** `business_rules` parcourt l'arbre de chaque script.

# %%
for name, source in c17.BUS_RULES.items():
    print(f"[{name}]\n{source}\n")
found = c17.business_rules()
for name, reasons in found.items():
    print(t("c17_x_rules_ko", name=name, why=", ".join(t(f"c17_x_why_{r}") for r in reasons)))
clean = {k: v for k, v in c17.BUS_RULES.items() if k not in found}
assert not c17.business_rules(clean)
print(t("c17_x_rules_ok"))

# %% [markdown]
# **Vérification.** Les deux règles techniques, router et choisir l'analyseur XML, passent. `loyal_customer` est le vrai
# coupable : une remise de fidélité calculée dans la tuyauterie, que Backbeat ignore. `young_audience` décide selon
# l'âge : c'est une règle de marketing, elle aussi mal rangée.
#
# Reste `to_cents`, qui convertit des euros en centimes. C'est une simple conversion de format, donc une **fausse alerte**.
# On l'ajoutera à une liste d'exceptions, relue de temps en temps. À l'inverse, un script qui appellerait une fonction
# externe échapperait au contrôle.
#
# **À retenir.** Une fonction d'aptitude imparfaite reste utile : elle déclenche une conversation au moment où la règle
# apparaît, pas cinq ans plus tard.
#
# ### B5. Kata : la fusion « Swing & Co »
#
# **Énoncé.** Un éditeur de partitions (progiciel comptable, progiciel de clients, vieux système d'impression et de
# routage) fusionne avec une jeune société (boutique en ligne et écoute en ligne, modernes, avec des API). La direction
# veut une facturation commune dans six mois. Les anciens systèmes ne peuvent pas être modifiés. Que proposez-vous ?
#
# **Rappels.** Séparez deux questions : *relier l'existant* et *construire du neuf*. Demandez pour chaque lien : le format
# est-il à traduire ? L'autre côté peut-il attendre ?
#
# **Solution.**

# %%
c17.fig_merger()

# %% [markdown]
# Les trois anciens systèmes et les deux modernes se relient par un hub qui route et traduit, en asynchrone. Boutique et
# Écoute, qui parlent déjà le même langage, se relient **directement** : les faire passer par le hub n'apporterait que de
# l'attente. Aucune règle de prix ni de remise dans le hub.
#
# | Décision | Avantage | Inconvénient |
# |---|---|---|
# | Un hub pour les anciens | rien à modifier chez eux, six mois tenables | un composant et une compétence de plus |
# | Asynchrone | un ancien système lent ne bloque pas la boutique | la facture arrive avec un délai |
# | API directe entre modernes | simple et rapide | un lien que le hub ne voit pas |
# | Pas de client canonique | chacun garde son modèle | des traductions à maintenir |
#
# **Vérification.** Le hub s'arrête une heure : la boutique vend toujours, les factures attendent dans la file. Une remise
# change : un seul système est modifié. Faut-il vraiment un hub ? Avec cinq systèmes, dix paires sont possibles, et cinq
# connecteurs suffisent au hub. Si seules trois ou quatre paires se parlent, des liaisons directes suffiraient en nombre.
# C'est ici la **traduction** et l'impossibilité de modifier les anciens qui justifient le hub, pas le nombre de liens.
#
# **À retenir.** Un hub se justifie par ce qu'il traduit. Il doit pouvoir être décrit sans employer un seul mot du métier.
#
# ---
#
# **Chapitre suivant :** [les microservices](../18_microservices/README.md), nés en grande partie en réaction à ce style.
