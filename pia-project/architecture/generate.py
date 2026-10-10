"""Generate architecture diagrams of Khoj for the PIA.

Run from this folder with `python3 generate.py`.
Requires Graphviz and the `diagrams` package (https://github.com/mingrammer/diagrams).

The diagrams describe the repository source (upstream commit ae229ca8) running with the
docker-compose.yml of this repository, configured for a local Ollama model.
See README.md for the code references behind every node and edge.
"""

from diagrams import Cluster, Diagram, Edge, Node
from diagrams.generic.storage import Storage
from diagrams.onprem.client import User
from diagrams.onprem.compute import Server
from diagrams.onprem.database import Postgresql
from diagrams.onprem.network import Internet
from diagrams.programming.framework import Django, Fastapi
from diagrams.programming.language import Python

LEAVES_MACHINE = "firebrick"
LOCAL = "darkgreen"
INTERNAL = "steelblue"
STORAGE = "gray40"

GRAPH = {"fontsize": "20", "pad": "0.5", "nodesep": "0.7", "ranksep": "1.0", "splines": "spline"}
NODE = {"fontsize": "12"}
EDGE = {"fontsize": "11"}


def leaves(label=""):
    return Edge(label=label, color=LEAVES_MACHINE, fontcolor=LEAVES_MACHINE, style="bold")


def local(label=""):
    return Edge(label=label, color=LOCAL, fontcolor=LOCAL)


def internal(label=""):
    return Edge(label=label, color=INTERNAL, fontcolor=INTERNAL)


def store(label=""):
    return Edge(label=label, color=STORAGE, fontcolor=STORAGE, style="dashed")


def side(edge):
    """Edge to an external system that should not pull the main flow out of line."""
    edge._attrs["constraint"] = "false"
    return edge


BOX = {"fixedsize": "false", "labelloc": "c", "margin": "0.25,0.12", "width": "0", "height": "0"}


def step(label, fill="#e8f1fb"):
    return Node(label, shape="box", style="rounded,filled", fillcolor=fill, color="gray30", **BOX)


def decision(label):
    return Node(label, shape="diamond", style="filled", fillcolor="#fff3d6", color="gray30", **BOX)


def terminal(label):
    return Node(label, shape="box", style="rounded,filled,bold", fillcolor="#e3f5e1", color="gray30", **BOX)


def risk(label):
    return step(label, fill="#fbe3e3")


def deployment():
    with Diagram(
        "1. Deployment and data flows (docker compose, local Ollama)",
        filename="1_deployment",
        show=False,
        direction="LR",
        graph_attr=GRAPH,
        node_attr=NODE,
        edge_attr=EDGE,
    ):
        with Cluster("Your Mac (host)"):
            browser = User("Browser\nlocalhost:42110")
            ollama = Server("Ollama\n127.0.0.1:11434\nqwen3:4b")

            with Cluster("Docker network khoj-pia_default"):
                with Cluster("server (Khoj) port 42110 published\n--anonymous-mode --non-interactive"):
                    api = Fastapi("FastAPI app\n/api/* routers\nweb client")
                    admin = Django("Django admin\n/server/admin\n(not needed for local use,\nonly to change settings)")
                    models = Python("Local models\ngte-small (embeddings)\nmxbai-rerank-xsmall-v1")
                    jobs = Python("Background jobs\nschedule + APScheduler")

                db = Postgresql("database\npgvector/pgvector:pg15\n(not published)")
                sandbox = Python("sandbox\nTerrarium (Pyodide)")
                search = Server("search\nSearXNG")

                vol_db = Storage("volume khoj_db")
                vol_config = Storage("volume khoj_config\n/root/.khoj/khoj.log")
                vol_models = Storage("volume khoj_models\nHF model cache")

        with Cluster("Internet"):
            telemetry = Internet("khoj.beta.haletic.com\n/v1/telemetry")
            hf = Internet("Hugging Face Hub\n(model download)")
            engines = Internet("Search engines\n(queried by SearXNG)")
            sites = Internet("Any website\n(direct scraper)")

        browser >> local("HTTP, no login\n(login not needed for local use)") >> api
        browser >> local("admin login\n(not needed for local use)") >> admin
        api >> local("OpenAI-compatible API\nhost.docker.internal:11434/v1\nprompts with notes, memories, history") >> ollama

        api >> internal("SQL: users, files, entries + vectors,\nconversations, memories") >> db
        admin >> internal("SQL") >> db
        api >> internal("generated Python code") >> sandbox
        api >> internal("search query") >> search

        search >> leaves("search query") >> engines
        api >> leaves("fetch page") >> sites
        models >> leaves("first start only") >> hf
        jobs >> leaves("every 2 min:\nuser UUID, user agent, referer,\nhost, API name, chat metadata") >> telemetry

        db >> store() >> vol_db
        api >> store("DEBUG log file") >> vol_config
        models >> store() >> vol_models


