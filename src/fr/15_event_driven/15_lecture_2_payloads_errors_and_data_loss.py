# %% [markdown]
# # Chapitre 15 - Cours 2 : contenu des événements, erreurs et pertes
#
# [English version](../../en/15_event_driven/15_lecture_2_payloads_errors_and_data_loss.ipynb)
#
# Dans le [cours 1](15_lecture_1_events_and_topology.ipynb), un événement était un simple nom sur une flèche.
# Il faut maintenant décider ce qu'il **contient**, combien on en **publie**, que faire quand le traitement
# **échoue**, et comment garantir qu'aucun ne **disparaît**. Ce sont les quatre questions qui séparent une belle
# démonstration d'un système en production.
#
# Plan :
# 1. Clé seule ou données complètes ?
# 2. Ce que coûte chaque choix : volume, base, fraîcheur
# 3. L'événement anémique
# 4. Ni trop gros, ni trop fins : la nuée de moucherons
# 5. Traiter les erreurs sans bloquer la file
# 6. Ne perdre aucun événement
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 15. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch15_event_driven as c15
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, annotate_bars, GREEN, BLUE, AMBER, RED, INK2, NEUTRAL
set_style()

# %% [markdown]
# ## 1. Clé seule ou données complètes ?
#
# Le contenu d'un événement s'appelle sa **charge utile** (*payload*). Pour `order_paid`, deux extrêmes sont
# possibles :
#
# - la **clé seule** : `{"order_id": "BB-2048"}`. Chaque abonné relit la base pour connaître le reste ;
# - les **données complètes** : toute la commande voyage dans l'événement.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.4))
for ax, panel, label, reads in ((axes[0], "c15_key_panel", "c15_small", True), (axes[1], "c15_data_panel", "c15_big", False)):
    d = Diagram(8, 4.6, title=t(panel), ax=ax)
    orders = d.box(1.1, 3.4, t("bb_orders"), w=1.7, kind="primary")
    topic = d.queue(3.4, 3.4, "order_paid", w=1.4)
    db = d.db(1.1, 1.2, t("c15_orders_db"), w=1.6)
    d.arrow(orders, db)
    d.arrow(orders, topic, ls="--")
    d.text(3.4, 4.05, t(label), fontsize=9.5, color="#79460C", fontweight="bold")
    for name, y in (("tickets", 4.0), ("settlement", 2.7), ("reporting", 1.4)):
        box = d.box(6.9, y, t("bb_" + name), w=1.75, h=0.7, kind="primary")
        d.arrow(topic, box, ls="--", src="right", dst="left")
        if reads:
            d.arrow((box.left[0], y - 0.22), (1.95, 0.9 + 0.12 * y), color=BLUE, lw=1.2)
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# À gauche, l'événement est minuscule, mais trois flèches bleues reviennent vers la base. À droite, chacun a déjà
# tout ce qu'il lui faut. On peut même imaginer que Rapports n'ait aucun accès à la base des commandes : avec
# la clé seule, il serait bloqué.
#
# ## 2. Ce que coûte chaque choix
#
# ### Le volume
#
# Mesurons de vrais événements, écrits en JSON. La commande complète de Backbeat compte 44 champs. En regardant
# ce que lisent les trois abonnés, on n'en trouve que 12 d'utiles : c'est une option intermédiaire. Ajoutons un
# quatrième cas, celui de l'équipe qui a joint le billet PDF « pour rendre service ».

# %%
kinds = ("key", "needed", "full", "pdf")
sizes = np.array([c15.size(c15.payload(k)) for k in kinds[:3]] + [c15.size(c15.payload("full")) + 180_000])
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.bar(range(4), sizes, width=0.55, color=[BLUE, GREEN, AMBER, RED])
for i, s in enumerate(sizes):
    ax.text(i, s * 1.2, t("c15_traffic", size=fmt(s, 0), rate=fmt(s * c15.PEAK_PURCHASES * 3 / 1000, 0)), ha="center", fontsize=9.5, color=INK2)
