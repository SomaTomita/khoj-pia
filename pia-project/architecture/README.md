# Khoj architecture diagrams

Diagrams of how Khoj starts and processes data, generated with [diagrams](https://github.com/mingrammer/diagrams).

| File | Shows |
|---|---|
| `1_deployment.png` | Containers, host services, volumes and every network flow |
| `1_deployment_simple.png` | Short version for the report, local model (our setup), numbered red arrows 1 to 4 from the Khoj server and 5 from the Khoj web app in the browser |
| `1_deployment_simple_api.png` | Same, with an AI provider API instead of Ollama, adds red arrow 6 (prompts) |
| `1_deployment_simple_cloud.png` | Khoj cloud, from documentation only, red arrow 7 (everything goes to Khoj), 3 to 5 not shown |
| `2_startup.png` | What happens from `docker compose up` until the server listens |
| `3_chat_request.png` | The steps of one chat message (`POST /api/chat`) |
| `4_content_indexing.png` | How uploaded notes and documents are stored and indexed |
| `5_memory.png` | How memories are written, read, used in prompts and deleted |
| `6_web_search.png` | When Khoj searches the web and what leaves the computer |
| `7_code_map.png` | Which file in `src/khoj` does what (for finding code, not for the report) |

To regenerate, run `python3 generate.py` in this folder (needs Graphviz and `pip install diagrams`).

## What version this describes

- **Source code**: this repository at upstream commit `ae229ca8` (Khoj `2.0.0-beta.28` or later). All line numbers below refer to this commit.
- **Configuration**: the `docker-compose.yml` of this repository with Ollama enabled (`OPENAI_BASE_URL=http://host.docker.internal:11434/v1/`).

The prebuilt image `ghcr.io/khoj-ai/khoj:latest` used by default in `docker-compose.yml` is **Khoj 1.42.10**, which is older than this source. They differ in places. For example, the telemetry of 1.42.10 also sends `client_host` (the client IP address), while the current source does not. To analyse and test exactly this code, build the server from source (see `../README.md`). The telemetry excerpt in `../evidence/2026-10-05-telemetry-khoj-1.42.10.md` comes from the 1.42.10 image.

## Legend

| Colour | Meaning |
|---|---|
| Red line | Data leaves your computer (goes to the Internet) |
| Green line | Between the browser, Khoj and Ollama on your own machine |
| Blue line | Between containers inside the Docker network |
| Dashed grey line | Written to a Docker volume |
| Red box (diagrams 2, 3, 5, 6, 7) | Step with a direct privacy relevance |

In diagrams 3, 5 and 6, `[LLM]` marks a step that sends a prompt to Ollama. In diagram 3, `[DB]` means the step reads or writes Postgres + pgvector.

## Code references

### docker-compose.yml

| Fact | Lines |
|---|---|
| Database healthcheck `pg_isready`, every 30 s, 5 retries | 10 to 14 |
| Server waits for a healthy database | 41 to 43 |
| Only port 42110 of the server is published (database, sandbox and search are not) | 49 to 54 |
| Volumes `khoj_config` (`/root/.khoj/`) and `khoj_models` (model caches) | 58 to 61 |
| Placeholder admin email, admin password and Django secret key | 71 to 74 |
| Sandbox and search URLs | 76, 80 |
| Telemetry disable line is commented out | 123 |
| Server command with `--anonymous-mode --non-interactive` | 125 |

### Startup (diagram 2)

| Step | File and lines |
|---|---|
| `django.setup()`, `migrate`, `collectstatic` at import | `src/khoj/main.py` around 39 to 58 |
| `set_state()` stores `anonymous_mode` | `src/khoj/main.py` `set_state()` |
| Admin user from `KHOJ_ADMIN_EMAIL` / `KHOJ_ADMIN_PASSWORD` | `src/khoj/utils/initialization.py` 26 to 38 |
| Ollama detected when `OPENAI_BASE_URL` ends with `:11434/v1/`, models listed with `models.list()` | `src/khoj/utils/initialization.py` 45 to 63 |
| Default chat model only set if `KHOJ_DEFAULT_CHAT_MODEL` matches a ChatModel name, otherwise an error is logged | `src/khoj/utils/initialization.py` 281 to 293 |
| Jobs: `upload_telemetry` every 2 min, `update_content_index_regularly` every 22 to 25 h, `delete_old_user_requests` every 31 min, `wakeup_scheduler` every 17 min | `src/khoj/configure.py` 417 to 497 |
| Jobs polled every 60 s | `src/khoj/main.py` `poll_task_scheduler()` |
| APScheduler with `DjangoJobStore`, leader election with `ProcessLock` | `src/khoj/main.py` `run()` |
| `/auth` router only mounted when not in anonymous mode | `src/khoj/configure.py` 341 to 345 |
| Middleware, session secret from `KHOJ_DJANGO_SECRET_KEY` | `src/khoj/configure.py` 360 to 406 |
| `initialize_server()`: OpenAI client, embedding and cross-encoder models, default agent, telemetry log line | `src/khoj/configure.py` 253 to 296 |
| Default models `thenlper/gte-small` and `mixedbread-ai/mxbai-rerank-xsmall-v1` | `src/khoj/database/models/__init__.py` 558, 566 |
| Local models loaded with `SentenceTransformer` (downloaded from Hugging Face on first use) | `src/khoj/processor/embeddings.py` 49 to 51 |

### Authentication

| Fact | File and lines |
|---|---|
| Session cookie, Bearer token and `client_id` are checked before the anonymous fallback | `src/khoj/configure.py` 119 to 215 |
| In anonymous mode, any request becomes user `default` with `authenticated` and `premium` | `src/khoj/configure.py` 218 to 228 |

### One chat message (diagram 3)

| Step | File and lines |
|---|---|
| Endpoint and rate limits (20 per minute, 100 per day) | `src/khoj/routers/api_chat.py` 1733 to 1746 |
| `event_generator()` | `src/khoj/routers/api_chat.py` 676 |
| 4. Memories pulled when `enable_memory` is on, default `True` | `api_chat.py` 977 to 983, `database/models/__init__.py` 645 |
| 5. Tool selection by LLM | `api_chat.py` 1002, `routers/helpers.py` 362 |
| 6a. Notes, `search_documents()` and `extract_questions()` | `api_chat.py` 1091, `routers/helpers.py` 1287, 1398 |
| Vector search and cross-encoder rerank | `src/khoj/search_type/text_search.py` 127, 192 to 244 |
| 6b. Online search providers in order Serper, Exa, Firecrawl, Google, SearXNG (only SearXNG is configured here) | `src/khoj/processor/tools/online_search.py` `search_online()` |
| Webpages read with the direct scraper when no scraper API key is set | `online_search.py` 518 to 545, `database/adapters/__init__.py` around 1537 |
| 6c. Code generated by LLM, executed in Terrarium (`KHOJ_TERRARIUM_URL`) | `src/khoj/processor/tools/run_code.py` 43, 53, 320 |
| 7. `agenerate_chat_response()` | `api_chat.py` 1392, `routers/helpers.py` 1902 |
| LLM calls go through the OpenAI client with the model's `api_base_url` | `routers/helpers.py` 1593 to 1628, `processor/conversation/openai/utils.py` |
| 8 and 9. Save conversation, then `ai_update_memories()` | `src/khoj/processor/conversation/utils.py` around 604 to 620 |
| Memory facts extracted by LLM and logged with `Creating memory: ...` | `routers/helpers.py` 994, 1038 to 1066 |
| 10. `collect_telemetry()` adds command, agent, cost, latency | `api_chat.py` 901 to 925 |
| Telemetry record fields: user agent, referer, host, user UUID (`server_id`), subscription, client | `routers/helpers.py` 197 to 232 |
| Upload every 2 min to `https://khoj.beta.haletic.com/v1/telemetry`, list only cleared after a successful upload | `configure.py` 433 to 456, `utils/constants.py` 12 |
| Telemetry off only with `KHOJ_TELEMETRY_DISABLE` | `utils/state.py` 33 |

### Content indexing (diagram 4)

| Step | File and lines |
|---|---|
| `PUT` and `PATCH /api/content`, `indexer()` | `src/khoj/routers/api_content.py` 75, 97, 544 |
| `configure_content()` with Org, Markdown, PDF, Docx, Plaintext, Image, Notion, GitHub converters | `routers/helpers.py` 3009 |
| Full raw text stored as `FileObject` | `src/khoj/processor/content/text_to_entries.py` 193 to 195 |
| Embeddings computed and `Entry` rows created | `text_to_entries.py` 183, 228 |

### Logs

| Fact | File and lines |
|---|---|
| Log file `~/.khoj/khoj.log` (inside the `khoj_config` volume), file handler at DEBUG level | `src/khoj/utils/cli.py` 14, `src/khoj/main.py` `run()` |
| Full telemetry payload written at DEBUG level before upload | `configure.py` `upload_telemetry()` |

### Memory (diagram 5)

| Fact | File and lines |
|---|---|
| Memories read at the start of each message when memory is on | `src/khoj/routers/api_chat.py` 977 to 983 |
| Memory on or off from server `memory_mode` and user `enable_memory`, on when nothing is set | `src/khoj/database/adapters/__init__.py` 1623 |
| `pull_memories()` newest 10 changed in the last 7 days | `database/adapters/__init__.py` 2295 |
| `search_memories()` nearest 10 by cosine distance to the question, within a distance threshold | `database/adapters/__init__.py` 2332 |
| Memories added to the prompt as `<retrieved_memories>` with date and fact | `src/khoj/processor/conversation/utils.py` 824 to 830 |
| LLM steps that receive memories, including web search query writing | `src/khoj/routers/helpers.py` 362, 479, 548, 679, 1902 and others |
| `ai_update_memories()` called after each saved reply, skipped for automations | `processor/conversation/utils.py` 612 to 620 |
| Facts to create and IDs to delete chosen by the LLM | `routers/helpers.py` 994 to 1066, prompt in `processor/conversation/prompts.py` 1306 |
| `UserMemory` linked to user and agent, not to a conversation | `src/khoj/database/models/__init__.py` 855 to 864 |
| View, edit and delete memories | `src/khoj/routers/api_memories.py` |
| Memory switch only sets `enable_memory`, saved facts stay | `src/khoj/routers/api.py` 218 to 238 |

### Web search (diagram 6)

| Fact | File and lines |
|---|---|
| Slash commands `/online`, `/webpage`, `/research` | `src/khoj/routers/helpers.py` 255 to 277 |
| Research Mode switch adds `/research` to the message | `src/interface/web/app/components/chatInputArea/chatInputArea.tsx` 210 to 212 |
| Web tools only offered when a search provider is set (here `KHOJ_SEARXNG_URL`) | `src/khoj/utils/helpers.py` 807, `routers/helpers.py` 388 |
| Research loop, up to `KHOJ_RESEARCH_ITERATIONS` (default 5) rounds | `src/khoj/routers/research.py` 277, 476, 498 |
| Search query prompt gets question, chat history, location, user name and memories | `routers/helpers.py` 548 to 600 |
| SearXNG request with query and country code | `src/khoj/processor/tools/online_search.py` 320 to 333 |
| Result pages only read when `KHOJ_AUTO_READ_WEBPAGE` is set | `online_search.py` 51, 137 to 139 |
| Chat page looks up city, region and country at `https://ipapi.co/json` from the browser | `src/interface/web/app/common/utils.ts` 13 to 16, 44 to 51 |
| Location sent with every chat message | `src/interface/web/app/chat/page.tsx` 217 to 221, 521 to 531 |

### Other setups (diagram 1 variants)

| Fact | File and lines |
|---|---|
| A chat model provider is only added when its environment variable is set (`OPENAI_BASE_URL` or `OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`) | `src/khoj/utils/initialization.py` 45 to 47, 115, 141 |
| All API key lines are commented out in `docker-compose.yml`, our override sets only Ollama | `docker-compose.yml` 89 to 91 |
| Full question and answer written to the log after each turn | `src/khoj/processor/conversation/utils.py` 625 to 631 |
| Log file `/root/.khoj/khoj.log` at DEBUG level, kept in volume `khoj_config` | `src/khoj/main.py` 141 to 146, `src/khoj/utils/cli.py` 14 |

`1_deployment_simple_cloud.png` is based on Khoj's documentation only. We have not tested Khoj cloud and do not know which AI providers it uses.

## Not shown

These features exist in the code but are off or unused with our configuration, so the diagrams leave them out.

- Login with Google or email (only mounted outside anonymous mode)
- Operator / computer use (the `computer` service is not started)
- Image generation, speech to text, Twilio phone, billing
- Paid search and scraper APIs (Serper, Exa, Firecrawl, Olostep, Google)
- Email sending for automations (needs `RESEND_API_KEY`)
- Notion and GitHub sync (only if configured)
- Research mode in diagram 3 (it is shown in diagram 6)
