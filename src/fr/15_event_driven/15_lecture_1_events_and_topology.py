# %% [markdown]
# # Chapitre 15 - Cours 1 : événements et topologie
#
# [English version](../../en/15_event_driven/15_lecture_1_events_and_topology.ipynb)
#
# Jusqu'ici, un module de Backbeat *demandait* quelque chose à un autre et attendait la réponse. L'architecture
# **pilotée par les événements** (*event-driven architecture*, EDA) renverse cette logique : un module *annonce*
# ce qui vient de se passer, et ceux que cela intéresse réagissent, chacun à son rythme.
#
# Pour bien comprendre, nous allons écrire un petit bus d'événements à la main, y brancher Backbeat, puis
# mesurer ce que l'on gagne et ce que l'on perd.
#
# Plan :
# 1. Le problème : tout ce qui suit un achat
# 2. Événement ou message ?
# 3. La topologie en quatre pièces
# 4. Un bus d'événements en quarante lignes
# 5. Réactivité et performance : deux choses différentes
# 6. Quand un processeur tombe en panne, quand la charge monte
# 7. Diffuser, et préparer l'avenir
# 8. Le piège de l'événement empoisonné
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 15. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat, sim
from archkit import ch15_event_driven as c15
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, LIGHT, INK2
set_style()

# %% [markdown]
# ## 1. Le problème : tout ce qui suit un achat
#
# À l'étape « réseau », Backbeat repose sur cinq services de domaine (chapitre 14). Un achat déclenche une
# série de traitements : encaisser, émettre les billets, envoyer l'e-mail, noter la part due à la salle,
# mettre à jour les statistiques. Le service Commandes les appelle **l'un après l'autre**, et le spectateur
# patiente devant son écran jusqu'au dernier.
#
# Or, à quoi a-t-il vraiment besoin d'assister ? À la réservation et au paiement. Le reste peut se faire
# dans la seconde qui suit, sans lui.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.3))
d = Diagram(8, 4.6, title=t("c15_chain"), ax=axes[0])
who, buy = d.person(0.6, 3.5, t("customer")), d.box(2.4, 3.5, t("bb_orders"), w=1.7, kind="primary")
d.arrow(who, buy)
previous = buy
for name, x, y in (("tickets", 4.7, 3.5), ("notifications", 6.95, 3.5), ("settlement", 6.95, 1.9), ("reporting", 4.7, 1.9)):
    box = d.box(x, y, t("bb_" + name), w=1.75, kind="blue")
    d.arrow(previous, box)
    previous = box
d.note(4, 0.5, t("c15_waits_all"))
d.check()
d = Diagram(8, 4.6, title=t("c15_events"), ax=axes[1])
who, buy = d.person(0.6, 2.4, t("customer")), d.box(2.2, 2.4, t("bb_orders"), w=1.7, kind="primary")
topic = d.queue(4.25, 2.4, "order_paid", w=1.4)
d.arrow(who, buy)
d.arrow(buy, topic, ls="--")
for name, y in (("tickets", 3.8), ("settlement", 2.4), ("reporting", 1.0)):
    d.arrow(topic, d.box(6.8, y, t("bb_" + name), w=1.75, kind="primary"), ls="--", src="right", dst="left")
d.note(3.0, 0.5, t("c15_waits_sale"))
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# À gauche, le **modèle à base de requêtes** : quelqu'un connaît toutes les étapes et les enchaîne. À droite,
# le **modèle à base d'événements** : Commandes annonce « cette commande est payée » (`order_paid`) et s'arrête
# là. Trois processeurs ont choisi d'écouter cette annonce et travaillent en même temps.
#
# Les deux modèles répondent à des besoins différents. « Montre-moi mes billets des six derniers mois » est
# une **requête** : on veut une réponse précise, tout de suite. « Un billet vient d'être vendu » est un
# **événement** : la question est de savoir qui doit réagir.
#
# ## 2. Événement ou message ?
#
# Les deux voyagent dans des tuyaux qui se ressemblent, et on les confond souvent. La différence est dans
# l'**intention**.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 3.9))
d = Diagram(8, 4.0, title=t("c15_evt_panel"), ax=axes[0])
topic = d.queue(4.0, 2.2, t("c15_topic"), w=1.7)
d.arrow(d.box(1.2, 2.2, t("bb_orders"), w=1.7, kind="primary"), topic, "order_paid", ls="--")
for name, y in (("tickets", 3.5), ("settlement", 2.2), ("reporting", 0.9)):
    d.arrow(topic, d.box(6.9, y, t("bb_" + name), w=1.75, kind="primary"), ls="--", src="right", dst="left")
