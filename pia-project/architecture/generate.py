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


SIMPLE_GRAPH = {"fontsize": "22", "pad": "0.4", "nodesep": "0.9", "ranksep": "0.9", "splines": "spline", "dpi": "200"}


def numbered(n):
    edge = leaves(n)
    edge._attrs["fontsize"] = "32"
    return edge


def deployment_simple():
    """Short version of diagram 1 for the report, numbered flows are explained in the text."""
    with Diagram(
        "Khoj deployment and data leaving the computer",
        filename="1_deployment_simple",
        show=False,
        direction="TB",
        graph_attr=SIMPLE_GRAPH,
        node_attr={"fontsize": "15"},
        edge_attr={"fontsize": "20"},
    ):
        with Cluster("User's computer", graph_attr={"fontsize": "16"}):
            browser = User("Browser\nKhoj web app\n(no login)")
            ollama = Server("Ollama\nlocal LLM\ngemma3:4b")

            with Cluster("Docker", graph_attr={"fontsize": "16"}):
                server = Fastapi("Khoj server\n+ background jobs")
                db = Postgresql("Postgres\nnotes, chats,\nmemories")
                sandbox = Python("Code sandbox")
                search = Server("SearXNG")

        with Cluster("Internet", graph_attr={"fontsize": "16", "labelloc": "b"}):
            engines = Internet("Search engines\n(+ google.com check)")
            sites = Internet("Websites")
            downloads = Internet("Hugging Face, OpenAI\n(model files)")
            telemetry = Internet("Khoj telemetry\nserver")
            web_app_services = Internet("ipapi.co, Chatwoot,\nGoogle favicons")

        browser >> local() >> server
        server >> local("prompts") >> ollama
        server >> internal() >> db
        server >> internal() >> sandbox
        server >> internal() >> search

        search >> numbered("1") >> engines
        server >> numbered("2") >> sites
        server >> numbered("3") >> downloads
        server >> numbered("4") >> telemetry
        browser >> numbered("5") >> web_app_services


def deployment_simple_api():
    """Same as deployment_simple, but with an AI provider API instead of Ollama.
    Numbers 1 to 5 mean the same as in deployment_simple, 6 is new."""
    with Diagram(
        "Khoj with an AI provider API and data leaving the computer",
        filename="1_deployment_simple_api",
        show=False,
        direction="TB",
        graph_attr=SIMPLE_GRAPH,
        node_attr={"fontsize": "15"},
        edge_attr={"fontsize": "20"},
    ):
        with Cluster("User's computer", graph_attr={"fontsize": "16"}):
            browser = User("Browser\nKhoj web app\n(no login)")

            with Cluster("Docker", graph_attr={"fontsize": "16"}):
                server = Fastapi("Khoj server\n+ background jobs")
                db = Postgresql("Postgres\nnotes, chats,\nmemories")
                sandbox = Python("Code sandbox")
                search = Server("SearXNG")

        with Cluster("Internet", graph_attr={"fontsize": "16", "labelloc": "b"}):
            engines = Internet("Search engines\n(+ google.com check)")
            sites = Internet("Websites")
            downloads = Internet("Hugging Face, OpenAI\n(model files)")
            telemetry = Internet("Khoj telemetry\nserver")
            web_app_services = Internet("ipapi.co, Chatwoot,\nGoogle favicons")
            provider = Internet("AI provider\n(OpenAI, Anthropic,\nGoogle ...)")

        browser >> local() >> server
        server >> internal() >> db
        server >> internal() >> sandbox
        server >> internal() >> search

        search >> numbered("1") >> engines
        server >> numbered("2") >> sites
        server >> numbered("3") >> downloads
        server >> numbered("4") >> telemetry
        browser >> numbered("5") >> web_app_services
        server >> numbered("6") >> provider


def deployment_simple_cloud():
    """Khoj cloud, from Khoj's documentation only (not tested).
    Numbers 1, 2 and 6 mean the same as in the other two, 7 is new.
    3 and 4 stay inside Khoj's own systems, so they are not shown.
    5 comes from the web app and was only observed locally, so it is not shown."""
    with Diagram(
        "Khoj cloud and data leaving the computer (from documentation, not tested)",
        filename="1_deployment_simple_cloud",
        show=False,
        direction="TB",
        graph_attr=SIMPLE_GRAPH,
        node_attr={"fontsize": "15"},
        edge_attr={"fontsize": "20"},
    ):
        with Cluster("User's computer", graph_attr={"fontsize": "16"}):
            browser = User("Browser\n(Khoj account)")

        with Cluster("Internet", graph_attr={"fontsize": "16"}):
            with Cluster("Khoj cloud", graph_attr={"fontsize": "16", "labelloc": "b"}):
                server = Fastapi("Khoj server\n+ background jobs")
                db = Postgresql("Postgres\nnotes, chats,\nmemories, logs")

            engines = Internet("Search engines")
            sites = Internet("Websites")
            provider = Internet("AI provider\nchosen by Khoj")

        browser >> numbered("7") >> server
        server >> internal() >> db

        server >> numbered("1") >> engines
        server >> numbered("2") >> sites
        server >> numbered("6") >> provider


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


