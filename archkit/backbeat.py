"""Backbeat, the fictional company followed throughout the notebooks.

Backbeat sells tickets for jazz clubs and festivals. Its traffic is quiet most of the time and
explodes when a big festival opens its sales. The company grows from one team with a single
application to several teams, so each chapter can ask what the architecture should become.
All figures are invented for teaching.
"""

import networkx as nx

#: Business modules (labels: ``t("bb_" + name)``).
MODULES = ["catalogue", "seating", "pricing", "orders", "payments", "tickets", "notifications",
           "settlement", "reporting"]

#: Who calls whom, in the first version of the application.
DEPENDENCIES = [
    ("orders", "catalogue"), ("orders", "seating"), ("orders", "pricing"), ("orders", "payments"),
    ("orders", "tickets"), ("tickets", "notifications"), ("pricing", "catalogue"), ("seating", "catalogue"),
    ("settlement", "orders"), ("settlement", "payments"), ("reporting", "orders"), ("reporting", "settlement"),
]

#: Three moments of the company: team size, requests per second on a normal day and at the opening of
#: a big sale, venues, business context.
STAGES = {
    "club": {"developers": 4, "normal_rps": 5, "peak_rps": 40, "venues": 12},
    "network": {"developers": 18, "normal_rps": 40, "peak_rps": 600, "venues": 150},
    "festival": {"developers": 60, "normal_rps": 150, "peak_rps": 6000, "venues": 900},
}

#: Mean processing time of each module for one purchase, in milliseconds.
SERVICE_MS = {"catalogue": 12, "seating": 25, "pricing": 8, "orders": 20, "payments": 180, "tickets": 45,
              "notifications": 60, "settlement": 35, "reporting": 90}


def graph():
    """Dependency graph of the modules."""
    g = nx.DiGraph()
    g.add_nodes_from(MODULES)
    g.add_edges_from(DEPENDENCIES)
    return g


def sale_opening(normal, peak, opens_at=600.0, decay=300.0):
    """Traffic (requests per second) around the opening of a sale: flat, sudden peak, slow decay."""
    import numpy as np

    def rate(x):
        x = np.asarray(x, float)
        return np.where(x < opens_at, normal, normal + (peak - normal) * np.exp(-(x - opens_at) / decay))

    return rate