def deployment_simple():
    """Short version of diagram 1 for the report, numbered flows are explained in the text."""
    with Diagram(
        "Khoj deployment and data leaving the computer",
        filename="1_deployment_simple",
        show=False,
        direction="TB",
        graph_attr={"fontsize": "22", "pad": "0.4", "nodesep": "0.9", "ranksep": "0.9", "splines": "spline", "dpi": "200"},
        node_attr={"fontsize": "15"},
        edge_attr={"fontsize": "20"},
    ):
        with Cluster("User's computer", graph_attr={"fontsize": "16"}):
            browser = User("Browser\n(no login)")
            ollama = Server("Ollama\nlocal LLM\ngemma3:4b")

            with Cluster("Docker", graph_attr={"fontsize": "16"}):
                server = Fastapi("Khoj server\n+ background jobs")
                db = Postgresql("Postgres\nnotes, chats,\nmemories")
                sandbox = Python("Code sandbox")
                search = Server("SearXNG")

        with Cluster("Internet", graph_attr={"fontsize": "16"}):
            engines = Internet("Search engines")
            sites = Internet("Websites")
            hf = Internet("Hugging Face")
            telemetry = Internet("Khoj telemetry\nserver")

        browser >> local() >> server
        server >> local("prompts") >> ollama
        server >> internal() >> db
        server >> internal() >> sandbox
        server >> internal() >> search

        def numbered(n):
            edge = leaves(n)
            edge._attrs["fontsize"] = "32"
            return edge

        search >> numbered("1") >> engines
        server >> numbered("2") >> sites
        server >> numbered("3") >> hf
        server >> numbered("4") >> telemetry


def startup():
    with Diagram(
        "2. Startup sequence",
        filename="2_startup",
        show=False,
        direction="TB",
        graph_attr={**GRAPH, "ranksep": "0.45", "nodesep": "0.5"},
        node_attr=NODE,
        edge_attr=EDGE,
    ):
        start = terminal("docker compose up database sandbox search server")

        with Cluster("docker compose (docker-compose.yml)"):
            db = step("database starts\nhealthcheck: pg_isready every 30 s, 5 retries")
            others = step("sandbox (Terrarium) and search (SearXNG)\nstart in parallel, nothing waits for them")
            server = step("server starts only after database is healthy\ncommand: --host 0.0.0.0 --port 42110 -vv\n--anonymous-mode --non-interactive")

        with Cluster("main.py, at import"):
            django = step("django.setup()\nmigrate --noinput   (create or upgrade all tables)\ncollectstatic --noinput")

        with Cluster("main.run()"):
            cli = step("parse CLI flags, set_state()\nstate.anonymous_mode = True")
            with Cluster("utils/initialization.py  initialization()"):
                admin = step("no admin yet: create admin user\nfrom KHOJ_ADMIN_EMAIL / KHOJ_ADMIN_PASSWORD\n(admin not needed for local use, only to change settings)")
                provider = decision("OPENAI_BASE_URL ends\nwith :11434/v1/ ?")
                models = step("provider = Ollama\nGET models from Ollama (models.list)\nregister each as ChatModel, e.g. qwen3:4b")
                default = decision("KHOJ_DEFAULT_CHAT_MODEL\nequals a ChatModel name?")
                set_default = step("set it as default chat model")
                no_default = risk("log error 'Chat model ... not found'\nno default chat model is set")
            sched = step("schedule jobs, polled every 60 s\nupload_telemetry every 2 min\nupdate_content_index every 22 to 25 h\ndelete_old_user_requests every 31 min\nwakeup_scheduler every 17 min")
            aps = step("APScheduler with DjangoJobStore (automations)\nelect schedule leader with ProcessLock")
            routes = decision("configure_routes()\nanonymous mode?")
            no_auth = risk("mount /api, /api/chat, /api/content, /api/memories, ...\n/auth router NOT mounted\n(login not needed for local use)")
            mounts = step("mount /server (Django admin, not needed for local use) and /static\nmiddleware: AuthenticationMiddleware,\nSessionMiddleware (KHOJ_DJANGO_SECRET_KEY)")
            init = step("configure.py  initialize_server()\nOpenAI client for the chat model API\nload gte-small + mxbai-rerank-xsmall-v1 (SentenceTransformer,\ndownloaded from Hugging Face on first start)\ncreate default agent, log 'Telemetry enabled'")
            ready = terminal("uvicorn listening on 0.0.0.0:42110")

        start >> db >> server
        start >> others
        server >> django >> cli >> admin >> provider
        provider >> Edge(label="yes") >> models >> default
        default >> Edge(label="yes") >> set_default >> sched
        default >> Edge(label="no", color=LEAVES_MACHINE, fontcolor=LEAVES_MACHINE) >> no_default >> sched
        sched >> aps >> routes
        routes >> Edge(label="yes (compose default)") >> no_auth >> mounts >> init >> ready


