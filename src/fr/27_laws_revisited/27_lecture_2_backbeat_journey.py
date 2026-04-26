# %% [markdown]
# # Chapitre 27 - Cours 2 : le voyage de Backbeat
#
# [English version](../../en/27_laws_revisited/27_lecture_2_backbeat_journey.ipynb)
#
# Vous avez suivi Backbeat, notre billetterie fictive, de quatre développeurs et quelques clubs à soixante personnes et des
# festivals. Ce dernier cours regarde le chemin d'en haut. Qu'est-ce qui a changé ? Qu'est-ce qui n'a **pas** changé ? Et
# surtout, que garder pour vos propres systèmes ?
#
# Plan :
# 1. Trois étapes en une image
# 2. Avant : le club et le réseau
# 3. Après : le festival
# 4. Était-ce le bon moment ?
# 5. La méthode sur une page
# 6. Quelle décision rouvrir en premier ?
# 7. Limites et perspectives
# 8. Et maintenant, s'entraîner
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 27. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat, ch27_laws as c27
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, suptitle, PRIMARY, SECONDARY, NEUTRAL, INK, BG
set_style()

# %% [markdown]
# ## 1. Trois étapes en une image

# %%
d = Diagram(14, 6.6, title=t("c27_trip_title"), subtitle=t("c27_trip_sub"), scale=0.88)
previous = None
for x, stage in zip((2.4, 7.0, 11.6), ("club", "network", "festival")):
    s = backbeat.STAGES[stage]
    d.text(x, 6.3, t("c27_st_" + stage), fontsize=13, fontweight="bold")
    context = d.box(x, 5.2, t("c27_trip_ctx", dev=s["developers"], venues=s["venues"], peak=fmt(s["peak_rps"], 0)), w=3.4,
                    h=1.4, kind="neutral")
    question = d.box(x, 3.2, t("c27_trip_q_" + stage), w=4.0, h=1.0, kind="accent")
    answer = d.box(x, 1.1, t("c27_trip_a_" + stage), w=3.4, h=1.4, kind="primary", bold=True)
    d.arrow(context, question)
    d.arrow(question, answer)
    if previous:
        d.arrow(previous, answer)
    previous = answer
d.show()

# %% [markdown]
# **Comment lire.** De haut en bas : un contexte pose une question, une architecture y répond. De gauche à droite : quand le
# contexte change, la question change, et la réponse d'hier devient le point de départ de la suivante. Aucune des trois
# architectures n'est « la bonne ». Chacune a été la moins mauvaise, un temps.
#
# Notez aussi ce que les flèches du bas ne disent pas : rien n'a été jeté. Les couches du début vivent encore **à
# l'intérieur** des modules, et les modules sont devenus des services de domaine.
#
# ## 2. Avant : le club et le réseau

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
d = Diagram(6.8, 5.4, title=t("c27_t_club"), ax=axes[0])
layers = [d.box(3.4, y, t(k), w=5.0, h=0.8, kind="primary") for y, k in
          ((4.6, "c27_l_pres"), (3.35, "c27_l_biz"), (2.1, "c27_l_data"))]
base = d.db(3.4, 0.7, t("database"), w=2.4, h=0.9)
for a, b in zip([*layers], [*layers[1:], base]):
    d.arrow(a, b)
d.check()
d = Diagram(6.8, 5.4, title=t("c27_t_network"), ax=axes[1])
catalogue = d.box(1.7, 4.6, t("c27_catalogue"), w=2.6, h=0.8, kind="primary")
sales = d.box(5.1, 4.6, t("c27_m_sales"), w=2.6, h=0.8, kind="primary")
access = d.box(1.7, 3.1, t("c27_m_access"), w=2.6, h=0.8, kind="primary")
settle = d.box(5.1, 3.1, t("c27_m_settle"), w=2.6, h=0.9, kind="primary")
base = d.db(5.1, 0.95, t("c27_schema").replace(", ", ",\n"), w=3.0, h=1.2)
plug = d.box(1.7, 1.2, t("c27_m_plug"), w=1.9, h=0.9, kind="accent")
d.arrow(sales, catalogue)
d.arrow(settle, sales)
d.arrow(access, plug)
d.arrow(settle, base)
d.check()
suptitle(fig, t("c27_two_title"), y=1.04)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Le club** ([chapitre 10](../10_layered/README.md)) range le code par rôle technique. Pour quatre personnes qui se
# parlent chaque matin, c'est lisible, rapide à livrer, peu coûteux. Le jour où une nouvelle taxe oblige à modifier les
# trois couches pour dix-huit personnes, le rangement devient un frein.
#
# **Le réseau** ([chapitre 11](../11_modular_monolith/README.md)) range le code par métier, dans un seul bloc déployé. Les
# reversements de la nuit suivent un pipeline ([chapitre 12](../12_pipeline/README.md)), et ce qui diffère d'une salle à
# l'autre devient un greffon ([chapitre 13](../13_microkernel/README.md)). (Pour rester lisible, le schéma ne montre
# qu'une partie des modules et un seul des liens vers la base.)
#
# Le gain de cette étape n'était pas technique : **les équipes ont cessé de se marcher sur les pieds**.
#
# ## 3. Après : le festival
#
# À l'étape « festival », le système a trois besoins qui ne se ressemblent pas. Le
# [chapitre 19](../19_choosing_a_style/README.md) a donc retenu trois styles, chacun là où il est utile.

