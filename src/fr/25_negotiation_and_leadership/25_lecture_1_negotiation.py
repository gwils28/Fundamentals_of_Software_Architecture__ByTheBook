# %% [markdown]
# # Chapitre 25 - Cours 1 : négocier une architecture
#
# [English version](../../en/25_negotiation_and_leadership/25_lecture_1_negotiation.ipynb)
#
# Presque toutes vos décisions seront contestées : par un développeur qui connaît un raccourci, par un autre
# architecte qui préfère son idée, par une direction qui trouve cela trop cher ou trop lent. Ce n'est pas un signe
# d'échec. C'est la preuve que la décision compte. Ce cours donne des techniques concrètes, scène par scène, et
# montre comment un petit calcul ou une petite mesure vaut mieux qu'un long débat.
#
# Plan :
# 1. Une négociation ratée
# 2. Écouter les mots
# 3. Traduire les « neuf » en minutes
# 4. Ce qui empêche vraiment les cinq neuf
# 5. Diviser la demande
# 6. La même scène, réussie
# 7. Entre architectes : démontrer plutôt que discuter
# 8. Avec les développeurs : la raison d'abord
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 25. Les
# textes, dialogues, figures, données et mesures de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch25_negotiation as c25
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, RED, NEUTRAL
from archkit.sim import downtime_minutes
set_style()

# %% [markdown]
# ## 1. Une négociation ratée
#
# Nadia dirige les ventes de Backbeat. Elle parraine le projet et n'aime pas qu'on la contredise. Vous savez que
# trois neuf (99,9 %) suffiraient à la plus grande partie du système.

# %%
who = (t("c25_nadia"), t("c25_you"))
c25.dialogue([(0, "c25_bad_1", None, None), (1, "c25_bad_2", "c25_bad_2n", "-"), (0, "c25_bad_3", "c25_bad_3n", "+"),
              (1, "c25_bad_4", "c25_bad_4n", "-"), (0, "c25_bad_5", "c25_bad_5n", "-")], who,
             t("c25_bad_title"), t("c25_bad_sub"))

# %% [markdown]
# Techniquement, vous aviez raison. Pourtant la réunion est perdue, et l'information décisive (« dix minutes, à
# l'ouverture ») est passée sans que personne ne la relève.
#
# ## 2. Écouter les mots
#
# Les formules d'entreprise semblent creuses. Elles contiennent souvent la seule chose à savoir : **ce qui inquiète la
# personne**. Dans leur classique *Getting to Yes*, Fisher et Ury distinguent la **position** (ce que l'on réclame) et
# l'**intérêt** (pourquoi on le réclame).

# %%
d = Diagram(12.6, 4.6, title=t("c25_ice_title"), subtitle=t("c25_ice_sub"))
d.ax.plot([1.7, 12.4], [2.35, 2.35], color=NEUTRAL[400], lw=1.2, ls="--")
d.text(0.9, 3.5, t("c25_ice_p"), fontsize=11, fontweight="bold")
d.text(0.9, 1.15, t("c25_ice_i"), fontsize=11, fontweight="bold")
for i in range(3):
    x = 3.4 + 3.65 * i
    top = d.box(x, 3.5, t(f"c25_ice_{i}p"), w=3.2, h=0.9, kind="neutral")
    d.arrow(top, d.box(x, 1.15, t(f"c25_ice_{i}i"), w=3.2, h=1.1, kind="primary"))
d.show()

# %% [markdown]
# | On entend | Il ou elle craint | Question à poser |
# |---|---|---|
# | « Il me faut zéro interruption » | la disponibilité, à un moment précis | « Quand une panne ferait-elle le plus mal ? » |
# | « Je le voulais hier » | le délai de mise sur le marché | « Qu'est-ce qui se passe si c'est en mai plutôt qu'en mars ? » |
# | « Ça doit être ultra rapide » | la performance d'un parcours | « Quelle page, et par rapport à quoi ? » |
# | « Ça doit tenir la charge d'Amazon » | la croissance | « Combien de clients dans un an ? » |
#
# Préparez-vous **avant** la réunion : qui sera là, ce qui s'est passé l'an dernier, combien coûte la panne. Et cherchez
# honnêtement ce qui pourrait vous donner tort.
#
# ## 3. Traduire les « neuf » en minutes
#
# « Cinq neuf » impressionne et ne dit rien. Convertissons.