def memory_lifecycle():
    with Diagram(
        "5. How memories are written, read, used and deleted",
        filename="5_memory",
        show=False,
        direction="TB",
        graph_attr={**GRAPH, "ranksep": "0.5", "nodesep": "0.6"},
        node_attr=NODE,
        edge_attr=EDGE,
    ):
        browser = User("Browser")
        ollama = Server("Ollama\nlocal LLM")
        db = Postgresql("UserMemory table\nfact text + vector\nlinked to the user, not to a chat")

        with Cluster("Read  (start of every chat message)\nrouters/api_chat.py 977 to 983"):
            enabled_read = decision("memory on?\nais_memory_enabled()\ndatabase/adapters 1623\ndefault on")
            recent = step("pull_memories()\nnewest 10 changed in the last 7 days\ndatabase/adapters 2295")
            similar = step("search_memories()\nembed the question with gte-small (local)\nnearest 10 by vector distance\nwithin a distance threshold\ndatabase/adapters 2332")
            merged = step("relevant_memories\nboth lists without duplicates")

        with Cluster("Use"):
            block = risk("memories added to every prompt of this message\nas a list of date + fact\nprocessor/conversation/utils.py 824 to 830")
            calls = step("LLM calls that get the memories\npick tools (helpers 362)\nwrite web search queries (helpers 548)\npick web pages (helpers 479)\nsummarise web pages (helpers 679)\nwrite code, diagrams, image prompts\nfinal answer (helpers 1902)")

        with Cluster("Write"):
            enabled_write = decision("memory on?\nafter every reply, not for automations\nprocessor/conversation/utils.py 612 to 620")
            extract = risk("extract_facts_from_query()   [LLM]\nrouters/helpers.py 994\ninput: this question and reply\n+ the memories read above\noutput: facts to create, IDs to delete")
            save = step("save_memory()\nembed the fact (local)\ndatabase/adapters 2311")
            log = risk("log line 'Creating memory: <fact>'\n~/.khoj/khoj.log")

        with Cluster("Change or delete"):
            ui = step("Settings, Your Memories\nGET, PUT, DELETE /api/memories\nrouters/api_memories.py")
            switch = step("Settings switch\nPATCH /api/user/memory\nrouters/api.py 218\nstops use, keeps saved facts")
            chat_delete = risk("deleting a chat\ndoes not delete its facts")
            account = step("deleting the user\ndeletes all facts (CASCADE)")

        browser >> local("message") >> enabled_read
        enabled_read >> Edge(label="yes") >> recent >> merged
        enabled_read >> Edge(label="yes") >> similar >> merged
        db >> side(internal()) >> recent
        db >> side(internal()) >> similar
        merged >> block >> calls
        calls >> local("prompts") >> ollama
        calls >> Edge(label="after the reply") >> enabled_write
        enabled_write >> Edge(label="yes") >> extract
        extract >> side(local()) >> ollama
        extract >> Edge(label="create") >> save >> internal() >> db
        extract >> side(internal("delete IDs")) >> db
        save >> log
        browser >> side(local()) >> ui
        ui >> side(internal()) >> db
        browser >> side(local()) >> switch
        ui - Edge(style="invis") - switch
        chat_delete - Edge(style="invis") - account


