# %% [markdown]
# # Chapitre 13 - Cours 1 : un cœur et des greffons
#
# [English version](../../en/13_microkernel/13_lecture_1_core_and_plugins.ipynb)
#
# Certains logiciels font presque la même chose pour tout le monde. Tout le problème est dans le « presque ».
# Backbeat vend des billets pour 150 salles, et chacune a ses règles. Ce cours présente un style bâti pour cette
# situation : le **micronoyau**, aussi appelé **architecture à greffons** (*plug-in architecture*).
#
# Plan :
# 1. Le problème : la fonction qui connaît toutes les salles
# 2. L'idée : séparer ce qui est stable de ce qui varie
# 3. Un micronoyau en état de marche : contrat, registre, cœur
# 4. Où est passée la complexité ?
# 5. L'architecture du cœur lui-même
# 6. Trois façons de brancher un greffon
# 7. Le greffon des autres : l'adaptateur
# 8. Micronoyau, ou application qui accepte des ajouts ?
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 13. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import dataclasses
import inspect
import matplotlib.pyplot as plt
from archkit import ch13_microkernel as c13
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, BG
set_style()

# %% [markdown]
# ## 1. Le problème : la fonction qui connaît toutes les salles
#
# Backbeat est un monolithe modulaire (chapitre 11). Son module Tarifs calcule le prix d'un billet. Au début, il
# multipliait un prix par une taxe. Puis chaque salle a demandé sa règle : réduction pour les jeunes au Blue
# Cellar, prix selon la zone au Harbour Hall, remise derrière les piliers de L'Abbaye, forfait de plusieurs soirs
# au festival Riverside. Voici le résultat pour six salles (règles inventées).

# %%
print(inspect.getsource(c13.quote_in_core))

# %% [markdown]
# Ce code fonctionne. Trois choses inquiètent pourtant :
#
# - **il ne cesse de grandir** : la 150e salle ajoutera sa branche à la suite des autres ;
# - **tout est voisin de tout** : corriger L'Abbaye oblige à ouvrir le fichier qui vend aussi l'Aréna, donc à
#   retester les deux ;
# - **personne ne peut contribuer de l'extérieur** : un fabricant de tourniquets devrait modifier le cœur de
#   Backbeat pour brancher son matériel.
#
# ## 2. L'idée : séparer ce qui est stable de ce qui varie
#
# > **Intuition.** Une multiprise ne sait pas si vous branchez une lampe ou un amplificateur. Elle fixe une seule
# > chose : la forme de la prise. L'électricien n'a pas à revenir quand vous achetez une lampe.
#
# Le micronoyau n'a que deux sortes de composants :
#
# - le **cœur** (*core system*) : le minimum pour que le système tourne, ou, vu autrement, le **déroulement
#   ordinaire**, sans cas particulier ;
# - les **greffons** (*plug-ins*) : des composants autonomes qui portent les règles spéciales, les options, le code
#   qui bouge souvent. Idéalement, un greffon ignore l'existence des autres.

# %%
c13.fig_topology()

# %% [markdown]
# **Lecture.** Vendre un billet se passe toujours de la même façon : trouver la séance, demander un prix, encaisser,
# produire un code d'accès. C'est le cœur. *Combien* et *quel code* dépendent de la salle : ce sont les greffons.
# Le **registre** (*registry*) fait le lien : pour telle salle, voici le greffon.
#
# ## 3. Un micronoyau en état de marche
#
# ### Le contrat
#
# Le **contrat** est la forme de la prise : ce que le cœur envoie, ce qu'il reçoit, et les opérations que tout
# greffon doit offrir.

# %%
for item in (c13.Request, c13.Quote, c13.VenuePlugin):
    print(inspect.getsource(item))

# %% [markdown]
# Deux détails comptent beaucoup :
#
# - la réponse contient des **lignes libellées** (« billet », « patrimoine », « taxe »). Le cœur les additionne et les
#   affiche, sans chercher à les comprendre. S'il testait « si la ligne s'appelle *patrimoine*... », la règle de
#   L'Abbaye reviendrait dans le cœur par la fenêtre ;
# - le contrat porte une **version** (`api`). Le jour où il change, le cœur saura quels greffons ont suivi.
#
# ### Le registre, le cœur, un greffon

# %%
for item in (c13.Registry, c13.Kernel, c13.Abbey):
    print(inspect.getsource(item))

# %% [markdown]
# La méthode `sell` ne contient **aucun nom de salle**. C'est le test le plus simple d'un micronoyau : cherchez dans
# le cœur le nom d'un cas particulier. Si vous en trouvez un, une règle a fui.
#
# Vendons un billet à 30 € dans chaque salle, puis vérifions que les greffons donnent exactement les mêmes prix que
# la fonction unique, sur un large éventail de cas.

