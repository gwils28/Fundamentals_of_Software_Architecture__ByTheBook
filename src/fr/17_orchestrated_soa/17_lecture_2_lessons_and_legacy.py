# %% [markdown]
# # Chapitre 17 - Cours 2 : ce que l'histoire nous apprend
#
# [English version](../../en/17_orchestrated_soa/17_lecture_2_lessons_and_legacy.ipynb)
#
# Le cours 1 a montré la mécanique : quatre rangées de services et un bus. Ce cours regarde ce que cette forme fait aux
# changements, aux équipes, aux pannes et aux transactions. Puis il pose la question utile aujourd'hui : que faut-il en
# garder ?
#
# Plan :
# 1. Un changement traverse les couches
# 2. L'équipe du bus
# 3. Un seul quantum, malgré la distribution
# 4. Données et transactions déclaratives
# 5. Ce qui survit : l'intégration
# 6. Le grand risque actuel : la SOA accidentelle
# 7. Gouvernance
# 8. La fiche du style
# 9. La réponse de Backbeat, et les leçons
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 17. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch17_orchestrated_soa as c17
from archkit import styles
from archkit.sim import mmc_wait
from archkit.plotting import set_style, title, BLUE, RED, INK, INK2, PRIMARY, SECONDARY
set_style()

# %% [markdown]
# ## 1. Un changement traverse les couches
#
# Une demande ordinaire arrive : *une place en fauteuil roulant donne droit à un siège gratuit pour l'accompagnant*. Que
# faut-il modifier ?

# %%
c17.fig_ripple()

# %% [markdown]
# **Lecture.** Huit composants sont visibles en rouge ; le neuvième est le schéma de la base, sous les services. Il faut
# ajouter un champ au service métier, une étape au processus, une donnée au format commun, puis toucher trois briques
# d'entreprise et deux services applicatifs. Cinq équipes sont concernées : métier, bus, entreprise, applications, base.
#
# Dans l'architecture du chapitre 14, la même demande modifie Ventes, peut-être Placement, et une ou deux tables. **La
# demande est la même ; c'est la forme du système qui la rend chère.**
#
# Le nombre d'équipes compte davantage que le nombre de lignes, car chaque équipe a sa file d'attente. Simulons : même
# quantité de travail (7,5 jours en moyenne), cinq jours d'attente en moyenne devant chaque équipe, livraison groupée
# tous les vingt jours pour la SOA, tous les cinq jours pour l'équipe de domaine. Valeurs inventées.

# %%
fig, ax = plt.subplots(figsize=(9.4, 4.4))
bins = np.arange(0, 106, 5)
for style, color, xy in (("domain", c17.DOMAIN_COLOR, (24, 0.265)), ("soa", c17.SOA_COLOR, (62, 0.13))):
    total, work = c17.lead_times(style, np.random.default_rng(3))
    ax.hist(total, bins=bins, weights=np.full(len(total), 1 / len(total)), color=color, alpha=0.8)
    ax.text(*xy, t(f"c17_lead_{style}", m=fmt(np.median(total), 0)), color=color, fontsize=9.5)
    print(fmt(np.median(total), 0), fmt(work.mean() / total.mean(), 0, pct=True))