d.check()
d = Diagram(8, 4.0, title=t("c15_msg_panel"), ax=axes[1])
queue = d.queue(4.0, 2.2, t("c15_queue"), w=1.7)
sender, receiver = d.box(1.2, 2.2, t("bb_tickets"), w=1.7, kind="primary"), d.box(6.9, 2.2, t("bb_notifications"), w=1.75, kind="primary")
d.arrow(sender, queue, "send_email", ls="--")
d.arrow(queue, receiver, ls="--")
d.arrow(receiver, sender, t("c15_reply"), ls="--", curve=-0.35, src="bottom", dst="bottom", text_offset=(0, -0.42))
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# | | Événement | Message |
# |---|---|---|
# | Ce qu'il dit | quelque chose **a eu lieu** (`order_paid`) | quelque chose **est à faire** (`send_email`) |
# | Réponse attendue | en général, aucune | souvent oui |
# | Destinataires | tous ceux que cela intéresse, peut-être aucun | un seul |
# | Canal | topic, flux (*stream*) : publication et abonnement | file (*queue*) : point à point |
# | Qui connaît qui | l'émetteur ignore les abonnés | l'émetteur sait à qui il s'adresse |
#
# Un test simple : regardez le verbe. Un participe passé (« payée », « émis ») signale un événement ; un
# impératif (« envoie », « rembourse ») signale un message. Le tuyau ne change rien à l'affaire : l'annonce
# « le concert commence, éteignez vos téléphones » est diffusée à toute la salle et reste pourtant un **ordre**,
# donc un message.
#
# > **Pourquoi c'est important.** Un `send_email` publié sur un topic n'est qu'un appel déguisé : l'émetteur a
# > déjà décidé de ce que l'autre devait faire. Le découplage n'existe que si l'on publie des *faits*.
#
# ## 3. La topologie en quatre pièces
#
# - L'**événement initiateur** déclenche tout : ici, le spectateur valide son achat (`purchase_submitted`).
# - Le **broker** (courtier de messages) transporte les événements dans des **canaux**, un par type de fait.
# - Un **processeur d'événements** réagit à un type d'événement et accomplit une tâche précise.
# - Les **événements dérivés** sont ceux que les processeurs publient à leur tour, pour dire ce qu'ils ont fait.

# %%
d = Diagram(14.4, 5.6, title=t("c15_anat_title"), subtitle=t("c15_anat_sub"), scale=0.8)
d.zone(7.9, 1.25, 12.2, 2.1, t("c15_broker"), kind="accent", fontsize=10)
who = d.person(0.8, 1.25, t("customer"))
q = {name: d.queue(x, 1.35, name, w=1.7, slots=3) for name, x in
     (("purchase_submitted", 3.2), ("order_paid", 6.3), ("ticket_issued", 9.4), ("email_sent", 12.5))}
p = {name: d.box(x, 4.3, t("bb_" + name), w=1.9, kind="primary") for name, x in
     (("orders", 3.2), ("settlement", 5.3), ("reporting", 7.4), ("tickets", 9.5), ("notifications", 12.5))}
d.arrow(who, q["purchase_submitted"], ls="--")
for a, b in (("purchase_submitted", "orders"), ("order_paid", "settlement"), ("order_paid", "reporting"),
             ("order_paid", "tickets"), ("ticket_issued", "notifications")):
    d.arrow(q[a], p[b], ls="--", src="top", dst="bottom")
