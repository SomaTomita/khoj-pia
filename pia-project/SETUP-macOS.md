# Running Khoj locally on macOS (team guide)

This setup is for macOS only. The scripts use macOS tools (Homebrew, `open`, `hdiutil`) and stop with an error on other systems.

## Setup on macOS (first time)

```bash
./pia-project/setup.sh
```

This one command finishes the whole setup. It installs Docker Desktop and Ollama if they are missing (it asks whether to use Homebrew or the official installers, and may ask for your Mac password), starts Ollama, downloads the `gemma3:4b` model, configures Khoj and opens http://localhost:42110. It skips anything already done, so it is safe to run again.

You need about 10 GB of free disk space and ideally 16 GB of RAM.

## Daily use

```bash
./pia-project/dev.sh          # start Khoj
./pia-project/dev.sh logs     # follow the Khoj server logs
./pia-project/dev.sh stop     # stop Khoj
./pia-project/dev.sh stop-all # stop Khoj and Ollama
./pia-project/dev.sh reset    # stop Khoj and delete all its data
```

## Model

We use `gemma3:4b` because it answers quickly. Khoj calls the model several times per question, and on an Apple M2 laptop replying to "hello" took about 18 seconds with `gemma3:4b` and about 7.5 minutes with `qwen3:4b`. With `qwen3`, the first of Khoj's steps alone took about 3 minutes. Both `qwen3` models reason at length before each answer.

To use another model, run `./pia-project/dev.sh reset` and then `MODEL=llama3.2:3b ./pia-project/dev.sh`.
