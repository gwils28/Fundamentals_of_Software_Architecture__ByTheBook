# %% [markdown]
# # Chapitre 9 - Cours 2 : les illusions de l'informatique distribuée
#
# [English version](../../en/09_style_foundations/09_lecture_2_distributed_fallacies.ipynb)
#
# Les styles se divisent en deux familles : ceux qui se déploient d'un seul bloc, et ceux qui se répartissent sur
# plusieurs machines. La seconde famille promet beaucoup. Elle repose aussi sur un réseau, et le réseau trahit. Dès 1994,
# L. Peter Deutsch et ses collègues de Sun Microsystems ont dressé la liste des croyances fausses à son sujet. Nous
# allons les mettre à l'épreuve **une par une**, avec une petite expérience ou un schéma pour chacune.
#
# Plan :
# 1. Monolithique ou distribué
# 2. Les huit illusions classiques
# 3. Trois illusions de plus
# 4. Quand distribuer malgré tout
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 9. Les textes,
# figures, données et simulations de ce notebook sont originaux. Tous les chiffres sont inventés, sauf mention
# contraire.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
from archkit import backbeat
from archkit import ch09_foundations as c9
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, annotate_bars, GREEN, BLUE, AMBER, PLUM, RED, PRIMARY, SECONDARY, NEUTRAL
set_style()

# %% [markdown]
# ## 1. Monolithique ou distribué
#
# Une architecture est **monolithique** quand tout le code se déploie en une seule unité, **distribuée** quand plusieurs
# unités se parlent par le réseau. Le livre classe ainsi ses styles :
#
# | Monolithiques | Distribués |
# |---|---|
# | en couches (ch. 10), monolithe modulaire (11), pipeline (12), micronoyau (13) | basé sur des services (14), piloté par les événements (15), basé sur l'espace (16), SOA (17), microservices (18) |

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.6, 4))
names = ["orders", "seating", "payments", "tickets"]
spots = [(1.8, 2.9), (4.9, 2.9), (1.8, 1.2), (4.9, 1.2)]
for ax, distributed in zip(axes, (False, True)):
    d = Diagram(6.7, 4, title=t("c9_dist" if distributed else "c9_mono"), ax=ax)
    if not distributed:
        d.zone(3.35, 2.05, 6.2, 3.2, kind="primary")
    boxes = {}
    for k, (x, y) in zip(names, spots):
        if distributed:
            d.zone(x, y, 2.5, 1.35, kind="blue")
        boxes[k] = d.box(x, y, t("bb_" + k), w=1.9, h=0.75, kind="blue" if distributed else "primary")
    for k in names[1:]:
        d.arrow(boxes["orders"], boxes[k], color=RED if distributed else None, lw=2.4 if distributed else 1.4)
    d.text(3.35, 0.18, t("c9_two_dist" if distributed else "c9_two_mono"), fontsize=9.5)
    d.check()
suptitle(fig, t("c9_two_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Chaque flèche rouge était un appel de fonction. C'est maintenant un voyage. Tout ce qui suit parle de ces flèches.
#
# ## 2. Les huit illusions classiques
#
# ### Illusion n° 1 : le réseau est fiable
#
# **Expérience.** Chaque appel distant réussit 99,9 % du temps. C'est excellent. Mais une demande en enchaîne plusieurs,
# et **tous** doivent réussir. Un nouvel essai arrange-t-il tout ?

# %%
calls = np.arange(1, 41)
cases = [c9.pay_over_network(np.random.default_rng(1), retry=r, idempotent=i) for r, i in ((False, False), (True, False), (True, True))]
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.4))
axes[0].plot(calls, 100 * c9.success_rate(calls), color=RED)
axes[0].plot(calls, 100 * c9.success_rate(calls, retries=1), color=GREEN)
axes[0].text(29, 96.4, t("c9_rel_no"), color=RED, ha="right", fontsize=10)
axes[0].text(29, 99.6, t("c9_rel_yes"), color=GREEN, ha="right", fontsize=10)
axes[0].set_xlabel(t("c9_rel_x"))
axes[0].set_ylim(95.5, 100.2)
title(axes[0], t("c9_rel_l"), t("c9_rel_ls"))
x = np.arange(3)
never = axes[1].bar(x - 0.2, [c[0] for c in cases], 0.38, color=AMBER, label=t("c9_rel_never"))
twice = axes[1].bar(x + 0.2, [c[2] for c in cases], 0.38, color=RED, label=t("c9_rel_twice"))
for bars in (never, twice):
    annotate_bars(axes[1], bars, "{:,.0f}")