for a, b in (("orders", "order_paid"), ("tickets", "ticket_issued"), ("notifications", "email_sent")):
    d.arrow((p[a].x + 0.35, p[a].y - 0.4), (q[b].x + (0.3 if a == "notifications" else -0.45), q[b].y + 0.3), ls="--", color="#C57D11")
d.text(0.95, 2.45, t("c15_initiating"), fontstyle="italic", color="#79460C")
d.text(10.95, 1.35, t("c15_derived"), fontstyle="italic", color="#79460C")
d.show()

# %% [markdown]
# **Lecture.** Suivez les flèches ambre : ce sont les publications. Les flèches grises sont les lectures.
# Personne n'appelle personne. Commandes ne sait pas que Reversements existe, et réciproquement : chacun ne
# connaît que le **nom d'un événement**.
#
# Cette organisation sans chef s'appelle une **chorégraphie** : chaque danseur connaît son rôle et réagit aux
# autres. Une bonne image est la course de relais : une fois le témoin passé, le coureur est libre pour une
# autre course. Le cours 3 présentera l'autre organisation possible, avec un **médiateur**.
#
# Une architecture réelle possède souvent plusieurs brokers, un par grand domaine, pour qu'une panne ne
# touche pas tout le monde (chapitre 20).
#
# ## 4. Un bus d'événements en quarante lignes
#
# Le module `archkit/ch15_event_driven.py` contient un bus minimal, `EventBus`. Il retient les abonnements,
# range les événements dans un canal, et les distribue. Voici son usage, réduit à l'essentiel.

# %%
bus = c15.EventBus()
bus.subscribe("order_paid", "tickets", lambda event: [("ticket_issued", event.payload)])
bus.subscribe("ticket_issued", "notifications", lambda event: [("email_sent", event.payload)])
bus.publish("order_paid", {"order_id": "BB-2048"})
bus.run()
for event in bus.published:
    print(event.id, event.type, event.payload, "<-", event.cause)

# %% [markdown]
# Un processeur est une fonction : elle reçoit un événement et renvoie la liste des événements dérivés. Notez
# le champ `cause`, affiché à droite : chaque événement garde le numéro de celui qui l'a provoqué. Sans ce fil, il
# serait impossible de reconstituer ce qui s'est passé. **C'est la première chose à prévoir dans un vrai
# système.**
#
# Branchons maintenant tout Backbeat, décrit par la table `PURCHASE_FLOW`, et dessinons l'arbre obtenu.

# %%
bus = c15.bus_from(c15.PURCHASE_FLOW)
bus.publish("purchase_submitted", {"order_id": "BB-2048"})
bus.run()
c15.draw_trace(bus, t("c15_trace_title"), t("c15_trace_sub"))
print(t("c15_ignored", names=", ".join(bus.ignored())))

# %% [markdown]
# Le client a cliqué une fois ; le système a produit six événements. Trois d'entre eux n'intéressent personne
# pour l'instant. Est-ce du gaspillage ? Nous verrons en section 7 que c'est un investissement.
#
# ## 5. Réactivité et performance : deux choses différentes
#
# On lit souvent que « l'asynchrone est plus rapide ». C'est imprécis. Comparons trois façons de faire
# le même travail, avec les durées de Backbeat et sans aucune file d'attente.