ax.set_yscale("log")
ax.set_ylim(8, 3e6)
ax.set_xticks(range(4), [t(f"c15_k_{k}") for k in kinds])
ax.set_ylabel(t("c15_bytes"))
ax.grid(axis="x", visible=False)
title(ax, t("c15_size_title"), t("c15_size_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** L'échelle est logarithmique : chaque graduation multiplie par dix. L'événement complet pèse
# environ 50 fois la clé. Faut-il s'en inquiéter ? **Soyons honnêtes : pas à notre échelle.** Au pic de l'étape
# « réseau », il représente une centaine de Ko par seconde, presque rien. C'est le PDF qui fait exploser la
# facture, avec plus de 16 Mo par seconde. Le livre donne un exemple de 500 Ko par événement, où l'argument du
# débit devient décisif. **Calculez avant de conclure.**
#
# Le vrai problème des 44 champs est ailleurs : c'est le **couplage par la structure** (*stamp coupling*). Tous les
# abonnés dépendent d'une structure dont ils n'utilisent qu'un morceau. Renommez `address_line_2`, et il faudra
# vérifier Reversements, qui ne l'a jamais lu. Le cours 3 montrera comment mesurer ce couplage.
#
# ### La base de données
#
# La clé seule déplace la charge : chaque événement provoque une lecture par abonné. La base sert déjà les
# ventes (4 requêtes par commande, hypothèse). La théorie des files d'attente donne la durée moyenne d'une requête.

# %%
rates = np.arange(1, 83)
fig, ax = plt.subplots(figsize=(9, 4.3))
for listeners, key, color, xy in ((3, "c15_db_key", BLUE, (16, 32)), (0, "c15_db_data", AMBER, (56, 22))):
    ms = np.array([1000 * c15.query_time(r, listeners) for r in rates])
    ax.plot(rates, np.where(ms < 200, ms, np.nan), color=color)
    ax.text(*xy, t(key), color=color, ha="center", fontsize=9.5)
ax.axvline(c15.PEAK_PURCHASES, color=NEUTRAL[400], lw=1, ls="--")
ax.text(c15.PEAK_PURCHASES + 0.8, 52, t("c15_festival"), color=INK2, fontsize=9)
ax.set_ylim(0, 60)
ax.set_xlabel(t("c15_per_s"))
ax.set_ylabel(t("c15_ms"))
title(ax, t("c15_db_title"), t("c15_db_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Jusqu'à 30 commandes par seconde, les deux choix se valent presque. Puis la courbe bleue monte
# brutalement : avec 7 requêtes par commande, la base sature vers 48 commandes par seconde. Avec les données dans
# l'événement, elle tient jusqu'à 83. Et surtout, **ce sont les ventes elles-mêmes qui ralentissent**, à cause
# d'abonnés dont personne n'a besoin sur le moment.
#
# ### La fraîcheur
#
# Dix secondes après l'achat, un spectateur corrige sa commande : deux événements sont en route. Rien ne garantit
# qu'ils arrivent dans l'ordre. Comparons trois abonnés : l'un applique les données reçues, l'autre vérifie en
# plus un **numéro de version** et ignore ce qui est plus ancien, le dernier relit la base grâce à la clé.

# %%
delays = np.geomspace(1, 120, 16)
strategies = (("data", AMBER), ("version", GREEN), ("key", BLUE))
results = {s: np.array([c15.corrected_orders(s, m, np.random.default_rng(4)) for m in delays]) for s, _ in strategies}
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.3), sharey=True)
for s, color in strategies:
    for k, ax in enumerate(axes):
        ax.plot(delays, results[s][:, k], color=color, ls="--" if (s, k) == ("key", 0) else "-", marker="o", ms=4, label=t(f"c15_s_{s}"))
for ax in axes:
    ax.set_xscale("log")
    ax.set_xticks([1, 3, 10, 30, 100], ["1", "3", "10", "30", "100"])
    ax.set_xlabel(t("c15_delay"))
    ax.set_ylim(-0.04, 1.08)
axes[0].set_ylabel(t("c15_share"))
axes[0].legend(loc="upper left")
title(axes[0], t("c15_stale_a"), t("c15_stale_a_sub"))
title(axes[1], t("c15_stale_b"), t("c15_stale_b_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, l'état final. Avec les données seules, plus la livraison est lente, plus l'ancienne
# version risque d'arriver en dernier et d'écraser la bonne : 18 % des corrections perdues pour un délai moyen de
# 10 secondes. Avec un numéro de version, ou avec la clé, l'état final est toujours juste : c'est vrai *par
# construction*.
#
# À droite, une nuance que l'on oublie souvent : **la clé ne protège pas de tout**. Si l'événement est traité
# *avant* la correction, l'abonné lit l'ancienne valeur, et l'e-mail part avec elle. Une livraison rapide augmente
# même ce risque ! Aucune charge utile n'y change rien : il faut accepter la correction (« votre commande a été
# modifiée ») ou attendre un peu avant d'agir.
#
# | | Clé seule | Données complètes |
# |---|---|---|
# | Charge de la base, réactivité | chaque abonné relit | **aucune relecture** |
# | Fraîcheur | **une seule source** | copies à ordonner (version) |
# | Évolution du contrat | **presque rien ne change** | versions, retrait progressif, gouvernance |
# | Couplage par la structure, volume | **aucun** | fort si l'on envoie tout |
# | Abonné sans accès à la base | impossible, ou appel synchrone | **possible** |
# | À préférer quand | données qui changent souvent, faible charge | forte charge, bases séparées |
#
# Le choix se fait **événement par événement**, et rien n'interdit la position médiane : 12 champs utiles, un numéro
# de version. Encore faut-il savoir qui écoute, ce que le broker n'aide pas toujours à découvrir.
#
# ## 3. L'événement anémique
#
# Une salle change l'horaire d'un concert. L'événement publié est `concert_updated`, avec l'identifiant seul.
# Notifications le reçoit : faut-il prévenir les spectateurs ? Impossible à dire. A-t-on changé l'horaire, ou
# corrigé une faute dans la description ? Relire la base ne donne que la *nouvelle* valeur, pas ce qui a changé.
# C'est un **événement anémique** : il manque du contexte pour décider.

# %%
d = Diagram(12.6, 4.1, title=t("c15_spec_title"), subtitle=t("c15_spec_sub"))
d.arrow((0.4, 1.75), (12.2, 1.75), style="<|-|>", color="#418523", lw=2)
for i, kind in enumerate(["danger", "blue", "primary", "accent"]):
    b = d.box(1.65 + 3.1 * i, 3.25, t(f"c15_spec_{i}"), w=2.8, h=1.0, kind=kind)
    d.ax.plot([b.x, b.x], [1.75, 2.75], color="#73C251", lw=1, ls=":")
    d.ax.scatter([b.x], [1.75], s=60, color="#2E6218", zorder=5)
    d.text(b.x, 0.9, t(f"c15_spec_n{i}"), fontsize=9)
d.show()

# %% [markdown]
# La clé seule convient à une **création** ou à une **suppression** : le nom de l'événement dit tout. Pour une
# **modification**, il faut au minimum la nature du changement, et le plus souvent les valeurs *avant* et
# *après*. La valeur « avant » est précieuse, car la base ne la garde généralement pas.
#
# ## 4. Ni trop gros, ni trop fins : la nuée de moucherons
#
# Après le contenu, le **découpage**. À l'entrée des salles, chaque billet scanné est accepté ou refusé. Le
# compteur d'affluence veut les acceptations ; les agents d'accueil et l'analyse de fraude veulent les refus.
# Deux conceptions :
#
# - un seul événement `ticket_scanned`, avec le résultat à l'intérieur ;
# - deux événements, `entry_granted` et `entry_refused`.
#
# Et à l'autre extrême, une salle qui modifie cinq champs d'un concert : faut-il publier cinq événements, ou un ?

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
useful, useless = zip(*(c15.scans(design) for design in ("coarse", "by_outcome")))
axes[0].bar([0, 1], useful, width=0.5, color=GREEN, label=t("c15_useful"))
axes[0].bar([0, 1], useless, width=0.5, bottom=useful, color=RED, label=t("c15_useless"))
for i in (0, 1):
    axes[0].text(i, useful[i] / 2, fmt(useful[i], 0), ha="center", color="white", fontweight="bold")
axes[0].text(0, useful[0] + useless[0] / 2, fmt(useless[0], 0), ha="center", color="white", fontweight="bold")
axes[0].set_xticks([0, 1], [t("c15_coarse"), t("c15_by_outcome")])
axes[0].set_ylabel(t("c15_deliveries"))
axes[0].legend(loc="upper right")
bars = axes[1].bar([0, 1], [c15.concert_edit(design)[2] for design in ("swarm", "bundle")], width=0.5, color=[RED, GREEN])
annotate_bars(axes[1], bars, "{:,.0f}")
axes[1].set_xticks([0, 1], [t("c15_swarm"), t("c15_bundle")])
axes[1].set_ylabel(t("c15_emails"))
for ax in axes:
    ax.grid(axis="x", visible=False)
title(axes[0], t("c15_gran_a"), t("c15_gran_a_sub"))
title(axes[1], t("c15_gran_b"), t("c15_gran_b_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **À gauche**, l'événement trop gros : sur 3 000 livraisons, 1 970 ne servent à rien. Chaque abonné ouvre
# l'événement, regarde le résultat, et le jette. Donner un nom à chaque issue supprime ce travail : **le nom de
# l'événement porte déjà la décision**.
#
# **À droite**, l'excès inverse. Cinq petits événements, et chaque spectateur reçoit cinq e-mails pour une seule
# modification. Le livre appelle cet antipatron la **nuée de moucherons** (*Swarm of Gnats*) : chaque insecte est
# minuscule, l'ensemble est insupportable. Les flux deviennent illisibles, et chaque moucheron en engendre d'autres.
#
# > **Règle pratique.** Un événement par **issue métier**, pas par champ modifié ni par écran validé. Question de
# > contrôle : « qui, dans l'entreprise, prononcerait cette phrase ? » On dit « le concert a été modifié », on ne
# > dit pas « le champ affiche a changé ».
#
# ## 5. Traiter les erreurs sans bloquer la file
#
# Un revendeur partenaire envoie des commandes par lots. Une ligne contient `3 seats` au lieu de `3`. Dans un appel
# synchrone, l'appelant recevrait une erreur. Ici, **personne n'attend** : à qui le dire ?
#
# Le patron **Workflow Event** répond en trois temps : *déléguer* l'erreur à un service spécialisé, *contenir* le
# problème pour que la file avance, *réparer* puis renvoyer le message.

# %%
d = Diagram(13.2, 5.4, title=t("c15_wf_title"), subtitle=t("c15_wf_sub"))
seller = d.person(0.8, 4.2, t("c15_reseller"))
incoming = d.queue(3.6, 4.2, "", w=1.7)
d.text(3.6, 4.72, t("c15_in_queue"))
orders = d.box(6.9, 4.2, t("bb_orders"), w=1.9, kind="primary")
errors = d.queue(9.9, 4.2, "", w=1.5, kind="danger")
d.text(9.9, 4.72, t("c15_err_queue"))
fixer = d.box(9.9, 1.8, t("c15_repairer"), w=2.8, h=1.0, kind="blue")
manual = d.queue(12.3, 3.3, "", w=1.3, kind="danger", slots=3)
d.text(12.3, 3.82, t("c15_dash_queue"))
human = d.person(12.3, 1.0, t("c15_human"))
d.arrow(seller, incoming, ls="--")
d.arrow(incoming, orders, ls="--")
d.arrow(orders, errors, t("c15_faulty"), ls="--", color=RED, text_offset=(0, -0.5))
d.arrow(errors, fixer, ls="--", src="bottom", dst="top")
d.arrow(fixer, incoming, t("c15_resubmit"), ls="--", color=GREEN, src="left", dst="bottom", text_offset=(-1.1, -0.9))
d.arrow(fixer, manual, ls="--", src="right", dst="bottom")
d.arrow(manual, human, ls="--", src="bottom", dst="top")
d.show()

# %% [markdown]
# Exécutons ce patron sur sept lignes. Deux sont fautives : `3 seats` (réparable en gardant le nombre) et `two` (il
# faut une personne).

# %%
for keep_order, key in ((False, "c15_order_a"), (True, "c15_order_b")):
    done, human = c15.run_batch(c15.RESELLER_BATCH, keep_order)
    print(t(key, seq=" | ".join(done)))
print(t("c15_order_h", seq=" | ".join(human)))

# %% [markdown]
# Regardez le compte `R-12` dans la première version : l'**annulation** (`CANCEL`) passe avant l'**achat**
# (`BUY`), qui était en réparation. L'ordre est perdu, et l'annulation porte sur un achat encore inconnu.
#
# La seconde version met de côté tous les messages d'un compte dont un message est en réparation, puis les rejoue
# dans l'ordre. Les autres comptes ne sont pas ralentis. C'est plus de code, et un état de plus à conserver : à
# réserver aux cas où l'ordre compte vraiment.
#
# Et si le consommateur réparait lui-même, sans déléguer ? Simulons 10 messages par seconde, dont 1 % de
# fautifs, qui demandent 3 secondes d'analyse.

# %%
fig, ax = plt.subplots(figsize=(9.5, 4.3))
bins = np.arange(0, 1801, 20)
for mode, color in (("inline", RED), ("delegate", GREEN)):
    times, delay = c15.error_strategy(mode, np.random.default_rng(3))
    slot = np.digitize(times, bins)
    means = [delay[slot == i].mean() if (slot == i).any() else np.nan for i in range(1, len(bins))]
    ax.plot(bins[:-1] / 60, means, color=color, label=t(f"c15_{mode}"))
    print(t("c15_err_print", name=t(f"c15_{mode}"), mean=fmt(delay.mean(), 2), p95=fmt(np.percentile(delay, 95), 2)))
ax.legend(loc="upper left")
ax.set_ylim(-0.3, 10)
ax.set_xlabel(t("c15_minutes"))
ax.set_ylabel(t("c15_seconds"))
title(ax, t("c15_err_title"), t("c15_err_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Un message sain attend en moyenne plus d'une seconde et demie quand le consommateur répare lui-même,
# et moins d'un dixième de seconde quand il délègue. Le travail total n'a pas diminué : il a été **sorti du chemin**
# des messages sains.
#
# Un cas proche existe dans presque tous les brokers : la **file des lettres mortes** (*dead letter queue*), où
# finissent les messages qui échouent plusieurs fois. Elle contient, mais ne répare pas. Sans personne pour la
# regarder, c'est un oubli organisé.
#
# ## 6. Ne perdre aucun événement
#
# « Un message a disparu » est la phrase la plus redoutée. Où cela peut-il arriver ? Suivons un événement de
# Commandes jusqu'à la base des reversements.

# %%
d = Diagram(13.6, 5.6, title=t("c15_loss_title"), subtitle=t("c15_loss_sub"))
producer = d.box(1.3, 3.7, t("c15_producer"), w=2.0, kind="primary")
d.zone(6.0, 2.9, 3.3, 4.2, t("c15_broker"), kind="accent", fontsize=10)
memory = d.queue(6.0, 3.7, t("c15_broker_mem"), w=2.2)
disk = d.db(6.0, 1.7, t("c15_disk"), w=1.8)
consumer = d.box(10.2, 3.7, t("c15_consumer"), w=2.0, kind="primary")
base = d.db(12.6, 1.4, t("database"), w=1.8)
d.arrow(producer, memory, ls="--")
d.arrow((6.0, 2.95), disk.top)
d.arrow(memory, consumer, ls="--")
d.arrow(consumer, base, src="right", dst="top", curve=-0.3)
d.arrow((9.2, 3.45), (7.15, 3.45), color=NEUTRAL[400], lw=1)
d.text(8.45, 3.12, t("c15_ack"), fontsize=8, fontstyle="italic")
for x, y in ((3.3, 3.7), (6.0, 4.35), (10.2, 4.3), (12.55, 3.0)):
    d.cross(x, y, size=0.17)
d.ax.scatter([8.5], [3.45], marker="*", s=230, color="#EC9C13", zorder=7)
for x, y, key in ((3.2, 4.25, "c15_l1"), (6.0, 5.25, "c15_l2"), (10.2, 5.0, "c15_l3"), (11.55, 2.65, "c15_l4"), (8.75, 2.75, "c15_l5")):
    d.text(x, y, t(key), color=RED if key != "c15_l5" else "#79460C", fontweight="bold")
d.show()

# %% [markdown]
# À chaque point faible correspond une protection, et elles s'ajoutent :
#
# 1. **File persistante.** Le broker écrit l'événement sur disque ; il le retrouve après un redémarrage.
# 2. **Envoi confirmé** (*synchronous send*). L'émetteur attend l'accusé du broker et renvoie s'il ne vient pas.
# 3. **Accusé par le client** (*client acknowledge*). Par défaut, un événement lu quitte la file aussitôt. Ici, il y
#    reste, réservé, jusqu'à ce que le consommateur confirme.
# 4. **Accusé après l'écriture** (*last participant support*). Le consommateur ne confirme qu'une fois la
#    transaction validée en base.
#
# La théorie est séduisante. Vérifions-la : `DurableQueue` est une petite file écrite à la main, et `loss_campaign` y
# fait passer 20 000 événements pendant que des incidents surviennent au hasard (1 à 2 pour mille à chaque étape,
# des taux volontairement élevés).

# %%
steps = [c15.PROTECTIONS[:k] for k in range(6)]
outcome = np.array([np.mean([c15.loss_campaign(p, np.random.default_rng(seed)) for seed in range(10)], axis=0) for p in steps])
fig, ax = plt.subplots(figsize=(10.5, 4.9))
y = np.arange(6)
for j, (key, color) in enumerate((("c15_lost", RED), ("c15_dup", AMBER))):
    ax.barh(y + 0.4 * j - 0.2, outcome[:, j], height=0.36, color=color, label=t(key))
    for i in range(6):
        ax.text(outcome[i, j] + 4, i + 0.4 * j - 0.2, fmt(outcome[i, j], 0), va="center", fontsize=9, color=color)
ax.set_yticks(y, [t(f"c15_step_{k}") for k in range(6)])
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.legend(loc="lower right")
title(ax, t("c15_ladder_title"), t("c15_ladder_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Chaque protection réduit les pertes (rouge), jusqu'à zéro à la quatrième. Mais regardez l'ambre : les
# **doublons** apparaissent avec l'envoi confirmé. C'est inévitable. Si l'accusé se perd, l'émetteur ne peut pas savoir
# si l'événement est arrivé ; pour ne rien perdre, il doit renvoyer, donc parfois envoyer deux fois. On parle de
# livraison **au moins une fois** (*at least once*).
#
# Pour Backbeat, un doublon signifie : reverser deux fois la part d'une salle. La dernière ligne montre la solution, que
# le livre n'aborde pas dans ce chapitre : un consommateur **idempotent**, qui note les numéros déjà traités, *dans la
# même transaction* que l'écriture, et ignore les répétitions. L'effet est alors celui d'un traitement unique.
#
# > **Le modèle ignore** la destruction du disque du broker, un événement que le code refuse toujours (il faut alors la
# > section 5), et le coût : chaque confirmation ajoute un aller-retour. Pour une statistique de visites, on peut
# > très bien choisir de tout laisser perdre.
#
# Il reste un trou dans la raquette, avant même le premier envoi : Commandes écrit dans sa base, puis publie. S'il
# s'arrête entre les deux, la commande existe et l'événement n'est jamais parti. La réponse habituelle est la **boîte
# d'envoi transactionnelle** (*transactional outbox*) : écrire l'événement dans une table de la *même* base, dans la
# *même* transaction, et laisser un processus séparé le publier.
#
# > **À retenir.** Le contenu d'un événement se choisit au cas par cas : la clé protège la fraîcheur et le contrat, les
# > données protègent la base et l'autonomie. Un événement utile correspond à une issue métier. Une erreur se délègue
# > pour que la file avance. Et l'on ne garantit « aucune perte » qu'en acceptant des doublons, donc en écrivant des
# > consommateurs idempotents.
#
# **Suite :** [cours 3, contrôler le flux, ranger les données, gouverner](15_lecture_3_control_data_and_governance.ipynb).