# %%
kernel = c13.new_kernel()
for venue in c13.VENUES:
    quote, code = kernel.sell(c13.Request(venue, 3000))
    print(t("c13_quote_line", venue=t(f"c13_v_{venue}"), total=fmt(quote.total / 100), code=code))
cases = [dataclasses.replace(r, venue=v) for v in c13.VENUES for r in c13.PROBES]
same = all(kernel.registry.find(r.venue).quote(r).total
           == c13.quote_in_core(r.venue, r.price, r.zone, r.youth, r.nights) for r in cases)
print(t("c13_same", n=len(cases), ok=t("c13_ok") if same else t("c13_ko")))

# %% [markdown]
# Le registre joue aussi le rôle de **douanier**. Il refuse ce qui ne respecte pas le contrat *au moment du
# branchement*, plutôt que de laisser l'erreur apparaître pendant une vente.

# %%
class NoGate:
    api = "1.0"

    def quote(self, request):
        return c13.Quote((("ticket", request.price),))


class FromTheFuture(c13.Abbey):
    api = "2.0"


for key, plugin in (("no_gate", NoGate()), ("future", FromTheFuture())):
    try:
        kernel.registry.register(key, plugin)
    except c13.PluginError as error:
        print(t("c13_refused", why=error))

# %% [markdown]
# Et voici la vente dans le temps, pour un billet à 30 € derrière un pilier de L'Abbaye.

# %%
c13.fig_sale()

# %% [markdown]
# **Lecture.** Le cœur garde la main du début à la fin : il demande, reçoit, enregistre. Le greffon ne parle ni au
# client, ni à la base, ni à un autre greffon. Il répond à deux questions, et c'est tout.
#
# ## 4. Où est passée la complexité ?
#
# La **complexité cyclomatique** compte les chemins indépendants dans un morceau de code : 1, plus un par point de
# décision (`if`, `elif`, boucle, `and`...). Elle donne un ordre de grandeur du nombre de tests nécessaires
# (chapitre 6). Mesurons-la sur le vrai code des deux versions.

# %%
n = list(range(1, 7))
units = c13.complexity_by_unit()
fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.3), gridspec_kw={"width_ratios": [1, 1.25]})
axes[0].plot(n, [c13.complexity_with_first_branches(k) for k in n], color=BLUE, marker="o")
axes[0].plot(n, [units["core"]] * 6, color=GREEN, marker="o")
axes[0].text(4.3, 13.2, t("c13_one_function"), color=BLUE, ha="right", fontsize=9.5)
axes[0].text(6, 3.0, t("c13_core_only"), color=GREEN, ha="right", fontsize=9.5)
axes[0].set(xlabel=t("c13_cc_x"), ylabel=t("c13_cc_y"), ylim=(0, 20), yticks=range(0, 21, 5))
names = [t("c13_one_function")] + [t("c13_core")] + [t(f"c13_v_{v}") for v in c13.VENUES]
values = [c13.complexity_with_first_branches(6), *units.values()]
axes[1].barh(names, values, color=[BLUE, GREEN] + [AMBER] * 6)
for y, v in enumerate(values):
    axes[1].text(v + 0.2, y, v, va="center", fontsize=9)
axes[1].invert_yaxis()
axes[1].set(xlabel=t("c13_cc_y"), xlim=(0, 20), xticks=range(0, 21, 5))
axes[1].grid(axis="y", visible=False)
axes[1].text(19.5, 4.5, t("c13_total", a=values[0], b=sum(values[1:])), ha="right", va="center", fontsize=9.5,
             bbox=dict(fc=BG, ec="none"))
