"""Structural metrics computed by hand on Python source code and on dependency graphs."""

import ast

import networkx as nx

_BRANCHES = (ast.If, ast.For, ast.While, ast.AsyncFor, ast.ExceptHandler, ast.IfExp, ast.comprehension)


def cyclomatic_complexity(source):
    """``{function name: complexity}``: one plus the number of decision points."""
    out = {}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            cc = 1
            for sub in ast.walk(node):
                if isinstance(sub, _BRANCHES):
                    cc += 1
                elif isinstance(sub, ast.BoolOp):
                    cc += len(sub.values) - 1
                elif isinstance(sub, ast.match_case):
                    cc += 1
            out[node.name] = cc
    return out


def lcom(source, class_name):
    """Number of groups of methods that share no field (LCOM4): 1 = cohesive class."""
    cls = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.ClassDef) and n.name == class_name)
    methods = {f.name: f for f in cls.body if isinstance(f, ast.FunctionDef) and f.name != "__init__"}
    graph = nx.Graph()
    graph.add_nodes_from(methods)
    users = {}
    for name, fn in methods.items():
        for sub in ast.walk(fn):
            if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name) and sub.value.id == "self":
                if sub.attr in methods:
                    graph.add_edge(name, sub.attr)
                else:
                    users.setdefault(sub.attr, []).append(name)
    for names in users.values():
        nx.add_path(graph, names)
    return nx.number_connected_components(graph)


def imports_graph(sources):
    """Dependency graph of ``{module: source}``, keeping only imports between these modules."""
    graph = nx.DiGraph()
    graph.add_nodes_from(sources)
    for name, src in sources.items():
        for node in ast.walk(ast.parse(src)):
            found = []
            if isinstance(node, ast.Import):
                found = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                found = [node.module]
            for target in found:
                if target in sources and target != name:
                    graph.add_edge(name, target)
    return graph


def coupling(graph):
    """``{module: (afferent, efferent)}``: who depends on me, whom I depend on."""
    return {n: (graph.in_degree(n), graph.out_degree(n)) for n in graph}


def instability(graph):
    """``{module: Ce / (Ca + Ce)}``; 0 when the module is isolated."""
    return {n: ce / (ca + ce) if ca + ce else 0.0 for n, (ca, ce) in coupling(graph).items()}


def abstractness(source):
    """Share of abstract classes (``ABC`` or ``Protocol`` bases) among the classes of a module."""
    classes = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.ClassDef)]
    if not classes:
        return 0.0

    def is_abstract(cls):
        names = {b.id if isinstance(b, ast.Name) else getattr(b, "attr", "") for b in cls.bases}
        return bool(names & {"ABC", "Protocol"})

    return sum(map(is_abstract, classes)) / len(classes)


def main_sequence_distance(a, i):
    """Normalised distance from the main sequence, |A + I - 1|."""
    return abs(a + i - 1)


def cycles(graph):
    """Dependency cycles, as sorted lists of modules."""
    return sorted(sorted(c) for c in nx.strongly_connected_components(graph) if len(c) > 1)