axes[1].set_xticks(x, [t(f"c9_rel_b{i}") for i in range(3)])
axes[1].set_ylim(0, 1350)
axes[1].grid(axis="x", visible=False)
axes[1].legend(loc="upper right", ncols=2)
title(axes[1], t("c9_rel_r"), t("c9_rel_rs"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche : avec 10 appels, 99 % des demandes réussissent ; avec 30, 97 %. Soit 3 clients sur 100 qui
# échouent alors que chaque pièce est « excellente ». Un seul nouvel essai corrige presque tout.
#
# À droite, le piège. Quand la réponse ne revient pas, l'appelant ignore si la demande s'est perdue **à l'aller**
# (rien n'est fait) ou **au retour** (tout est fait). S'il réessaie, 987 clients sur 100 000 sont débités deux fois. S'il
# ne réessaie pas, 1 020 ne sont pas débités, et à peu près autant l'ont été sans que Backbeat le sache. La solution est de joindre
# un **numéro unique** à chaque paiement : la banque reconnaît une demande déjà traitée et ne la rejoue pas. On dit que
# l'opération est **idempotente**.
#
# > **Réflexe.** Pour chaque appel distant : quel délai d'attente ? combien de nouveaux essais ? que se passe-t-il s'il
# > arrive deux fois ?
#
# ### Illusion n° 2 : la latence est nulle
#
# Un appel de fonction se compte en nanosecondes, un appel réseau en millisecondes. Mais la moyenne ne dit pas tout.
#
# **Expérience.** Un appel dure 20 ms en moyenne. Un sur cent tombe sur un moment difficile et dure 400 ms.

# %%
lengths = np.arange(1, 13)
runs = {n: 1000 * c9.chain_latency(n, np.random.default_rng(2)) for n in lengths}
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.4))
for q, color, x, y in ((50, GREEN, 9, 210), (95, AMBER, 12, 480), (99, RED, 9, 690)):
    axes[0].plot(lengths, [np.percentile(runs[n], q) for n in lengths], color=color, marker="o")
    axes[0].text(x, y, t("c9_lat_med") if q == 50 else t("c9_lat_p", p=q), color=color, ha="right", va="bottom", fontsize=10)
