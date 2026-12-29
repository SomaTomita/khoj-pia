# One question, step by step

This follows the original version of Khoj, before our prototypes.

Example question. "Given tomorrow's weather in Leuven, can I cycle to the library?"

The numbers in brackets are the red arrows of Figure 1. Arrow 6 exists only with an AI API.

| # | Who | What happens | Leaves the computer, local | Leaves the computer, API |
|---|---|---|:---:|:---:|
| 0 | Web app to ipapi.co | When the chat page opens, the web app looks up the user's city, region and country from their IP address | yes (5) | yes (5) |
| 1 | Browser to Khoj | Sends the question (with the location from step 0) | no | no |
| 2 | Khoj reads from its database | Takes out the facts it saved about this user in earlier chats (the 10 newest from the last 7 days and the 10 closest to the question). The closest ones are found by gte-small, a small model from Hugging Face that runs on the computer | no | no |
| 3 | Khoj to Ollama or AI API | Asks which tools to use (see below). The facts from step 2 are sent along | no | yes (6) |
| 4 | Ollama or AI API to Khoj | Answers `{"source": ["online"], "output": "text"}` | no | yes (6) |
| 5 | Khoj to Ollama or AI API | Asks for search queries, since the model picked `online`. The facts from step 2, the location and the chat history are sent along | no | yes (6) |
| 6 | Ollama or AI API to Khoj | Answers `["Leuven weather tomorrow"]` | no | yes (6) |
| 7 | Khoj to google.com | Checks the Internet connection before searching | yes (1) | yes (1) |
| 8 | Khoj to SearXNG to search engines | Khoj runs the web search itself | yes (1) | yes (1) |
| 9 | Khoj to Ollama or AI API | Adds the search results and asks for the answer. The facts from step 2 are sent along again | no | yes (6) |
| 10 | Ollama or AI API to Khoj to browser | The answer, with its sources | no | yes (6) |
| 11 | Web app to Google | When the user opens the sources, the web app loads an icon for each cited website from Google, so Google receives every cited domain | yes (5) | yes (5) |
| 12 | Khoj to Ollama or AI API | Sends this chat and the facts from step 2, and asks which new facts about the user to keep | no | yes (6) |
| 13 | Khoj writes to its database | Saves the new facts as memories, without asking. They will come back in step 2 of later chats | no | no |
| 14 | Khoj to Khoj telemetry server | A short usage record for this question (user ID, page address with the conversation ID, tools used) is sent with the next upload, every few minutes | yes (4) | yes (4) |

With the local model, steps 0, 7, 8, 11 and 14 leave the computer (arrows 1, 4 and 5). With an AI API, the seven model steps leave it too (arrow 6).

Arrows not in this example

- 2. Websites. Khoj reads a web page itself when the model picks `webpage`.
- 3. Hugging Face and OpenAI. Khoj contacts Hugging Face for its two search models every time it starts, and downloads a tokenizer from OpenAI with the first chat. This is not part of a question.
- 5. Chatwoot. The web app loads this support widget on the settings page, not during a question.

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