# %%
modes = ("chain", "parallel", "events")
fig, axes = plt.subplots(3, 1, figsize=(10.5, 6.6), sharex=True)
for ax, mode in zip(axes, modes):
    rows, wait = c15.purchase_timeline(mode)
    for i, (step, start, end) in enumerate(rows):
        ax.barh(i, end - start, left=start, height=0.62, color=BLUE if end <= wait else GREEN)
        late = start >= 200
        ax.text(start - 5 if late else end + 5, i, t("bb_" + step), ha="right" if late else "left", va="center",
                fontsize=8.5, color=INK2)
    ax.axvline(wait, color=AMBER, lw=2.2)
    ax.text(wait + 5, -1.1, t("c15_wait_ms", ms=wait), color=AMBER, fontsize=9.5, fontweight="bold", va="center")
    ax.set_ylim(5.6, -1.7)
    ax.set_xlim(0, 540)
    ax.set_yticks([])
    ax.set_ylabel(t(f"c15_m_{mode}"), fontsize=9.5)
    ax.grid(axis="y", visible=False)
axes[-1].set_xlabel(t("c15_ms"))
title(axes[0], t("c15_gantt_title"), t("c15_gantt_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** En bleu, le travail que le client attend ; en vert, celui qui se fait sans lui.
#
# - En passant de la chaîne à la version **parallèle**, on améliore la **performance** : l'ensemble finit en
#   305 ms au lieu de 430.
# - En passant de la version parallèle aux **événements**, on améliore la **réactivité** : le client a sa réponse
#   en 200 ms au lieu de 305. Mais le travail complet finit toujours à 305 ms !
#
# L'événement n'accélère donc aucun traitement. Il **répond plus tôt**, et la contrepartie est claire : la
# réponse dit « votre commande est payée », plus « votre billet est émis ». C'est une promesse. Si l'émission
# échoue ensuite, le client n'est plus là pour l'apprendre : il faudra le lui dire autrement.
#
# > **À garder en tête.** Demandez toujours : *de quoi l'utilisateur a-t-il besoin avant de fermer la page ?*
# > Cette partie-là reste synchrone. Le reste peut devenir un événement.
#
# ## 6. Quand un processeur tombe en panne, quand la charge monte
#
# Le vrai gain apparaît les mauvais jours. Supposons 8 achats par seconde, et le service d'e-mail arrêté
# pendant cinq minutes. Dans la chaîne synchrone, l'achat échoue (on suppose qu'aucun repli n'a été programmé). Avec les événements,
# les e-mails attendent dans la file.

# %%
arrivals, finish = c15.email_outage(np.random.default_rng(1))
down = (arrivals >= 600) & (arrivals < 900)
grid = np.arange(0, 1801, 5.0)
waiting = c15.backlog(arrivals, finish, grid)
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.3))
accepted = {"c15_m_events": (arrivals, GREEN), "c15_m_chain": (arrivals[~down], BLUE)}
for key, (times, color) in accepted.items():
    axes[0].plot(grid / 60, np.searchsorted(times, grid), color=color)
axes[0].text(20.5, 11600, t("c15_m_events"), color=GREEN, ha="right")
axes[0].text(21.5, 6700, t("c15_m_chain"), color=BLUE)
axes[0].annotate(t("c15_lost_sales", n=fmt(down.sum(), 0)), (15, 4750), (15.6, 3000), color=RED, fontsize=9.5)
axes[1].plot(grid / 60, waiting, color=GREEN)
for ax in axes:
    ax.axvspan(10, 15, color=LIGHT, zorder=0)
    ax.set_xlabel(t("c15_minutes"))
axes[0].set_ylabel(t("c15_accepted"))
axes[1].set_ylabel(t("c15_waiting"))
title(axes[0], t("c15_out_a_title"), t("c15_out_a_sub"))
title(axes[1], t("c15_out_b_title"), t("c15_out_b_sub"))
fig.tight_layout()
plt.show()
normal = grid[(grid > 900) & (waiting < 5)][0]
print(t("c15_out_print", n=fmt(down.sum(), 0), peak=fmt(waiting.max(), 0), m=fmt((normal - 900) / 60, 1)))