def chat_request():
    with Diagram(
        "3. One chat message (POST /api/chat)",
        filename="3_chat_request",
        show=False,
        direction="TB",
        graph_attr={**GRAPH, "ranksep": "0.45", "nodesep": "0.8"},
        node_attr=NODE,
        edge_attr=EDGE,
    ):
        browser = User("Browser")

        with Cluster("Khoj server  (routers/api_chat.py event_generator)\n[DB] = Postgres + pgvector   [LLM] = Ollama via host.docker.internal:11434"):
            auth = risk("1. AuthenticationMiddleware\nanonymous mode: every request is user 'default'\nwith 'authenticated' and 'premium' rights\n(login not needed for local use)")
            limit = step("2. rate limits\n20 per minute, 100 per day")
            history = step("3. load or create the Conversation, read chat history   [DB]")
            memories = decision("4. memory enabled?\nenable_memory default True")
            pull = step("pull recent memories\n+ vector search of memories   [DB]")
            tools = step("5. pick data sources and output format   [LLM]\naget_data_sources_and_output_format()")
            with Cluster("6. run the chosen tools"):
                notes = step("6a. Notes\nwrite search queries (extract_questions)   [LLM]\nembed with gte-small (local)\nvector search of Entry   [DB]\nrerank with cross-encoder (local)")
                online = step("6b. Online / Webpage\nsearch_online() via SearXNG container\nread_webpages() with direct scraper")
                code = step("6c. Code\nwrite Python   [LLM]\nrun in Terrarium container")
            answer = step("7. agenerate_chat_response()   [LLM]\nprompt: query, history, notes, memories, web results\nanswer is streamed to the browser")
            save = step("8. save_to_conversation_log()\nsave messages to Conversation   [DB]")
            extract = risk("9. ai_update_memories()\nextract facts about the user   [LLM]\nsave or delete UserMemory   [DB]\nlogs 'Creating memory: <fact>'")
            tele = risk("10. collect_telemetry()\nappend to in-memory state.telemetry")
            upload = risk("upload_telemetry() every 2 min\nlist is kept and resent while upload fails")

        with Cluster("Internet"):
            web = Internet("search engines,\nwebsites")
            telemetry = Internet("khoj.beta.haletic.com\n/v1/telemetry")

        browser >> local("message") >> auth >> limit >> history >> memories
        memories >> Edge(label="yes") >> pull >> tools
        memories >> Edge(label="no") >> tools
        tools >> notes
        tools >> online
        tools >> code
        tools >> Edge(label="no tool needed", style="dotted") >> answer
        notes >> answer
        online >> answer
        code >> answer
        answer >> save >> extract
        answer >> tele >> upload

        answer >> side(local("streamed reply")) >> browser
        online >> leaves("search queries via SearXNG,\ndirect page fetch") >> web
        upload >> leaves("user UUID, user agent, host,\nlatency, cost, tools used") >> telemetry


def content_indexing():
    with Diagram(
        "4. Adding notes and documents (PUT / PATCH /api/content)",
        filename="4_content_indexing",
        show=False,
        direction="LR",
        graph_attr={**GRAPH, "ranksep": "0.7"},
        node_attr=NODE,
        edge_attr=EDGE,
    ):
        browser = User("Browser\n(upload files)")

        with Cluster("Khoj server"):
            indexer = step("routers/api_content.py\nindexer()\nread uploaded files")
            regular = step("every 22 to 25 h\nupdate_content_index()\nfor all users")
            convert = step("configure_content()\nOrg, Markdown, PDF, Docx, Plaintext, Image\n(Notion, GitHub if configured)")
            chunk = step("text_to_entries\nsplit each file into entries")
            embed = step("embed_documents()\ngte-small, runs locally")

        db = Postgresql("Postgres + pgvector")

        browser >> local("files") >> indexer >> convert
        regular >> convert
        convert >> chunk >> embed
        chunk >> internal("FileObject: full raw text of each file") >> db
        embed >> internal("Entry: text chunk + vector, per user") >> db


if __name__ == "__main__":
    deployment()
    deployment_simple()
    startup()
    chat_request()
    content_indexing()