# %%
c25.draw_nines()
for k in (3, 4, 5):
    a = c25.nines(k)
    print(t("c25_day_too", k=k, y=c25.duration(downtime_minutes(a)), d=c25.duration(downtime_minutes(a, days=1))))

# %% [markdown]
# La conversation change aussitôt. On ne demande plus « voulez-vous trois ou cinq neuf ? », ce qui appelle toujours
# « cinq », mais « **une minute et demie par jour en moyenne, est-ce acceptable ?** » (Le livre arrondit légèrement
# autrement les cinq neuf ; le calcul exact donne 5 min 15 s par an.)
#
# Attention à la moyenne : trois neuf autorisent aussi bien 86 secondes chaque jour qu'une panne de presque neuf heures
# le jour du festival. Le *quand* compte autant que le *combien* (exercice B1).
#
# ## 4. Ce qui empêche vraiment les cinq neuf
#
# Deux calculs évitent de promettre l'impossible. Le premier : un achat traverse cinq maillons, dont la banque, qui
# annonce 99,9 %. Si un seul tombe, l'achat échoue ; les disponibilités se **multiplient**. Le second : la redondance.
# Deux copies valent mieux qu'une, mais certaines pannes les touchent toutes à la fois (mauvaise livraison, réseau,
# configuration).

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.4))
hours = [downtime_minutes(a) / 60 for a in (c25.path_availability(), c25.path_availability(0.99999), 0.999)]
bars = axes[0].bar(range(3), hours, color=[BLUE, BLUE, NEUTRAL[500]], width=0.55)
for x, h in enumerate(hours):
    axes[0].text(x, h + 0.6, fmt(h, 1), ha="center", fontweight="bold")
axes[0].set_xticks(range(3), [t("c25_chain_" + k) for k in ("now", "own", "bank")])
axes[0].set(ylabel=t("c25_chain_y"), ylim=(0, 31))
copies = np.arange(1, 7)
for share, color, dy in ((0.05, RED, 1.25), (0.02, AMBER, 1.25), (0.0, GREEN, 1.0)):
    minutes = [downtime_minutes(c25.copies(int(k), common=share)) for k in copies]
    axes[1].plot(copies, minutes, color=color, marker="o")
    x, y = (4.1, minutes[3] * dy) if share else (2.6, 2.2)
    axes[1].text(x, y, t("c25_copies_share", p=fmt(share, 0, pct=True)), color=color, fontsize=9.5,
                 ha="left" if share else "right")
