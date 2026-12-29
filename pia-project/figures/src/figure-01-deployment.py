"""Figure 1 of the report: icon version of the deployment diagram.

Based on deployment_simple() in ../../generate.py, with labels inside their boxes,
arrows that reach the icons and no title (the report has a caption).
Run with `python3 figure-01-deployment.py` (needs Graphviz and the `diagrams` package).
"""

from diagrams import Cluster, Diagram, Edge
from diagrams.onprem.client import User
from diagrams.onprem.compute import Server
from diagrams.onprem.database import Postgresql
from diagrams.onprem.network import Internet
from diagrams.programming.framework import Fastapi
from diagrams.programming.language import Python

RED, GREEN, BLUE = "firebrick", "darkgreen", "steelblue"
GRAPH = {"pad": "0.2", "nodesep": "0.75", "ranksep": "0.75", "splines": "spline", "dpi": "200"}
CLUSTER = {"fontsize": "19", "margin": "18", "bgcolor": "#E5F5FD"}


def icon(kind: type, name: str, *details: str):
    """Icon on top, label below it, both inside the node so that arrows and boxes respect them."""
    lines = (name, *details, *[" "] * (2 - len(details)))  # always three lines, so icons in a row align
    return kind(
        "\n".join(lines),
        fontsize="18",
        width="1.95",
        height="2.25",
        imagescale="false",
        imagepos="tc",
        labelloc="b",
        margin="0.02",
    )


def leaves(number: str) -> Edge:
    return Edge(label=f" {number} ", color=RED, fontcolor=RED, fontsize="32", penwidth="2.4", tailport="e" if number in "2345" else "s")


def local(color: str, label: str = "") -> Edge:
    return Edge(label=label, color=color, fontcolor=color, fontsize="18", penwidth="1.8")


with Diagram("", filename="figure-01-deployment", show=False, direction="TB", graph_attr=GRAPH):
    with Cluster("User's computer", graph_attr=CLUSTER):
        browser = icon(User, "Browser", "Khoj web app", "(no login)")
        ollama = icon(Server, "Ollama", "local LLM", "gemma3:4b")
        with Cluster("Docker", graph_attr={**CLUSTER, "bgcolor": "#EBF3E7"}):
            server = icon(Fastapi, "Khoj server")
            db = icon(Postgresql, "Postgres", "notes, chats,", "memories")
            sandbox = icon(Python, "Code sandbox")
            search = icon(Server, "SearXNG")

    with Cluster("Internet", graph_attr={**CLUSTER, "labelloc": "b"}):
        engines = icon(Internet, "Search engines,", "google.com check")
        sites = icon(Internet, "Websites")
        downloads = icon(Internet, "Hugging Face,", "OpenAI (files)")
        telemetry = icon(Internet, "Khoj telemetry", "server")
        services = icon(Internet, "ipapi.co, Chatwoot,", "Google favicons")

    browser >> local(GREEN) >> server
    server >> local(GREEN, " prompts") >> ollama
    server >> local(BLUE) >> db
    server >> local(BLUE) >> sandbox
    server >> local(BLUE) >> search
    search >> leaves("1") >> engines
    server >> leaves("2") >> sites
    server >> leaves("3") >> downloads
    server >> leaves("4") >> telemetry
    browser >> leaves("5") >> services