# %%
d = Diagram(14, 7.0, title=t("c27_fest_title"), subtitle=t("c27_fest_sub"), scale=0.88)
d.zone(2.35, 3.3, 4.2, 5.4, t("c27_z_open"), kind="accent")
d.zone(7.05, 3.3, 4.2, 5.4, t("c27_z_core"), kind="primary")
d.zone(11.75, 3.3, 4.2, 5.4, t("c27_z_after"), kind="blue")
grid = d.box(2.35, 4.6, t("c27_grid"), w=2.4, h=1.4, kind="accent", bold=True)
catalogue = d.box(6.0, 3.0, t("c27_catalogue"), w=1.8, h=0.7, kind="primary")
sales = d.box(7.9, 4.6, t("c27_m_sales"), w=2.0, h=0.9, kind="primary", bold=True)
base = d.db(7.05, 1.4, t("database"), w=2.2, h=0.9)
d.arrow(sales, grid, t("c27_seq_confirm"), src="left", dst="right", text_offset=(0, 0.12))
d.arrow(catalogue, base)
d.arrow(sales, base)
d.arrow(grid, base, src="bottom", dst="left", ls="--")
topic = d.queue(10.75, 4.6, "", w=0.9, h=0.6)
d.arrow(sales, topic, t("c27_sold"), ls="--")
for y, k in ((5.1, "tickets"), (4.05, "notifications"), (2.95, "settlement"), (1.9, "reporting")):
    d.arrow(topic, d.box(12.85, y, t("bb_" + k), w=1.75, h=0.65, kind="blue"), src="right", dst="left", ls="--")
d.show()

# %% [markdown]
# **Comment lire.** Au centre, le socle : quelques services de domaine autour d'une base en grande partie commune
# ([chapitre 14](../14_service_based/README.md)). À gauche, la grille en mémoire qui encaisse l'ouverture des festivals
# ([chapitre 16](../16_space_based/README.md)). À droite, tout ce qui peut attendre quelques secondes après le paiement
# ([chapitre 15](../15_event_driven/README.md)).
#
# Déroulons un achat pour voir **qui attend quoi**.

# %%
s = Sequence([t("customer"), t("bb_seating"), t("c27_m_sales"), t("c27_bank"),
              t("c27_after")], title=t("c27_seq_title"), subtitle=t("c27_seq_sub"), width=12,
             kinds=["neutral", "accent", "primary", "neutral", "blue"])
s.call(0, 1, t("c27_seq_choose"))
s.reply(1, 0, t("c27_seq_held"))
s.call(0, 2, t("c27_seq_pay"))
s.call(2, 1, t("c27_seq_confirm"))
s.call(2, 3, t("c27_seq_pay"))
s.reply(3, 2, "OK")
s.send(2, 4, t("c27_seq_event"))
s.reply(2, 0, t("c27_seq_ok"))
s.gap(t("c27_seq_gap"))
s.work(4, t("c27_seq_mail"))
s.show()