title(axes[0], t("c13_cc_title"), t("c13_cc_sub"))
title(axes[1], t("c13_unit_title"), t("c13_unit_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, la fonction unique passe de 3 à 18 chemins avec six salles ; à 150 salles, elle serait
# illisible. Le cœur reste à 2, quel que soit le nombre de salles. À droite, une nuance honnête : la somme des unités
# vaut **19**, un de plus que la fonction unique. Le micronoyau **ne supprime pas la complexité, il la range**. Le
# gain est ailleurs : la plus grosse unité à comprendre et à tester passe de 18 à 5, et corriger L'Abbaye ne demande
# plus d'ouvrir que L'Abbaye.
#
# > **Une objection juste.** Un simple dictionnaire de fonctions aurait donné la même courbe ! C'est vrai : au niveau
# > du code, un greffon est une application du patron *Stratégie*. Le micronoyau devient une **architecture** quand
# > cette séparation structure tout le système : contrat versionné, registre, équipes distinctes, livraison séparée.
#
# ## 5. L'architecture du cœur lui-même
#
# Le style dit *où* sont les prises, pas comment le cœur est bâti. S'il est petit, des couches suffisent. S'il
# grandit, un monolithe modulaire convient mieux. On peut même le découper en services de domaine, chacun avec ses
# propres greffons : les moyens de paiement se branchent sur Paiements, les règles de salle sur Commandes.

# %%
c13.fig_core_variants()

# %% [markdown]
# La même liberté existe pour l'interface : intégrée au cœur, séparée dans son propre déploiement, ou bâtie elle-même
# comme un micronoyau (un tableau de bord où chaque salle ajoute ses panneaux). Dans ce dernier cas, un greffon de
# salle a deux morceaux, l'un côté serveur, l'autre côté interface, qu'il faut livrer ensemble.
#
# ## 6. Trois façons de brancher un greffon

# %%
c13.fig_wiring()

# %% [markdown]
# | | À la compilation | À l'exécution | À distance |
# |---|---|---|---|
# | Le greffon est... | un module ou un paquet du même dépôt | une bibliothèque chargée par le cœur | un service, appelé par HTTP ou par messages |
# | Ajouter une salle | reconstruire et redéployer le tout | déposer le fichier, sans toucher au cœur | déployer un service de plus |
# | Un greffon plante | exception à rattraper ; une boucle infinie bloque tout | pareil | le cœur survit, mais la vente échoue |
# | Appel | immédiat | immédiat | réseau : lent, faillible |
# | Coût | presque nul | versions, chargement, sécurité du code chargé | exploitation, supervision |
# | À choisir si | on écrit tous les greffons | on vend un produit que d'autres étendent | le greffon est lourd, ou écrit dans un autre langage |
#
# Quelques outils connus : OSGi pour charger des modules Java à chaud, Prism pour .NET, les *entry points* des
# paquets Python. Pour la première colonne, une convention de nommage suffit : `plugins.<domaine>.<contexte>`, par
# exemple `plugins.venue.abbey`. Le deuxième mot dit *quelle prise*, le troisième *quel cas*.
#
# **Recommandation pour Backbeat.** Commencer à gauche. Tant que nos développeurs écrivent tous les greffons, le
# chargement à chaud coûte plus qu'il ne rapporte. Ce qui compte dès le premier jour, c'est le **contrat** : avec lui,
# passer d'une colonne à l'autre reste possible.
#
# ## 7. Le greffon des autres : l'adaptateur
#
# Une salle vient de s'équiper de tourniquets. Le fabricant fournit une bibliothèque qui parle en euros sous forme de
# texte, avec d'autres noms et des codes de statut. On ne peut pas la modifier. Mauvaise réponse : ajouter dans le
# cœur « si c'est ce fabricant... ». Bonne réponse : un **adaptateur** (*adapter*), qui traduit.

# %%
c13.fig_adapter()

# %%
print(inspect.getsource(c13.VendorAdapter))
kernel.registry.register("vendor_hall", c13.VendorAdapter(c13.VendorTurnstile()))
quote, code = kernel.sell(c13.Request("vendor_hall", 3000))
print(t("c13_quote_line", venue=t("c13_vendor_short"), total=fmt(quote.total / 100), code=code))

# %% [markdown]
# Le cœur n'a rien remarqué. Si le fabricant publie une nouvelle version, une seule classe change. Le prix à payer :
# une traduction à maintenir, et parfois une perte (le fabricant offre une option que le contrat ne sait pas dire).
#
# ## 8. Micronoyau, ou application qui accepte des ajouts ?
#
# Tous les micronoyaux acceptent des greffons ; l'inverse est faux. Richards et Ford parlent d'un **degré** : moins le
# cœur est utile seul, plus le système est un micronoyau. Encore une gamme, comme l'annonce la troisième loi.

# %%
c13.fig_spectrum()

# %% [markdown]
# **Pourquoi se poser la question ?** Parce qu'elle change l'effort à consentir. À gauche, le contrat **est** le
# produit : il mérite une documentation, des versions, des tests, une grande prudence. À droite, les greffons sont
# un confort : un contrat modeste suffit. La volatilité du cœur aide à trancher : si le cœur doit changer sans cesse,
# il est trop tôt pour figer un contrat autour de lui (cours 2).
#
# ## Bilan provisoire
#
# | Avantages | Inconvénients |
# |---|---|
# | un cas nouveau s'ajoute sans modifier l'existant | il faut deviner tôt ce qui variera |
# | chaque règle se teste seule | un contrat mal conçu coûte cher à changer |
# | des tiers peuvent contribuer | code indirect : on ne voit plus d'un coup d'œil qui s'exécute |
# | on débranche ce qui est inutile | tout passe par le cœur : il limite la charge et la disponibilité |
#
# > **À retenir.** Un micronoyau sépare un **cœur** stable, qui porte le déroulement ordinaire, de **greffons**
# > isolés, qui portent les cas particuliers. Un **contrat** et un **registre** les relient. La complexité ne
# > disparaît pas : elle est rangée là où elle ne gêne personne. Test rapide : le cœur ne contient le nom d'aucun cas
# > particulier.
#
# **Suite :** [cours 2, faire vivre un micronoyau](13_lecture_2_living_with_plugins.ipynb).