axes[0].set_ylim(0, 1000)
axes[0].set_xlabel(t("c9_lat_x"))
title(axes[0], t("c9_lat_l"), t("c9_lat_ls"))
weights = np.full(len(runs[10]), 100 / len(runs[10]))
axes[1].hist(runs[10], bins=np.arange(0, 1101, 20), weights=weights, color=PRIMARY[400])
axes[1].set_xlabel(t("c9_lat_rx"))
axes[1].set_ylabel(t("c9_lat_ry"))
title(axes[1], t("c9_lat_r"), t("c9_lat_rs"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Pour dix appels, la médiane est de 202 ms : le tableau de bord est au vert. Mais le 95e centile atteint
# 576 ms. Un appel sur cent est lent, mais une **chaîne** de dix a presque une chance sur dix d'en contenir un :
# $1 - 0{,}99^{10} \approx 9{,}6\,\%$. Plus on découpe finement, plus l'exception devient ordinaire.
#
# > **Réflexe.** Avant de choisir un style distribué, connaître la latence de *son* réseau, et regarder le 95e et le 99e
# > centile, pas la moyenne.
#
# ### Illusion n° 3 : la bande passante est infinie
#
# *Notifications* a besoin du nom de la salle et de la ville pour écrire un e-mail. Il appelle *Catalogue*, qui renvoie...
# toute la fiche de la salle, plan des 800 sièges compris. Ce gaspillage a un nom : le **couplage par tampon** (*stamp
# coupling*). On reçoit une structure entière dont on utilise deux champs.
#
# **Expérience.** Construisons la fiche et mesurons-la vraiment, en octets de JSON.

# %%
profile = c9.venue_profile()
views = {"c9_band_full": profile, "c9_band_nomap": {k: v for k, v in profile.items() if k != "seat_map"},
         "c9_band_two": c9.select(profile, ["name", "city"])}
sizes = [c9.payload_bytes(v) for v in views.values()]
mbit = [8 * s * 600 / 1e6 for s in sizes]
fig, ax = plt.subplots(figsize=(9, 4.4))
bars = ax.bar([t(k, n=fmt(s, 0)) for k, s in zip(views, sizes)], mbit, color=[RED, AMBER, GREEN], width=0.55)
for bar, v in zip(bars, mbit):
    ax.text(bar.get_x() + bar.get_width() / 2, v * 1.15, fmt(v, 1), ha="center", fontsize=10)
ax.axhline(100, color=NEUTRAL[500], ls="--", lw=1.3)
ax.text(2.35, 112, t("c9_band_link"), ha="right", fontsize=9)
ax.set_yscale("log")
ax.set_ylim(0.05, 1200)
ax.set_yticks([0.1, 1, 10, 100, 1000], [fmt(0.1, 1), "1", "10", "100", fmt(1000, 0)])
ax.set_ylabel(t("c9_band_y"))
ax.grid(axis="x", visible=False)
title(ax, t("c9_band_title"), t("c9_band_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La fiche pèse environ 62 000 octets, les deux champs utiles 39. À 600 demandes par seconde, l'ouverture
# d'un festival exige près de 300 Mbit/s, trois fois ce que peut porter le lien, pour transporter un nom et une ville.
# Rapport : environ 1 600.
#
# Le gaspillage n'est pas qu'une question de débit. *Notifications* dépend désormais de 9 champs : si le format du plan
# de salle change, il risque de tomber en panne pour une donnée qu'il n'utilise pas.
#
# | Remède | Idée | Prix à payer |
# |---|---|---|
# | Point d'accès dédié | `/venues/4812/name` | un point d'accès par besoin |
# | Sélection de champs | `?fields=name,city` | le serveur doit savoir filtrer |
# | GraphQL | l'appelant écrit la requête exacte | un outil de plus, des requêtes difficiles à prévoir |
# | Contrats pilotés par le consommateur | chaque appelant déclare et teste ses champs | une discipline commune |
# | Données dans le message | l'événement contient déjà nom et ville | une copie qui peut vieillir |
#
# ### Illusion n° 4 : le réseau est sûr
#
# Dans un monolithe, un appel de *Commandes* à *Paiements* ne sort jamais du processus : personne ne peut l'écouter ni
# l'imiter. Transformons chaque module en service.

# %%
modules = backbeat.graph()
pos = {"orders": (0, 1.7), "reporting": (-2.8, 1.9), "settlement": (-2.8, 0.1), "payments": (-1.9, -1.7),
       "tickets": (2.8, 1.5), "notifications": (2.8, -0.4), "pricing": (1.6, -0.5), "seating": (-0.5, -0.5),
       "catalogue": (0.6, -2.1)}
fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
for ax, distributed in zip(axes, (False, True)):
    links = list(modules.edges)
    nx.draw_networkx_edges(modules, pos, ax=ax, node_size=2700, edge_color=NEUTRAL[400], width=1.4)
    nx.draw_networkx_nodes(modules, pos, ax=ax, node_size=2700, node_color="#C4D5E8" if distributed else PRIMARY[200])
    doors = [((pos[a][0] + pos[b][0]) / 2, (pos[a][1] + pos[b][1]) / 2) for a, b in links] if distributed else []
    doors.append((0, 2.6 if not distributed else 2.8))
    ax.annotate("", (0, 2.22), (0, 3.4), arrowprops=dict(arrowstyle="-|>", color=NEUTRAL[600]))
    ax.scatter(*zip(*doors), s=150, marker="s", color=SECONDARY[500], edgecolors=SECONDARY[800], zorder=5)
    if not distributed:
        ax.add_patch(plt.Rectangle((-3.6, -2.9), 7.2, 5.5, fc="none", ec=PRIMARY[600], lw=2))
    for n in modules:
        ax.text(*pos[n], t("bb_" + n), ha="center", va="center", fontsize=8, fontweight="bold")
    ax.set_xlim(-3.8, 3.8)
    ax.set_ylim(-3.1, 3.6)
    ax.axis("off")
    title(ax, t("c9_sec_dist" if distributed else "c9_sec_mono", n=len(doors)))
suptitle(fig, t("c9_sec_title"), t("c9_sec_sub"))
fig.tight_layout(rect=(0, 0, 1, 0.95))
plt.show()

# %% [markdown]
# **Lecture.** Une porte devient treize : l'entrée publique et les douze appels internes. Chacune demande trois réponses :
# *qui* appelle, en a-t-il le *droit*, et peut-on *lire* ce qui circule ? Le pare-feu extérieur ne suffit pas : un intrus
# qui prend le contrôle de *Notifications* se trouve déjà à l'intérieur.
#
# L'approche dite **« zero trust »** en tire la conséquence : aucun appel n'est cru parce qu'il vient du réseau interne.
# Elle coûte du calcul (chiffrer, vérifier) et de l'exploitation (renouveler les certificats). Un *service mesh* peut
# s'en charger à la place des développeurs, au prix d'une pièce de plus.
#
# ### Illusion n° 5 : la topologie ne change jamais
#
# **Expérience.** Un appel entre deux services dure 80 ms en moyenne. L'équipe a fixé un délai d'attente de 200 ms,
# confortable. La nuit du septième jour, une équipe réseau que personne ne connaît dévie un lien : 70 ms de plus.

# %%
share = 100 * c9.timeouts_after_change(np.random.default_rng(3))
fig, ax = plt.subplots(figsize=(9.5, 4))
ax.bar(np.arange(1, 15), share, color=[GREEN] * 7 + [RED] * 7, width=0.7)
ax.set_xticks(range(1, 15))
ax.set_ylim(0, 11)
ax.grid(axis="x", visible=False)
ax.set_xlabel(t("c9_top_x"))
ax.set_ylabel(t("c9_top_y"))
ax.annotate(t("c9_top_note"), (7.5, 6.5), xytext=(4.0, 8), ha="center", fontsize=9.5,
            arrowprops=dict(arrowstyle="-|>", color=NEUTRAL[600]))
title(ax, t("c9_top_title"), t("c9_top_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Les abandons passent d'environ 1 % à 9 % des appels. Aucun code n'a changé, et l'enquête commencera
# pourtant par « qui a livré quelque chose ? ». Le délai de 200 ms contenait une hypothèse cachée sur le réseau.
#
# > **Réflexe.** Écrire cette hypothèse à côté du réglage, surveiller la latence *entre* services, et se faire prévenir
# > des changements d'infrastructure. Mais par qui, au juste ?
#
# ### Illusions n° 6 et n° 8 : un seul administrateur, un réseau homogène
#
# Suivons un paiement, du téléphone du client jusqu'à la banque.

# %%
d = Diagram(13, 4.6, title=t("c9_path_title"), subtitle=t("c9_path_sub"), scale=0.92)
kinds = {"primary": PRIMARY, "accent": SECONDARY}
for i, (segment, owner, mtu) in enumerate(c9.PATH):
    x, h = 1.4 + 2.55 * i, 1.5 if mtu == 1500 else 1.05
    kind = "primary" if mtu == 1500 else "accent"
    d.box(x, 2.9, fmt(mtu, 0), w=2.5, h=h, kind=kind, fontsize=13, bold=True)
    d.text(x, 4.1, t("c9_p_" + segment), fontsize=10, fontweight="bold")
    d.person(x, 1.3, t("c9_o_" + owner), kind="blue", fontsize=9.5)
d.show()
wide, narrow = (min(m, 1500) - c9.HEADERS for m in (1500, min(p[2] for p in c9.PATH)))
size = c9.payload_bytes(profile)
print(t("c9_path_print", a=fmt(wide, 0), b=fmt(narrow, 0), c=-(-size // wide), d=-(-size // narrow)))

# %% [markdown]
# **Lecture, les responsables.** Cinq segments, cinq personnes différentes. L'une d'elles est le client lui-même,
# une autre ne répond qu'aux tickets. « Demander à l'administrateur réseau » n'a pas de sens : **il y en a plusieurs, et
# aucun ne voit l'ensemble**. Dans un monolithe, la même conversation a lieu entre deux collègues.
#
# **Lecture, l'hétérogénéité.** Les réseaux acceptent des paquets d'une taille maximale. Le tunnel chiffré ajoute sa
# propre enveloppe : il reste moins de place. Un petit message passe, un gros peut être bloqué si un équipement oublie
# de signaler la limite. Le symptôme est déroutant : *les petites commandes fonctionnent, les grosses se figent*. Les
# standards ont beaucoup réduit ces surprises, mais toutes les combinaisons de matériels n'ont pas été testées ensemble.
#
# > **Réflexe.** Tenir à jour la liste des segments traversés, avec un contact pour chacun, et tester avec des messages de
# > taille réelle.
#
# ### Illusion n° 7 : le transport ne coûte rien
#
# Il ne s'agit pas de temps, mais **d'argent**.

# %%
counts = [1, 3, 5, 9]
bills = [c9.monthly_cost(n) for n in counts]
fig, ax = plt.subplots(figsize=(9.5, 4.6))
bottom = np.zeros(len(counts))
for item, color in zip(["servers", "databases", "network", "tracing"], [GREEN, BLUE, AMBER, PLUM]):
    values = np.array([b[item] for b in bills], float)
    ax.bar(range(len(counts)), values, 0.55, bottom=bottom, color=color, label=t("c9_cost_" + item))
    bottom += values
for i, total in enumerate(bottom):
    ax.text(i, total + 60, fmt(total, 0) + " €", ha="center", fontsize=10.5, fontweight="bold")
ax.set_xticks(range(len(counts)), [t("c9_cost_1")] + [t("c9_cost_n", n=n) for n in counts[1:]])
ax.set_ylim(0, 4000)
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left")
title(ax, t("c9_cost_title"), t("c9_cost_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Les prix sont inventés, la structure ne l'est pas. Le passage à trois services coûte 620 euros de plus par
# mois. Le calcul lui-même n'y est presque pour rien : ce sont les bases séparées, la passerelle, la messagerie et la
# surveillance. Ensuite, chaque service ajoute sa part, à peu près constante. Et l'essentiel n'est pas sur la figure : le
# temps des personnes qui exploitent tout cela.
#
# **À nuancer.** Si une seule petite partie du système subit les pics, la distribuer permet de ne renforcer qu'elle.
# L'économie peut alors dépasser le surcoût (chapitres 14 et 16).
#
# ## 3. Trois illusions de plus
#
# Richards et Ford ajoutent à la liste trois croyances apprises sur le terrain.
#
# ### Illusion n° 9 : gérer les versions est facile
#
# *Commandes* change le format de ses messages. Douze consommateurs le lisent. On publie donc une version 2 et l'on garde
# la version 1 « le temps que tout le monde migre ».
#
# **Expérience.** Une nouvelle version tous les 4 mois. Chaque consommateur migre quand il trouve le temps, en 6 mois en
# moyenne.

# %%
free, bounded = (c9.versions_alive(np.random.default_rng(6), max_age=age) for age in (None, 6))
fig, ax = plt.subplots(figsize=(9.5, 4))
ax.step(range(48), free, color=RED, where="post")
ax.step(range(48), bounded, color=GREEN, where="post")
ax.text(23, 6.3, t("c9_ver_free"), color=RED, ha="right", fontsize=10)
ax.text(47, 1.35, t("c9_ver_end"), color=GREEN, ha="right", fontsize=10)
ax.set_ylim(0, 7)
ax.set_xlabel(t("c9_ver_x"))
ax.set_ylabel(t("c9_ver_y"))
title(ax, t("c9_ver_title"), t("c9_ver_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Sans date limite, Backbeat maintient en permanence **4 à 6 versions** du même message, avec leurs tests et
# leurs bugs. Une fin de support au bout de 6 mois ramène ce nombre à 2 ou 3. Son prix est politique : il faudra un jour
# couper un consommateur en retard, et assumer l'incident.
#
# Les vraies questions sont donc d'organisation : une version par service ou pour tout le système ? combien à la fois ?
# qui décide d'en arrêter une ? *Alternative* : n'ajouter que des champs facultatifs, sans jamais en retirer ni en
# renommer, et demander aux lecteurs d'ignorer ce qu'ils ne connaissent pas. On évite ainsi la plupart des nouvelles
# versions.
#
# ### Illusion n° 10 : une compensation fonctionne toujours
#
# Dans un monolithe, si l'émission du billet échoue, la base annule tout. Entre services, on ne peut pas : la carte est
# déjà débitée. On exécute alors une opération inverse, une **compensation** : rembourser. Et si le remboursement échoue
# aussi ?
#
# **Expérience.** Sur un million de commandes, 1 % échouent à l'émission et doivent être remboursées. Un remboursement
# échoue par hasard 5 fois sur 100. De plus, dans 5 % des cas, la banque est en panne, pour 10 minutes en moyenne.

# %%
fast, slow = [1] * 4, [60, 240, 960, 3840]
series = {name: [c9.stuck_orders(np.random.default_rng(8), waits[:n])[1] for n in range(5)]
          for name, waits in (("c9_comp_fast", fast), ("c9_comp_slow", slow))}
fig, ax = plt.subplots(figsize=(9.5, 4.4))
for (name, values), color, spot in zip(series.items(), (RED, GREEN), ((3.95, 500), (1.9, 170))):
    ax.plot(range(5), values, color=color, marker="o")
    ax.text(*spot, t(name), color=color, ha="right", fontsize=10)
for n, v in enumerate(series["c9_comp_slow"]):
    ax.annotate(fmt(v, 0), (n, v), xytext=(12, 4) if n == 4 else (-6, -15), textcoords="offset points", ha="center", fontsize=9.5)
ax.set_xticks(range(5))
ax.set_ylim(-60, 1000)
ax.set_xlabel(t("c9_comp_x"))
title(ax, t("c9_comp_title"), t("c9_comp_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Sans nouvel essai, 916 clients ont payé, n'ont pas de billet et ne sont pas remboursés. Réessayer toutes
# les secondes corrige les échecs dus au hasard, puis **plafonne à 434** : la banque est toujours en panne. En espaçant
# de plus en plus les essais, on descend à 9. Pas à zéro.
#
# Il reste donc toujours une question : **qui s'occupe des 9 derniers ?** Une liste d'attente relue par une personne, une
# alerte, une procédure écrite. Un schéma d'architecture qui montre la compensation sans montrer son échec est incomplet.
#
# ### Illusion n° 11 : l'observabilité est facultative
#
# Dans un monolithe, un journal unique raconte l'histoire dans l'ordre. Dans un système distribué, chaque service tient le
# sien. Trois clients achètent presque en même temps, et l'un d'eux se plaint d'une lenteur.

# %%
events = c9.traces(np.random.default_rng(1))
rows = [s for s, _ in c9.STEPS]
colors = [GREEN, RED, BLUE]
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
for r, service, start, end in events:
    y = len(rows) - 1 - rows.index(service)
    axes[0].scatter([start, end], [y, y], s=32, color=NEUTRAL[500], zorder=3)
    axes[1].barh(y + 0.25 - 0.25 * r, end - start, 0.22, left=start, color=colors[r], zorder=3)
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colors]
axes[1].legend(handles, [t("c9_obs_req", n=n) for n in (1, 2, 3)], loc="upper right")
axes[0].set_yticks(range(len(rows)), [t("bb_" + s) for s in rows[::-1]])
for ax, name in zip(axes, ("c9_obs_l", "c9_obs_r")):
    ax.set_xlabel(t("c9_obs_x"))
    title(ax, t(name))
suptitle(fig, t("c9_obs_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, chaque point est une ligne de journal, début ou fin d'un travail. Où est le problème ? Impossible
# à dire : rien ne relie les points entre eux. À droite, les mêmes informations, plus **un seul champ** : un identifiant
# créé à l'entrée et transmis à chaque appel. L'achat 2 a perdu 380 ms dans *Placement*, et tout le reste a suivi.
#
# Cet identifiant s'appelle un *identifiant de corrélation*, et la figure de droite une **trace distribuée**. Le standard
# ouvert OpenTelemetry permet de la produire sans dépendre d'un fournisseur. L'ajouter dès le premier service coûte peu ;
# l'ajouter au vingtième, un soir de panne, coûte très cher.
#
# ## 4. Quand distribuer malgré tout
#
# Après onze mauvaises nouvelles, faut-il renoncer ? Non. Un monolithe a aussi ses limites : il se renforce d'un bloc,
# tombe d'un bloc, se déploie d'un bloc. Le tableau suivant aide à décider.
#
# | Bonnes raisons de distribuer | Mauvaises raisons |
# |---|---|
# | une partie doit absorber 100 fois plus de charge que les autres | « tout le monde le fait » |
# | une panne d'un domaine ne doit pas arrêter les autres | le code est en désordre (il le sera aussi à distance) |
# | plusieurs équipes se bloquent à chaque livraison | on espère aller plus vite avec 4 développeurs |
# | des contraintes de sécurité ou de pays imposent une séparation | on veut essayer un outil |
#
# | Illusion | Ce qu'il faut prévoir |
# |---|---|
# | 1. fiable | délais d'attente, nouveaux essais, idempotence, disjoncteurs |
# | 2. sans latence | budget de temps, centiles, moins d'allers-retours |
# | 3. bande infinie | contrats réduits aux champs utiles |
# | 4. sûr | identité et chiffrement pour chaque appel |
# | 5. figé | hypothèses écrites, surveillance de la latence |
# | 6. un administrateur | une carte des responsables |
# | 7. gratuit | un budget d'infrastructure et de personnes |
# | 8. homogène | des tests sur le vrai chemin |
# | 9. versions faciles | une politique de fin de support |
# | 10. compensation sûre | une procédure pour l'échec de l'échec |
# | 11. observabilité facultative | un identifiant propagé dès le premier jour |
#
# **Perspective.** Les plateformes de cloud prennent en charge une partie de cette liste : nouveaux essais, chiffrement,
# traces. Elles cachent les illusions, elles ne les suppriment pas. Et il existe des positions intermédiaires : quelques
# gros services (chapitre 14) paient beaucoup moins cher que des dizaines de petits. Encore une gamme, pas un
# interrupteur.
#
# > **À retenir.** Distribuer, c'est remplacer des appels sûrs, rapides et gratuits par des appels qui ne sont ni l'un, ni
# > l'autre, ni le troisième. Les onze illusions ne disent pas « ne le faites pas ». Elles disent : *voici la facture,
# > vérifiez que le gain la justifie*.
#
# **Suite :** [exercices](09_exercises.ipynb), puis [chapitre 10, l'architecture en couches](../10_layered/README.md).