# %% [markdown]
# Trois appels font attendre le client, car il a besoin de leur réponse : bloquer, confirmer, payer. Le reste ne le
# concerne plus. C'est la troisième loi en action : pas « tout synchrone » ou « tout asynchrone », mais une **frontière
# placée avec soin**.
#
# | Notion | Où elle a servi dans le voyage |
# |---|---|
# | [Caractéristiques](../04_characteristics_defined/README.md) | des mots du métier devenus des mesures : « ça doit tenir » → 6 000 requêtes/s |
# | [Connascence et couplage](../03_modularity/README.md) | décider quels modules pouvaient devenir des services |
# | [Quantum](../07_scope_of_characteristics/README.md) | voir que l'ouverture des ventes méritait son propre régime |
# | [Fonctions d'aptitude](../06_measuring_and_governing/README.md) | empêcher un module de lire les tables d'un autre, sans réunion |
# | [Risques](../22_analyzing_risk/README.md) et [décisions](../21_architectural_decisions/README.md) | accepter la grille en connaissant ses faiblesses |
#
# ## 4. Était-ce le bon moment ?
#
# Avec le recul, on est tenté de dire : « il fallait commencer directement par l'architecture finale ». Vérifions les deux
# moitiés de cette phrase. D'abord : que se serait-il passé en **gardant** l'architecture d'avant ? Faisons subir à chaque
# génération l'ouverture d'un festival : 6 000 requêtes par seconde, qui diminuent ensuite peu à peu.

# %%
s = backbeat.STAGES["festival"]
fig, ax = plt.subplots(figsize=(10.5, 4.6))
styles = {"club": (SECONDARY[600], (330, 700)), "network": (PRIMARY[500], (590, 50)), "festival": (PRIMARY[800], (150, 0.14))}
for stage, (color, spot) in styles.items():
    wait = c27.opening_wait(c27.CAPACITY[stage], s["normal_rps"], s["peak_rps"])
    ax.plot(np.maximum(wait, 0.1), color=color, lw=2.6)
    ax.text(*spot, t("c27_cap_" + stage, n=fmt(c27.CAPACITY[stage], 0)), color=color, fontsize=10.5)