def web_search():
    with Diagram(
        "6. When Khoj searches the web and what leaves the computer",
        filename="6_web_search",
        show=False,
        direction="TB",
        graph_attr={**GRAPH, "ranksep": "0.6", "nodesep": "0.6"},
        node_attr=NODE,
        edge_attr=EDGE,
    ):
        with Cluster("Browser  (chat page)"):
            browser = User("User types a message")
            locate = risk("on page load, the page asks ipapi.co\nfor city, region and country\nfrom the user's IP address\ninterface/web/app/common/utils.ts 13 to 16")
            research_switch = step("Research Mode switch on\nadds '/research' to the message\nchatInputArea.tsx 212")

        with Cluster("Khoj server  (routers/api_chat.py event_generator)"):
            command = decision("starts with a command?\nget_conversation_command()\nrouters/helpers.py 255")
            enabled = decision("web search set up?\nis_web_search_enabled()\nutils/helpers.py 807\nyes here, KHOJ_SEARXNG_URL is set")
            pick = step("aget_data_sources_and_output_format()   [LLM]\nrouters/helpers.py 362\nprompt: question, last 6 messages,\nmemories, attached files\nLLM chooses notes, online, webpage, code ...")
            research = step("research()  routers/research.py 476\napick_next_tool()   [LLM]  line 277\nup to 5 rounds (KHOJ_RESEARCH_ITERATIONS)\neach round may search or read pages")

            with Cluster("online  (processor/tools/online_search.py search_online() 56)"):
                queries = risk("generate_online_subqueries()   [LLM]\nrouters/helpers.py 548\nprompt: question, chat history, location,\nuser name if set, memories\nwrites up to 3 search queries")
                searx = step("search_with_searxng()  line 320\nsends each query + country code\nresults are snippets only\n(pages are not read unless KHOJ_AUTO_READ_WEBPAGE)")

            with Cluster("webpage  (read_webpages() 440)"):
                urls = step("infer_webpage_urls()   [LLM]\nrouters/helpers.py 479\nLLM picks the URL to read")
                scrape = step("scrape_webpage_with_fallback()  line 518\ndirect scraper (no API key set)")
                extract = step("extract_relevant_info()   [LLM]\nrouters/helpers.py 679\nsummarise the page for the question")

            answer = terminal("results go into the final answer prompt")

        search = Server("SearXNG container")

        with Cluster("Internet", graph_attr={"labelloc": "b"}):
            ipapi = Internet("ipapi.co")
            engines = Internet("search engines")
            sites = Internet("websites")

        browser >> local("message + city, region,\ncountry, timezone") >> command
        locate >> leaves("user's IP address") >> ipapi
        research_switch >> local() >> command

        command >> Edge(label="/online") >> queries
        command >> Edge(label="/webpage") >> urls
        command >> Edge(label="/research") >> research
        command >> Edge(label="none") >> enabled
        enabled >> Edge(label="yes, web tools offered") >> pick
        enabled >> Edge(label="no, without web tools", style="dotted") >> pick
        pick >> Edge(label="online") >> queries
        pick >> Edge(label="webpage") >> urls
        pick >> Edge(label="neither", style="dotted") >> answer
        research >> Edge(label="search_web") >> queries
        research >> Edge(label="read_webpage") >> urls

        queries >> searx >> internal("search queries,\ncountry code") >> search
        search >> leaves("search queries") >> engines
        urls >> scrape >> leaves("page request\nfrom the user's IP") >> sites
        scrape >> extract
        searx >> answer
        extract >> answer


def code_map():
    with Diagram(
        "7. Where things live in the code (src/khoj)",
        filename="7_code_map",
        show=False,
        direction="LR",
        graph_attr={**GRAPH, "ranksep": "1.0", "nodesep": "0.4"},
        node_attr=NODE,
        edge_attr=EDGE,
    ):
        browser = User("Browser\n(src/interface/web)")

        with Cluster("start"):
            main = step("main.py\nDjango setup, migrations,\nscheduler, starts the server")
            configure = step("configure.py\nlogin check, anonymous user,\nroutes, scheduled jobs,\ntelemetry upload")
            init = step("utils/initialization.py\nfirst start: admin user,\nOllama models, defaults")

        with Cluster("routers/  (HTTP endpoints)"):
            chat = step("api_chat.py\nPOST /api/chat\nevent_generator() runs one message")
            content = step("api_content.py\nupload and index files")
            memories_api = step("api_memories.py\nview, edit, delete memories")
            api = step("api.py\nsettings, memory switch")
            research = step("research.py\nresearch mode loop")
            helpers = risk("helpers.py\nLLM steps: pick tools, write queries,\nextract memories, final answer,\ntelemetry record")

        with Cluster("processor/  (the work)"):
            conv = step("conversation/utils.py\nbuild prompts, save chat,\nstart memory update")
            prompts = step("conversation/prompts.py\nall prompt texts")
            llm = step("conversation/openai/utils.py\ncalls the model\nthrough the OpenAI API")
            online = step("tools/online_search.py\nweb search, read pages")
            code = step("tools/run_code.py\nsend code to the sandbox")
            files = step("content/\nturn files into entries")
            embed = step("embeddings.py\nlocal embedding and\nrerank models")

        with Cluster("search and data"):
            text_search = step("search_type/text_search.py\nvector search of notes")
            adapters = step("database/adapters/__init__.py\nall database queries")
            models = step("database/models/__init__.py\ntables: chats, files,\nentries, memories, users")

        with Cluster("outside the server process"):
            ollama = Server("Ollama")
            sandbox = Python("Terrarium sandbox")
            searx = Server("SearXNG")
            db = Postgresql("Postgres")

        browser >> local() >> chat
        browser >> local() >> content
        browser >> local() >> memories_api
        browser >> local() >> api
        main >> configure
        main >> init
        chat >> helpers
        chat >> research >> helpers
        chat >> online
        chat >> code
        chat >> text_search
        helpers >> conv >> llm >> local("prompts") >> ollama
        helpers >> prompts
        online >> internal() >> searx
        code >> internal() >> sandbox
        content >> files >> embed
        text_search >> embed
        text_search >> adapters
        memories_api >> adapters
        api >> adapters
        conv >> adapters
        adapters >> internal() >> db
        adapters - Edge(style="dotted") - models


if __name__ == "__main__":
    deployment()
    deployment_simple()
    deployment_simple_api()
    deployment_simple_cloud()
    startup()
    chat_request()
    content_indexing()
    memory_lifecycle()
    web_search()
    code_map()