# %% [markdown]
# **Lecture.** À gauche, la chaîne synchrone perd près de 2 400 ventes parce qu'un service *secondaire* est en
# panne. Les deux services formaient en réalité un seul bloc : dans le vocabulaire du chapitre 7, un appel
# synchrone les réunit en **un seul quantum**, avec la disponibilité du plus fragile. L'événement les sépare.
#
# À droite, la facture : au plus fort, près de 2 400 clients ont payé sans avoir reçu leur e-mail, et il faut
# encore 4,6 minutes après la réparation pour revenir à la normale. La file a joué le rôle d'**amortisseur**.
#
# L'autre mauvais jour est un bon jour : l'ouverture d'une grande vente. Un processeur trop lent peut être
# multiplié : plusieurs **consommateurs concurrents** lisent la même file.

# %%
rng = np.random.default_rng(5)
rate = backbeat.sale_opening(c15.NORMAL_PURCHASES, c15.PEAK_PURCHASES, opens_at=300, decay=300)
arrivals = sim.varying_arrivals(rate, c15.PEAK_PURCHASES, 1800, rng)
services = sim.lognormal_times(backbeat.SERVICE_MS["notifications"] / 1000, 0.5, len(arrivals), rng)
fig, ax = plt.subplots(figsize=(9, 4.3))
for n, key, color, x in ((1, "c15_one_consumer", BLUE, 9), (2, "c15_two_consumers", GREEN, 14)):
    waiting = c15.backlog(arrivals, sim.fifo_queue(arrivals, services, servers=n).finish, grid)
    ax.plot(grid / 60, waiting, color=color)
    ax.text(x, waiting.max() + 25, t(key, n=fmt(waiting.max(), 0)), color=color, fontsize=9.5)