ax.set_yscale("log")
ax.set_ylim(0.07, 4000)
ax.set_yticks([0.1, 1, 10, 100, 1000], ["0", "1", "10", "100", fmt(1000, 0)])
ax.set_xlabel(t("c27_wait_x"))
ax.set_ylabel(t("c27_wait_y"))
title(ax, t("c27_wait_title"), t("c27_wait_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec la capacité du réseau, l'attente monte à plus de **3 minutes** (203 s). Avec celle du club, elle dépasse
# **30 minutes**, et la file ne s'est toujours pas vidée un quart d'heure plus tard. Rester n'était donc pas une option.
# Chacune des deux tenait pourtant sans attente le pic de **sa propre** étape (40 et 600 requêtes par seconde).
# (Capacités inventées, à l'ordre de grandeur plausible. Le modèle suppose des clients d'une patience infinie : en vrai, ils
# abandonnent ou, pire, rechargent la page et ajoutent de la charge.)
#
# Fallait-il alors commencer par la fin ? Reprenons la méthode du chapitre 19 : combien d'**étoiles manquent** à chaque
# architecture par rapport aux besoins moteurs de chaque étape, et à quel coût ?

# %%
fit = c27.stage_fit()
names, stages = ["layered", "modular_monolith", "hybrid", "microservices"], ["club", "network", "festival"]
gaps = np.array([[fit[n, s][0] for s in stages] for n in names])
fig, ax = plt.subplots(figsize=(9.6, 4.6))
ax.imshow(np.minimum(gaps, 10), cmap=plt.matplotlib.colors.LinearSegmentedColormap.from_list(
    "gap", [PRIMARY[200], SECONDARY[100], SECONDARY[600]]), aspect="auto")
for i, n in enumerate(names):
    for j, s in enumerate(stages):
        ax.text(j, i, t("c27_fit_cell", m=gaps[i, j], c=fit[n, s][1]), ha="center", va="center", fontsize=11,
                color=BG if gaps[i, j] >= 10 else INK)
ax.set_xticks(range(3), [t("c27_st_" + s) for s in stages])
ax.set_yticks(range(4), [t("c27_a_hybrid") if n == "hybrid" else t("style_" + n) for n in names])
ax.grid(False)
ax.tick_params(length=0)
title(ax, t("c27_fit_title"), t("c27_fit_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Lisez par colonne.
#
# - **Club** : les deux monolithes suffisent, pour un coût de 1. L'hybride et les microservices seraient plus chers *et*
#   moins adaptés, car il leur manque de la **simplicité**, le premier besoin d'une équipe de quatre.
# - **Réseau** : seul le monolithe modulaire ne manque de rien.
# - **Festival** : les monolithes décrochent. L'hybride couvre tous les besoins moteurs. Les microservices partout sont tout
#   près (4 étoiles manquantes, sur l'ouverture des ventes), avec un coût de 5 au lieu de 4.
#
# *Honnêteté.* À l'étape « festival », les besoins de trois groupes s'additionnent : on ne peut donc pas comparer les nombres
# d'une colonne à l'autre. Le coût affiché pour l'hybride est celui de son style le plus cher ; vivre avec trois styles a
# aussi un prix, absent du calcul. Et l'hybride a été **choisi avec ces mêmes notes** : son zéro n'est pas une preuve
# indépendante. Une équipe déjà à l'aise avec les microservices pourrait trancher autrement sans se tromper.
#
# > **Le bon moment** n'est ni « le plus tôt possible » ni « quand tout brûle ». C'est quand un signal mesuré approche du
# > seuil que l'on avait écrit. D'où l'importance de l'écrire.
#
# ## 5. La méthode sur une page
#
# L'architecture a changé à chaque étape. La façon de la trouver, jamais.

# %%
d = Diagram(13, 6.4, title=t("c27_cyc_title"), subtitle=t("c27_cyc_sub"), scale=0.9)
spots = [(2.2, 5.3), (6.5, 5.3), (10.8, 5.3), (10.8, 1.1), (6.5, 1.1), (2.2, 1.1)]
kinds = ["accent", "primary", "primary", "blue", "blue", "teal"]
steps = [d.box(x, y, t(f"c27_cyc_{i}"), w=3.3, h=1.1, kind=k) for i, ((x, y), k) in enumerate(zip(spots, kinds))]
for i in range(6):
    d.arrow(steps[i], steps[(i + 1) % 6])
d.box(6.5, 3.2, t("c27_cyc_mid"), w=3.6, h=1.4, kind="dark", bold=True)
d.show()

# %% [markdown]
# Si vous ne deviez garder qu'une page du livre, gardez celle-ci. Quelques points d'attention, tirés du voyage :
#
# | Étape | L'erreur fréquente | Le bon réflexe |
# |---|---|---|
# | Écouter | tout noter comme « critique » | trois caractéristiques motrices, pas dix |
# | Composants | une entité, un composant | partir des actions des utilisateurs |
# | Style | choisir pour tout le système | choisir par groupe de besoins |
# | Écrire | décrire la solution | décrire les options **écartées** |
# | Convaincre | imposer | montrer un chiffre, ou un essai |
# | Contrôler | un audit par an | un test automatique à chaque livraison |
#
# ## 6. Quelle décision rouvrir en premier ?
#
# Chaque décision repose sur une hypothèse. Le second corollaire demande de la surveiller. Backbeat a donc noté, pour cinq
# hypothèses, la valeur actuelle, la croissance observée et le **seuil** au-delà duquel on se remet autour de la table. À
# croissance constante, une valeur $v$ qui augmente d'un facteur $g$ par an atteint le seuil $s$ après
#
# $$
# \text{mois} = 12 \times \frac{\ln(s / v)}{\ln g}
# $$

# %%
months = {k: c27.months_before_review(*v) for k, v in c27.ASSUMPTIONS.items()}
order = sorted(months, key=months.get, reverse=True)
fig, ax = plt.subplots(figsize=(10.5, 4.6))
for i, k in enumerate(order):
    now, _, limit = c27.ASSUMPTIONS[k]
    share = 100 * now / limit
    ax.barh(i, 100, 0.5, color=NEUTRAL[200])
    ax.barh(i, share, 0.5, color=SECONDARY[600] if months[k] < 30 else PRIMARY[500])
    ax.text(share - 1.5, i, fmt(now / limit, 0, pct=True), ha="right", va="center", color=BG, fontsize=10.5, fontweight="bold")
    ax.text(102, i, t("c27_rev_left", n=fmt(months[k], 0)), va="center", fontsize=11)
ax.set_yticks(range(5), [t("c27_r_" + k) for k in order])
ax.set_xlim(0, 115)
ax.set_xticks([0, 25, 50, 75, 100])
ax.grid(axis="y", visible=False)
title(ax, t("c27_rev_title"), t("c27_rev_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** L'hypothèse la plus proche de son seuil est bien la première à rouvrir : les livraisons, dans 25 mois. Mais
# regardez la deuxième. Les modifications du schéma commun n'en sont qu'à **40 %** du seuil, et pourtant elles l'atteindront
# dans 27 mois, avant le pic de charge qui en est déjà à 75 %. Un niveau rassurant peut cacher une pente raide. *Surveillez
# aussi la vitesse.*
#
# Un tableau de seuils ne remplace pas le jugement. Une croissance n'est jamais constante, et les vraies surprises (un rachat,
# une loi, un concurrent) n'ont pas de barre dans la figure. Backbeat relit donc ses hypothèses deux fois par an, et à chaque
# événement important.
#
# ## 7. Limites et perspectives
#
# **Ce que notre fil rouge ne montre pas.** Backbeat est une fiction bien rangée. Dans la vraie vie, les chiffres manquent,
# le code ancien résiste, des personnes clés partent, et une partie des décisions se prend dans l'urgence. Nos simulations sont
# des loupes : elles grossissent un mécanisme et ignorent le reste.
#
# **Des directions à explorer :**
#
# - **L'architecture évolutive.** Prévoir le changement plutôt que l'état final : des fonctions d'aptitude partout, des
#   décisions réversibles d'abord.
# - **Les plateformes internes.** Offrir aux équipes un chemin tout tracé (déploiement, surveillance, sécurité) réduit le coût
#   des styles distribués. Leur prix : une équipe de plus, et un nouveau point commun à tous.
# - **Les données et l'IA.** Elles ajoutent des besoins nouveaux : des réponses qui ne sont pas toujours identiques, des coûts
#   à l'usage, des données à gouverner. Un assistant peut proposer des options ou relire un ADR ; il ne connaît ni votre
#   contexte complet, ni vos contraintes politiques. La loi sur le pourquoi s'applique aussi à ses suggestions.
# - **Les intersections.** Le [chapitre 26](../26_architectural_intersections/README.md) l'a montré : une architecture juste,
#   mais désalignée de l'infrastructure, des données ou de l'organisation, échoue quand même.
#
# ## 8. Et maintenant, s'entraîner
#
# Le livre se termine sur un conseil simple : **pratiquer**. On devient architecte en concevant des architectures, or on en
# conçoit peu dans une carrière. Il faut donc créer les occasions. Une étude de cas (*kata*) n'a pas de corrigé, seulement
# des compromis plus ou moins bien expliqués.
#
# | Rythme | Exercice | Ce qu'il muscle |
# |---|---|---|
# | 20 minutes par jour | lire hors de son domaine | la largeur ([chapitre 2](../02_architectural_thinking/README.md)) |
# | une fois par semaine | une décision du passé, réécrite en ADR | le pourquoi |
# | une fois par mois | un kata à trois ou quatre, puis présentation croisée | les compromis, la communication |
# | deux fois par an | son radar personnel : adopter, essayer, évaluer, éviter | la veille |
# | une fois par an | relire ses anciens ADR : qu'est-ce qui a vieilli ? | l'humilité |
#
# **Des lectures pour continuer :**
#
# - *Software Architecture: The Hard Parts*, de Neal Ford, Mark Richards, Pramod Sadalage et Zhamak Dehghani : les compromis
#   des systèmes distribués, en profondeur ;
# - *Building Evolutionary Architectures*, de Neal Ford, Rebecca Parsons, Patrick Kua (et Pramod Sadalage pour la 2e édition) :
#   les fonctions d'aptitude ;
# - *Domain-Driven Design*, d'Eric Evans : trouver les frontières du métier ;
# - *Designing Data-Intensive Applications*, de Martin Kleppmann : ce qui se passe vraiment sous les bases de données ;
# - *Release It!*, de Michael Nygard : survivre aux pannes ;
# - *Team Topologies*, de Matthew Skelton et Manuel Pais : les équipes comme matériau d'architecture.
#
# > **À retenir.** Backbeat a connu trois architectures, et une seule méthode : écouter, découper, choisir par
# > besoin, écrire le pourquoi, contrôler, recommencer. Une bonne architecture n'est pas celle qui dure toujours. C'est celle
# > dont on sait dire **pourquoi elle est là, et ce qui la ferait partir**.
#
# **Suite :** les [exercices](27_exercises.ipynb), dont un dernier kata complet. Puis, à vous de jouer.
