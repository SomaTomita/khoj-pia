# One question, step by step

What happens inside Khoj for one chat message, in our local setup (Figure 1, Ollama with gemma3:4b). Line numbers refer to upstream commit `ae229ca8`.

Example question

> "Given tomorrow's weather in Leuven, can I cycle to the library?"

## The main idea

The model only reads text and writes text. It never connects to the Internet, opens a file or reads the database. When we say the model "decides", it means the model writes a short answer like `{"source": ["online"]}` and Khoj reads it and does the work. Every search, page request and database write is done by the Khoj server.

## Steps

"Model" is Ollama in our setup, or an AI provider API (OpenAI, Anthropic, Google ...) in the other setup. The last two columns say whether the step leaves the user's computer in each setup.

| # | Who | What happens | Local model | AI API |
|---|---|---|:---:|:---:|
| 1 | Browser → Khoj | Sends the question (with the user's city and country) | no | no |
| 2 | Khoj → database | Takes out the facts it saved about this user in earlier chats (the 10 newest from the last 7 days and the 10 closest to the question). The closest ones are found by gte-small, a small model downloaded once from Hugging Face that runs on the computer | no | no |
| 3 | Khoj → model | Asks which tools to use ([see below](#the-tool-choice-in-steps-3-and-4)). The facts from step 2 are sent along | no | **yes** |
| 4 | Model → Khoj | Answers `{"source": ["online"], "output": "text"}` | no | **yes** |
| 5 | Khoj → model | Asks for search queries. The facts from step 2, the location and the chat history are sent along | no | **yes** |
| 6 | Model → Khoj | Answers `["Leuven weather tomorrow"]` | no | **yes** |
| 7 | Khoj → SearXNG → search engines | Khoj runs the web search itself (flow 1) | **yes** | **yes** |
| 8 | Khoj → model | Adds the search results and asks for the answer. The facts from step 2 are sent along again | no | **yes** |
| 9 | Model → Khoj → browser | The answer | no | **yes** |
| 10 | Khoj → database | Saves the question and the answer in this chat | no | no |
| 11 | Khoj → model | Sends this chat and the facts from step 2, and asks which new facts about the user to keep | no | **yes** |
| 12 | Khoj → database | Saves the new facts as memories, without asking. They will come back in step 2 of later chats | no | no |
| 13 | Khoj → log file | Writes the full question and answer, and each new fact from step 12, to the log file (`~/.khoj/khoj.log`) | no | no |
| 14 | Khoj → Khoj telemetry server | A short usage record for this question (user ID, page address with the conversation ID, tools used) is sent with the next upload, every few minutes (flow 4) | **yes** | **yes** |

In this example the model is called four times (steps 3, 5, 8 and 11). With the local model, steps 7 and 14 leave the computer.

## The tool choice in steps 3 and 4

`"source"` is where to get the information. It is a list, so several can be picked.

| Choice | Meaning |
|---|---|
| `general` | Answer without looking anything up |
| `notes` | Search the notes the user uploaded |
| `online` | Search the web |
| `webpage` | Open and read a specific web page |
| `code` | Write Python and run it in the sandbox |

`"output"` is the form of the answer.

| Choice | Meaning |
|---|---|
| `text` | Answer in words |
| `image` | Make a picture |
| `diagram` | Draw a diagram |

## What changes with other setups

| Setup | Steps 3 to 11 (model calls) | Step 7 (search) |
|---|---|---|
| Local model (ours) | Stay on the computer | Khoj searches through SearXNG |
| Khoj cloud | Happen on Khoj's servers and their AI provider | Done by Khoj's servers |

## Notes

1. Hugging Face is not part of a question. Khoj downloads its two small search models when it starts (`src/khoj/configure.py` 262 to 285).
2. Step 1 sends the location only if the browser could look it up at ipapi.co. We found this in the code and have not checked it in a live run yet.
3. Steps 11 and 12 run only when memory is on, which is the default.
4. Which tool the model picks can vary. With the Research Mode switch on, steps 3 and 4 are skipped. Instead the model picks the next tool in each round (`src/khoj/routers/research.py` 277), steps 5 to 7 repeat up to 5 times (line 498), and step 8 runs once at the end.