ax.set_ylim(-60, 1450)
ax.set_xlabel(t("c15_minutes"))
ax.set_ylabel(t("c15_waiting"))
title(ax, t("c15_scale_title"), t("c15_scale_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Un consommateur traite environ $1/0{,}06 \approx 16{,}7$ e-mails par seconde. Le pic en apporte 30 :
# plus d'un millier s'accumulent, et certains clients attendent plus d'une minute. Avec deux consommateurs, la capacité
# (33) dépasse le pic et la file reste presque vide.
#
# Deux remarques importantes :
#
# - on a multiplié **un seul** processeur, sans toucher aux autres ni à Commandes ;
# - la longueur de la file est un excellent signal pour ajouter ou retirer des consommateurs automatiquement.
#   Elle dit *combien de retard on a*, ce que l'usage du processeur ne dit pas.
#
# La limite se trouve ailleurs : si tous ces consommateurs écrivent dans la même base, c'est elle qui saturera
# (cours 3).
#
# ## 7. Diffuser, et préparer l'avenir
#
# L'émetteur ne sait pas qui l'écoute. Cette ignorance porte un nom : le **découplage sémantique**. Sa
# conséquence la plus utile : on peut ajouter un comportement **sans modifier l'existant**.
#
# Le marketing demande de savoir quels e-mails partent vraiment. Notifications publiait déjà `email_sent`, que
# personne n'écoutait.

# %%
d = Diagram(12.5, 3.6, title=t("c15_ext_title"), subtitle=t("c15_ext_sub"))
d.zone(4.35, 1.85, 8.5, 2.5, t("c15_unchanged"))
first = d.queue(1.3, 1.8, "ticket_issued", w=1.6)
mail = d.box(4.2, 1.8, t("bb_notifications"), w=2.1, kind="primary")
sent = d.queue(7.2, 1.8, "email_sent", w=1.6)
new = d.box(11.0, 1.8, t("c15_new"), w=2.3, h=1.0, kind="accent", ls="--")
d.arrow(first, mail, ls="--")
d.arrow(mail, sent, ls="--")
d.arrow(sent, new, ls="--")
d.show()

# %%
bus.subscribe("email_sent", "email_tracking", lambda event: [])
print(t("c15_ignored", names=", ".join(bus.ignored())))

# %% [markdown]
# Une ligne, et aucun autre processeur n'a été redéployé. Le livre appelle ces annonces sans auditeur des
# **événements dérivés extensibles**. C'est la raison des cinq étoiles de ce style en évolutivité (cours 3).
#
# Attention tout de même à ne pas publier *n'importe quoi* en espérant que cela servira : chaque événement publié
# est un **contrat**, et un contrat s'entretient. Une bonne règle : publier l'issue d'un traitement métier
# (« e-mail envoyé »), pas ses détails techniques (« connexion au serveur ouverte »).
#
# ## 8. Le piège de l'événement empoisonné
#
# Puisque personne ne voit l'ensemble, personne ne voit non plus les boucles. Voici une erreur vraisemblable :
#
# - une annulation (`order_cancelled`) fait libérer des sièges par Placement (`seats_released`) ;
# - Catalogue, informé, ajuste le quota en vente (`quota_adjusted`) ;
# - Placement écoute aussi `quota_adjusted`... et annonce de nouveau des sièges libérés.
#
# Chaque règle est raisonnable. Ensemble, elles tournent sans fin. Le livre parle d'**événement empoisonné**
# (*poison event*).

# %%
fixed = {**c15.POISON_FLOW, "seating": {"order_cancelled": ["seats_released"], "quota_adjusted": []}}
fig, ax = plt.subplots(figsize=(8.5, 4.1))
for flow, key, color in ((c15.POISON_FLOW, "c15_p_bad", RED), (fixed, "c15_p_good", GREEN)):
    bus = c15.bus_from(flow)
    bus.publish("order_cancelled")
    bus.run()
    hops = np.array([e.hops for e in bus.published])
    steps = np.arange(31)
    total = [(hops <= h).sum() for h in steps]
    ax.step(steps, total, where="post", color=color)
    ax.text(29.5, total[-1] + 1.5, t(key), color=color, ha="right" if flow is fixed else "center", va="bottom")
ax.set_ylim(0, 54)
ax.set_xlabel(t("c15_hops"))
ax.set_ylabel(t("c15_cum_events"))
title(ax, t("c15_poison_title"), t("c15_poison_sub"))
fig.tight_layout()
plt.show()
for loop in c15.poison_loops(c15.POISON_FLOW):
    print(t("c15_loop_found", loop=" -> ".join(loop)))

# %% [markdown]
# La courbe rouge ne s'arrête à 30 que parce que notre bus refuse les chaînes plus longues (`max_hops`). Dans un
# système réel, elle continuerait, avec un e-mail au client à chaque tour.
#
# Trois protections complémentaires :
#
# 1. **À la conception** : un processeur qui réagit à une conséquence de son propre travail ne la republie pas.
# 2. **Dans la chaîne d'intégration** : décrire qui écoute et qui publie quoi, puis chercher les cycles dans ce
#    graphe. C'est ce que fait `poison_loops`, qui a trouvé la boucle sans rien exécuter.
# 3. **À l'exécution** : transporter un compteur de sauts dans l'événement et alerter au-delà d'un seuil.
#
# ## Bilan provisoire
#
# | Ce que l'on gagne | Ce que l'on paie |
# |---|---|
# | Réponse rapide à l'utilisateur | Une promesse à tenir plus tard, une cohérence **à terme** |
# | Une panne secondaire ne bloque plus la vente | Un retard à surveiller et à rattraper |
# | Chaque processeur s'étend seul | Un broker de plus à exploiter |
# | On ajoute des réactions sans toucher à l'existant | Personne ne voit le flux complet, les boucles se cachent |
#
# > **À retenir.** Un événement annonce un fait ; un message donne un ordre. L'architecture événementielle
# > assemble un événement initiateur, un broker, des processeurs et des événements dérivés. L'asynchrone améliore
# > la réactivité, pas la durée du travail. Il isole les pannes et absorbe les pics, au prix d'une promesse dont
# > il faut s'assurer qu'elle sera tenue.
#
# **Suite :** [cours 2, que mettre dans un événement, et comment ne pas le perdre](15_lecture_2_payloads_errors_and_data_loss.ipynb).