axes[1].set_yscale("log")
axes[1].set(xlabel=t("c25_copies_x"), ylabel=t("c25_copies_y"), ylim=(0.5, 1e4))
title(axes[0], t("c25_chain_title"), t("c25_chain_sub"))
title(axes[1], t("c25_copies_title"), t("c25_copies_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche : porter *tous nos services* à cinq neuf laisse encore 9,1 heures d'arrêt par an, car la banque
# en impose déjà 8,8. L'argent dépensé au-delà ne se verrait pas. À droite : sur le papier (vert), chaque copie divise
# l'arrêt par cent. Dès que 2 % des pannes sont communes (ambre), la troisième copie n'apporte presque plus rien. **Les
# derniers neuf ne s'achètent pas avec des serveurs, mais avec des pratiques** : livraisons progressives, tests de
# panne, astreintes.
#
# Voilà un argument que Nadia peut entendre : non pas « c'est trop cher », mais « même en payant, nous n'y serions pas ».
#
# ## 5. Diviser la demande
#
# Le livre emprunte l'idée à Sun Tzu : quand un bloc est trop fort, séparez-le. Une exigence sur **tout** le système
# cache presque toujours une exigence sur **une partie**.

# %%
c25.draw_flows()

# %% [markdown]
# Le coût relatif passe de 945 à 143, soit près de sept fois moins, *sans rien retirer à Nadia de ce qui l'inquiète*. Les
# chiffres sont inventés, mais le mécanisme est solide : le coût des neuf est très loin d'être proportionnel.
#
# > **Attention au piège.** Diviser une exigence a une conséquence d'architecture : pour que l'achat tienne quatre neuf
# > quand les rapports tombent, il ne doit **pas dépendre** des rapports. La négociation vient de dessiner une frontière
# > entre deux quanta (chapitre 7). C'est à cela que l'on reconnaît une bonne négociation : elle change le schéma.
#
# Reste un problème : quatre neuf, c'est mieux que ce que la banque promet. Il faudra une file d'attente ou un second
# prestataire de paiement. Autant le dire tout de suite.
#
# ## 6. La même scène, réussie

# %%
c25.dialogue([(0, "c25_good_1", None, None), (1, "c25_good_2", "c25_good_2n", "+"),
              (0, "c25_good_3", "c25_good_3n", "+"), (1, "c25_good_4", "c25_good_4n", "+"),
              (0, "c25_good_5", "c25_good_5n", "+"), (1, "c25_good_6", "c25_good_6n", "+")], who,
             t("c25_good_title"), t("c25_bad_sub"))

# %% [markdown]
# Nadia n'a pas « cédé ». Elle a obtenu ce qui comptait pour elle. Remarquez l'ordre : reconnaître, questionner,
# chiffrer, diviser, proposer. **Le coût et le délai n'arrivent qu'en dernier recours** : placés en ouverture, ils
# sonnent comme un refus.
#
# ## 7. Entre architectes : démontrer plutôt que discuter
#
# Votre collègue Marc affirme : « pour envoyer les billets, un appel REST est toujours plus rapide qu'une file de
# messages. » Vous pensez le contraire. Il a lu trois articles, vous aussi. Vous pourriez débattre une heure.
#
# > **La démonstration l'emporte sur la discussion.**
#
# Faisons l'expérience, pour de vrai. Un petit service local répond en 30 ms, comme un envoi d'e-mail. Version « appel » :
# l'achat attend la réponse HTTP. Version « file » : l'achat écrit une ligne dans un fichier SQLite (elle survit à un
# arrêt du programme), et un processus de fond appelle le service. Trois situations : 40 achats espacés, 40 achats d'affilée, et une
# panne du service pendant 13 achats.

# %%
runs = {}
for mode in ("call", "queue"):
    runs[mode] = {"calm": c25.measure(mode, pause=0.04), "burst": c25.measure(mode),
                  "outage": c25.measure(mode, pause=0.04, outage=(13, 26))}
colors = {"call": BLUE, "queue": GREEN}
fig, axes = plt.subplots(1, 3, figsize=(13, 4), width_ratios=[1, 1.05, 1])
for i, mode in enumerate(runs):
    wait, _ = runs[mode]["calm"]
    axes[0].scatter(i + np.linspace(-0.25, 0.25, len(wait)), wait, color=colors[mode], s=20)
    axes[1].plot(runs[mode]["burst"][1], color=colors[mode], marker="o", ms=3)
    lost = int(np.isnan(runs[mode]["outage"][1]).sum())
    axes[2].bar(i, lost, color=colors[mode], width=0.5)
    axes[2].text(i, lost + 0.4, lost, ha="center", fontweight="bold")
    print(t("c25_demo_row", mode=t("c25_demo_" + mode), w=fmt(np.median(wait), 2), s=fmt(runs[mode]["burst"][1].max(), 0), n=lost))
for ax in (axes[0], axes[2]):
    ax.set_xticks([0, 1], [t("c25_demo_call"), t("c25_demo_queue")])
    ax.set_xlim(-0.6, 1.6)
axes[0].set(yscale="log", ylabel=t("c25_demo_ms"), ylim=(0.005, 300))
axes[1].set(xlabel=t("c25_demo_x"), ylabel=t("c25_demo_ms"))
axes[2].set_ylim(0, 17)
for ax, k in zip(axes, "123"):
    title(ax, t("c25_demo_" + k), t(f"c25_demo_{k}s"))
    ax.title.set_fontsize(10.5)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** (Les valeurs exactes changent à chaque exécution, puisqu'il s'agit d'une vraie mesure ; l'ordre reste.)
#
# - Pour **l'acheteur**, la file gagne très largement : il n'attend que l'écriture d'une ligne.
# - Pour **l'e-mail**, c'est Marc qui a raison : l'appel direct part tout de suite, alors qu'en rafale les messages font
#   la queue devant un seul processus de fond. Le dernier attend plus d'une seconde.
# - Pendant **la panne**, l'appel direct perd un e-mail par achat ; la file réessaie et n'en perd aucun.
#
# Personne n'avait tort : les deux architectes ne parlaient pas de la même durée. La mesure a remplacé « REST ou file ? »
# par « **que veut-on raccourcir : l'attente de l'acheteur, ou celle de l'e-mail ?** » À cela, Nadia peut répondre.
#
# **Limites de l'expérience.** Tout tourne sur une machine, sans réseau ; un seul processus vide la file ; et l'appel direct
# n'a pas de nouvel essai, ce qu'une vraie version aurait. Une démonstration ne vaut que si elle ressemble à la
# production, et si **les deux camps s'accordent sur le protocole avant de voir les résultats**. Et si le ton monte
# malgré tout : on arrête, on reprend demain.
#
# ## 8. Avec les développeurs : la raison d'abord
#
# Léa veut lire directement la table des sièges. Vous voulez qu'elle passe par le service Placement.

# %%
who = (t("c25_lea"), t("c25_you"))
fig, axes = plt.subplots(2, 1, figsize=(10.8, 8.2), height_ratios=[1, 1.32])
c25.dialogue([(1, "c25_d1", "c25_d1n", "-"), (0, "c25_d2", None, None), (1, "c25_d3", "c25_d3n", "-")], who,
             t("c25_dev_bad"), ax=axes[0])
c25.dialogue([(1, "c25_g1", "c25_g1n", "+"), (0, "c25_g2", "c25_g2n", "+"), (1, "c25_g3", "c25_g3n", "+")], who,
             t("c25_dev_good"), ax=axes[1])
fig.tight_layout()
plt.show()

# %% [markdown]
# La règle est la même. Deux choses ont changé : **la raison vient avant la demande** (beaucoup de gens cessent d'écouter à
# la première phrase qui leur déplaît), et « tu dois » est devenu « donc ». Léa pose alors une vraie question, qui améliore
# le contrat du service.
#
# Et si elle n'est toujours pas d'accord ? **Laissez-la arriver à la solution.** « Si tu me montres que la lecture directe
# survit au remplacement de la table, on la prend. » Soit elle échoue et connaît désormais la raison mieux que vous ; soit
# elle réussit, et vous avez une meilleure architecture. Les deux issues sont bonnes, à condition que l'offre soit
# **sincère** : si votre décision est déjà prise, dites-le.
#
# ## Récapitulatif
#
# | Technique | Quand l'employer | Limite |
# |---|---|---|
# | Écouter les formules, chercher l'intérêt | toujours, en premier | prend du temps, demande de la curiosité |
# | Chiffrer dans l'unité de l'autre | exigence vague ou symbolique | un chiffre faux détruit la confiance |
# | Diviser la demande | « tout doit être... » | les parties doivent pouvoir être séparées techniquement |
# | Démontrer | désaccord technique mesurable | coûte des jours ; inutile si l'enjeu est faible |
# | Donner la raison d'abord | demande à une équipe | il faut *avoir* une raison |
# | Laisser trouver | conviction forte en face | insincère, c'est de la manipulation |
# | Coût et délai | en dernier recours | en ouverture, sonne comme un refus |
#
# **Alternatives et perspectives.** Négocier n'est pas toujours gagner. On peut **céder** quand la décision est facile à
# défaire (chapitre 21) et garder son crédit pour les autres. On peut aussi être en désaccord, le dire, et s'engager
# quand même. Dans tous les cas, consignez la décision *et ses raisons* : un accord oral se renégocie chaque mois.
#
# > **À retenir.** Derrière une position, cherchez l'intérêt. Remplacez les « neuf » par des minutes, puis divisez la
# > demande pour ne payer que là où c'est utile. Entre techniciens, mesurez ensemble plutôt que de débattre. Avec une
# > équipe, donnez la raison avant la règle. Gardez le coût et le délai pour la fin.
#
# **Suite :** [cours 2, entraîner une équipe](25_lecture_2_leadership.ipynb).