ax.yaxis.set_major_formatter(lambda v, _: fmt(v, 0, pct=True))
ax.set(xlabel=t("c17_lead_x"), ylabel=t("c17_lead_y"), xlim=(0, 105))
title(ax, t("c17_lead_title"), t("c17_lead_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le délai médian passe de 14 à 41 jours ouvrés, sans une heure de travail en plus. Dans la version SOA, le
# travail réel n'occupe que **18 %** du délai ; le reste est de l'attente. Accélérer les développeurs n'y changerait
# presque rien. Il faut supprimer des passages de relais.
#
# ## 2. L'équipe du bus
#
# Tout changement de processus passe par les intégrateurs, seuls à connaître l'outil. Supposons trois intégrateurs, et
# quatre jours de travail par demande. Leur capacité est de quinze demandes par mois (vingt jours ouvrés). Combien de
# temps une demande attend-elle avant qu'on s'en occupe ?

# %%
per_month = np.linspace(1, 14.6, 120)
wait = [mmc_wait(m / 20, 4, 3) for m in per_month]
fig, ax = plt.subplots(figsize=(8.8, 4.2))
ax.plot(per_month, wait, color=c17.SOA_COLOR)
ax.axvline(15, color=RED, ls="--", lw=1.2)
ax.scatter([12], [mmc_wait(0.6, 4, 3)], color=SECONDARY[700], zorder=3, s=50)
ax.annotate(t("c17_team_mark"), (12, mmc_wait(0.6, 4, 3)), xytext=(-12, 12), textcoords="offset points", ha="right",
            fontsize=9.5, color=INK2)
ax.set(xlabel=t("c17_team_x"), ylabel=t("c17_team_y"), ylim=(0, 40), xlim=(0, 16))
title(ax, t("c17_team_title"), t("c17_team_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À deux demandes par société et par mois, l'attente est d'environ quatre jours. À quatorze demandes au total,
# elle dépasse quinze jours. Deux demandes de plus suffisent : une équipe centrale occupée à plus de 80 % devient un
# **goulot**, même si elle est excellente.
#
# C'est aussi une affaire de pouvoir. La **loi de Conway** dit qu'un système ressemble à l'organisation qui le produit. Un
# bus au centre du système place son équipe au centre de l'entreprise : elle arbitre les priorités, impose les formats,
# et devient, sans le vouloir, une administration.
#
# La taxonomie agit de la même façon sur les autres équipes. Celles des services métier et celles des services
# d'entreprise ne se parlent que par contrats et par tickets. Les travaux modernes sur l'organisation des équipes sont en
# partie nés de cette expérience : ils cherchent à **réduire** les passages de relais.
#
# ## 3. Un seul quantum, malgré la distribution
#
# On pourrait croire qu'autant de services séparés donnent beaucoup de quanta indépendants. Faisons une expérience : le
# magazine envoie sa campagne de rentrée, 3 600 messages par seconde pendant quarante secondes, sur le bus commun.
# Backbeat, de son côté, vend tranquillement 30 billets par seconde.

# %%
edges = np.arange(0, 125, 5)
fig, ax = plt.subplots(figsize=(9.4, 4.4))
for background, key, color in (((3600, 40, 80), "shared", c17.SOA_COLOR), (None, "own", c17.DOMAIN_COLOR)):
    start, took = c17.bus_latency(30, np.random.default_rng(2), duration=120, background=background)
    y = [np.median(took[(start >= a) & (start < a + 5)]) for a in edges[:-1]]
    ax.plot(edges[:-1] + 2.5, y, color=color, marker="o", ms=4)
    ax.text(108, y[-1] * (1.25 if key == "shared" else 0.72), t(f"c17_noise_{key}"), color=color, ha="center",
            fontsize=9.5)
ax.axvspan(40, 80, color=SECONDARY[100], zorder=0)
ax.text(60, 40, t("c17_noise_band"), ha="center", color=SECONDARY[800], fontsize=9.5)
ax.set_yscale("log")
ax.set_yticks([0.3, 1, 3, 10, 30], [fmt(v, 1 if v < 1 else 0) for v in (0.3, 1, 3, 10, 30)])
ax.set(xlabel=t("c17_noise_x"), ylabel=t("c17_seconds"), ylim=(0.2, 70), xlim=(0, 120))
ax.minorticks_off()
title(ax, t("c17_noise_title"), t("c17_noise_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La vente passe de 0,4 seconde à une vingtaine de secondes, à cause d'un *magazine*. Le bus
# ne dépasse pourtant sa capacité que de 8 % : 4 320 messages par seconde pour 4 000 possibles. L'excédent s'accumule, et
# chaque vente attend plusieurs fois, à chacun de ses 24 passages. Aucun service de Backbeat n'est
# fautif. Aucune partie du système ne peut avoir de meilleures qualités que le bus qui les relie toutes : c'est la
# définition d'un quantum **unique**.
#
# > **Une divergence dans le livre.** Son texte explique que ce style ne compte qu'un quantum ; son tableau de notes
# > indique « un ou plusieurs ». On peut les réconcilier : dans la forme classique, un bus et une base, il n'y en a qu'un ;
# > un groupe qui installerait plusieurs bus et bases séparés pourrait en avoir davantage.
#
# La même question, vue par les pannes : quelles activités s'arrêtent quand un composant tombe ?

# %%
fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.4), gridspec_kw={"width_ratios": [1, 1]})
for ax, flows, key in ((axes[0], c17.SOA_FLOWS, "soa"), (axes[1], c17.DOMAIN_FLOWS, "domain")):
    lost = c17.lost_flows(flows)
    names, values = [t(f"c17_p_{p}") for p in lost], list(lost.values())
    bars = ax.barh(names, values, color=[RED if v == 1 else c17.QUIET for v in values], height=0.7)
    for b, v in zip(bars, values):
        ax.text(v + 0.02, b.get_y() + b.get_height() / 2, fmt(v, 0, pct=True), va="center", fontsize=9)
    ax.invert_yaxis()
    ax.set(xlim=(0, 1.15), xlabel=t("c17_lost_x"), xticks=[])
    ax.grid(False)
    title(ax, t(f"c17_lost_{key}"), t("c17_lost_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Dans la SOA, trois composants arrêtent **tout** : le bus, la base et l'authentification centrale. Avec des
# services de domaine, il en reste un, la base partagée, que nous savons séparer (chapitre 14). Le style cumule ainsi des
# inconvénients des deux familles : couplé comme un monolithe, lent et complexe comme un système distribué.
#
# ## 4. Données et transactions déclaratives
#
# Côté données, rien d'original : une base relationnelle, ou quelques-unes, partagées. À l'époque, on voyait les données
# comme un point d'intégration, pas comme une part du métier.
#
# L'originalité est ailleurs : les **transactions** étaient confiées au bus et aux serveurs d'applications. On déclarait
# dans un fichier de configuration que telle suite d'appels formait un tout, et l'outil devait s'en charger. L'idée est
# séduisante. Voici où elle casse.

# %%
c17.fig_transaction()

# %% [markdown]
# **Lecture.** `IssueTicket` ne répond plus. A-t-il émis le billet juste avant de se taire ? Le bus ne peut pas le savoir.
# S'il valide, le client aura peut-être payé un billet inexistant. S'il annule, un billet valable circule peut-être. S'il
# attend, le siège reste bloqué. **Aucune configuration ne supprime ce doute** : il vient du réseau, pas de l'outil.
#
# Deux conséquences concrètes, bien documentées dans le livre :
#
# - le développeur d'une brique ne sait pas dans quelle transaction elle sera appelée. Il finit par en écrire plusieurs
#   variantes presque identiques, ce qui ruine la réutilisation ;
# - les cas limites se traitent à la main, dans la base, par des personnes épuisées.
#
# Leçon : certaines complexités ne se cachent pas derrière une abstraction. Le chapitre 18 montrera les **sagas**, qui
# assument le problème au lieu de le masquer.
#
# ## 5. Ce qui survit : l'intégration
#
# Tout n'est pas à jeter. Une entreprise possède des progiciels, des systèmes anciens que l'on ne peut pas modifier, des
# services modernes, dans le cloud ou non. Il faut les relier, traduire les formats, combiner les réponses. C'est
# exactement ce que sait faire un bus, employé comme **hub d'intégration**.

# %%
n = np.arange(2, 21)
fig, ax = plt.subplots(figsize=(8.8, 4.4))
for density, key, color in ((1.0, "all", RED), (0.3, "some", BLUE)):
    links = [c17.connectors(k, density)[0] for k in n]
    ax.plot(n, links, color=color)
    k = 13 if key == "all" else 20
    ax.annotate(t(f"c17_hub_{key}"), (k, c17.connectors(k, density)[0]), xytext=(-8, 10), textcoords="offset points",
                ha="right", color=color, fontsize=9.5)
ax.plot(n, n, color=c17.DOMAIN_COLOR)
ax.text(20, 8, t("c17_hub_hub"), color=c17.DOMAIN_COLOR, ha="right", fontsize=9.5)
cross = c17.hub_threshold(0.3)
ax.scatter([cross], [cross], color=INK, zorder=3, s=40)
ax.annotate(fmt(cross, 1), (cross, cross), xytext=(-4, 9), textcoords="offset points", ha="right", fontsize=9.5)
ax.set(xlabel=t("c17_hub_x"), ylabel=t("c17_hub_y"), ylim=(0, 100), xticks=range(2, 21, 2))
title(ax, t("c17_hub_title"), t("c17_hub_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Si tous les systèmes se parlent, les relier deux à deux demande $n(n-1)/2$ connecteurs : 190 pour vingt
# systèmes, contre vingt avec un hub. Mais en pratique, peu de paires se parlent vraiment. Avec trois paires sur dix, le
# hub ne devient avantageux qu'à partir de huit systèmes. En dessous, des liaisons directes suffisent.
#
# Le graphique ignore deux choses : un hub coûte une licence, une équipe et de l'exploitation ; et compter les connecteurs
# ne dit rien de leur difficulté.
#
# **Dans le cloud**, le style d'origine n'a pas de place : il est né bien avant. En revanche, un hub qui relie des
# services cloud à des systèmes restés sur site est un usage courant.
#
# ## 6. Le grand risque actuel : la SOA accidentelle

# %%
c17.fig_accidental()

# %% [markdown]
# **Lecture.** Personne ne décide de construire une SOA orchestrée. On installe un bus pour transporter. On y ajoute une
# conversion, c'est commode. Puis un petit enchaînement. Puis « juste une règle ». Un jour, le métier vit dans la
# configuration du bus, sans tests, compris de deux personnes. Les auteurs appellent cet antipatron la **SOA
# accidentelle**.
#
# Le garde-fou tient en une phrase : **le bus peut savoir *où* et *sous quel format*, jamais *si* ni *combien***. Le même
# risque guette aujourd'hui les passerelles d'API, les plateformes d'intégration en ligne et les moteurs de flux.
#
# ## 7. Gouvernance
#
# À l'époque, gouverner voulait dire se réunir et relire des documents. Nous pouvons faire mieux : lire automatiquement le
# journal du bus. Règle convenue avec Grand Tempo : Backbeat peut **écrire** dans la comptabilité et dans le fichier
# clients. Toute autre mise à jour est interdite ; la lecture est libre.

# %%
log = c17.bus_log(np.random.default_rng(4))
bad = c17.write_violations(log)
for (a, b), k in bad.items():
    print(t("c17_viol", a=t(f"c17_s_{a}"), b=t(f"c17_s_{b}"), n=k))
names = [t(f"c17_s_{s}") for s in c17.SYSTEMS]
fig, ax = plt.subplots(figsize=(7.2, 4))
for i, a in enumerate(c17.SYSTEMS):
    for j, b in enumerate(c17.SYSTEMS):
        k = sum(e.operation == "update" and (e.source, e.target) == (a, b) for e in log)
        face = "#F2DAD8" if (a, b) in bad else PRIMARY[200] if k else "#ECEFEB"
        ax.add_patch(plt.Rectangle((j, i), 1, 1, fc=face, ec="white", lw=3))
        ax.text(j + 0.5, i + 0.5, k if k else "", ha="center", va="center", fontsize=11,
                color=RED if (a, b) in bad else PRIMARY[800], fontweight="bold")
ax.set(xlim=(0, 4), ylim=(4, 0))
ax.set_xticks(np.arange(4) + 0.5, names)
ax.set_yticks(np.arange(4) + 0.5, names)
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c17_gov_title"), t("c17_gov_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Sur 763 messages, trois violent la règle : la radio met à jour le fichier clients, et ce fichier écrit dans
# Backbeat. C'est ainsi qu'un contexte **fuit** dans un autre. Cette fonction d'aptitude ne coûte rien, à une condition :
# que tout passe effectivement par des messages journalisés.
#
# ## 8. La fiche du style

# %%
styles.scorecard("soa", compare="microservices")

# %% [markdown]
# **Pourquoi ces notes ?**
#
# - **Maintenabilité, testabilité, déployabilité, évolutivité à 1** : la figure des neuf composants rouges l'explique à
#   elle seule. Ces objectifs n'étaient d'ailleurs pas des priorités à l'époque.
# - **Simplicité 1, coût 4 sur 5** : la forme la plus compliquée, pour un prix proche du maximum.
# - **Scalabilité 4, élasticité 3, tolérance aux pannes 3** : les éditeurs ont beaucoup investi dans la réplication.
# - **Réactivité 2** : trop de traversées.
# - **Modularité 4** : surprenant ? Le système est bien découpé en morceaux. Mais découpé **selon la technique**. La
#   modularité n'aide au changement que si les coupes suivent les lignes où les changements arrivent.
#
# Comparez avec les cercles bleus des **microservices** : même famille distribuée, choix de découpage inverses. Ce
# n'est pas un hasard, ils sont nés en réaction.
#
# | L'employer (comme intégration) si | L'éviter si |
# |---|---|
# | beaucoup de systèmes hétérogènes et non modifiables | on construit une application neuve |
# | des formats et des protocoles à traduire | les systèmes parlent déjà le même langage |
# | des processus qui traversent plusieurs progiciels | les changements métier sont fréquents |
#
# **Alternatives.** Des API directes quand les systèmes sont peu nombreux ; des événements (chapitre 15) quand il suffit
# d'informer ; des services de domaine (chapitre 14) ou des microservices (chapitre 18) pour construire du neuf.
#
# ## 9. La réponse de Backbeat, et les leçons
#
# Au directeur informatique du groupe, Backbeat propose : « Nous parlerons au bus, mais nous ne vivrons pas dedans. »

# %%
c17.fig_decision()

# %% [markdown]
# **Lecture.** À la frontière, une **couche anticorruption** (*anti-corruption layer*, terme de la conception pilotée par le
# domaine) traduit le client canonique du groupe vers la définition de Backbeat, et inversement. Les échanges sont
# asynchrones : si le bus s'arrête, les ventes continuent. Le groupe obtient ce dont il a besoin, les écritures comptables
# et les clients. Backbeat garde ses cinq services, ses transactions et son rythme de livraison.
#
# Le prix : du code de traduction à maintenir, et des données du groupe un peu en retard.
#
# | Leçon | Ce que l'on fait aujourd'hui |
# |---|---|
# | Réutiliser crée du couplage | dupliquer quand les besoins divergent ; partager ce qui est stable |
# | Un modèle unique pour tous est un compromis pour chacun | un modèle par contexte délimité, traduit aux frontières |
# | Un domaine éparpillé rend le changement cher | découper par domaine |
# | L'intelligence au centre crée un goulot | l'intelligence dans les services, des canaux simples |
# | La transaction distribuée ne se cache pas | choisir les frontières, sinon assumer la cohérence à terme |
# | Partager l'exploitation reste une bonne idée | plateforme commune, passerelle, maillage de services |
#
# La dernière ligne est importante. La SOA avait raison sur un point : la sécurité, les journaux, la surveillance se
# partagent très bien. Les microservices ont gardé cette réutilisation **opérationnelle** et abandonné la réutilisation
# **métier**.
#
# **Perspectives.** Le désir de tout centraliser revient à chaque génération d'outils : plateforme de données unique,
# modèle d'entreprise unique, moteur de flux unique. Quand vous l'entendez, posez les questions de ce chapitre. Qui
# attendra qui ? Combien d'équipes par changement ? Que se passe-t-il si le centre s'arrête ?
#
# > **À retenir.** La SOA orchestrée a échoué moins par sa technique que par sa forme : des couches techniques, une équipe
# > centrale, un couplage général. Ses outils restent excellents pour **intégrer** des systèmes existants, à condition de
# > garder le métier hors du bus. Et elle nous laisse la meilleure illustration de la première loi : une réutilisation sans
# > inconvénient apparent est une réutilisation dont on n'a pas encore vu le coût.
#
# **Suite :** [exercices](17_exercises.ipynb), puis [chapitre 18, les microservices](../18_microservices/README.md).
