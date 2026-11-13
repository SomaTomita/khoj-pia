"""Figure 3.4 draft: revised architecture, only what changes. Run from this folder (report/): python3 fig3-4_revised_architecture.py (needs the diagrams package and Graphviz)."""

import sys

sys.path.insert(0, "..")

from diagrams import Cluster, Diagram, Edge
from generate import LEAVES_MACHINE, internal, local, risk, step, terminal

FONT = "30"
CLUSTER = {"fontsize": "32"}
GRAPH = {"fontsize": "32", "pad": "0.4", "nodesep": "0.8", "ranksep": "1.0", "splines": "spline", "dpi": "150"}


def flow(n: str, dashed: bool = False) -> Edge:
    """Numbered flow that leaves the computer; dashed when it only happens after opt-in."""
    return Edge(
        label=n,
        color=LEAVES_MACHINE,
        fontcolor=LEAVES_MACHINE,
        fontsize="48",
        penwidth="3",
        style="dashed" if dashed else "bold",
    )


with Diagram(
    "Revised architecture (changes only)",
    filename="fig3-4_revised_architecture",
    show=False,
    direction="TB",
    graph_attr=GRAPH,
    node_attr={"fontsize": FONT},
    edge_attr={"fontsize": FONT},
):
    with Cluster("User's computer", graph_attr=CLUSTER):
        browser = step("Browser\n(login, localhost only)")
        server = step("Khoj server")
        query_gate = terminal("Search: current question\nonly, user confirms")
        memory_gate = terminal("Memory: opt-in")
        tele_filter = terminal("Telemetry: allowlist,\nno identifiers")

    with Cluster("Internet", graph_attr={**CLUSTER, "labelloc": "b"}):
        engines = risk("Search engines")
        telemetry = risk("Telemetry server")
        location = risk("ipapi.co")

    browser >> local() >> server
    server >> internal() >> query_gate
    server >> internal() >> memory_gate
    server >> internal() >> tele_filter

    query_gate >> flow("1") >> engines
    tele_filter >> flow("4", dashed=True) >> telemetry
    browser >> flow("5", dashed=True) >> location
