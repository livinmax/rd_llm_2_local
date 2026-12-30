# jobless

jobless is a local document assistant for Windows. You point it at a folder of project files. It indexes those files on the machine, searches the index, and answers in a desktop chat window. The language model, embeddings, and reranker run locally. Project text stays in a local SQLite database.

The interface and replies are in English.

![Components](docs/solution.png)

## What it does

- Adds a document folder as a project and watches it for changes.
- Reads Office files, PDF, mail, markup, source code, and scans.
- Builds a full-text index and a FAISS vector index.
- Answers from retrieved excerpts and a case card of numbers, statuses, and table rows.
- Can call a linked agent: web search, SAP Help, SAP Community, SAP Developers, Outlook inbox, open browser pages, a screenshot, or a site URL.
- Keeps chats, token counts, and a short run report per project.
- Exports a chat to PDF, TXT, or Word.

## Components

The desktop window talks to a local FastAPI server. The chat service asks a router whether the files, an agent, or both are needed. RAG embeds the question, searches the project index, and reranks the hits. The local Qwen model writes one reply from those excerpts. Indexing runs in the background: files are read, scans go through OCR, and chunks are stored with vectors.

| Component | Role |
| --- | --- |
| Chat window and tray | Desktop UI for projects, chats, settings, and agents |
| Launcher | Starts the local server and opens the window |
| FastAPI | Local HTTP API on `127.0.0.1:8765` |
| Chat service | Builds one reply from history, retrieval, and agent text |
| Router | Chooses RAG, an agent, or both |
| RAG | e5 embeddings, FTS + FAISS search, BGE reranker, case card |
| Agents | Web search, SAP sites, Outlook, browser pages, screenshot, open URL |
| Qwen GGUF | Local answer model: 7B, optional 3B for factual replies |
| Folder sync | Watches the project folder and extracts text |
| OCR | Reads scans and images with RapidOCR |
| SQLite and FAISS | Registry, chats, chunks, and vectors in `data/` |
| Model files | GGUF and ONNX weights in `models_cache/` |

## Requirements

- Windows 10 or later
- Python 3.10
- About 8 GB of free disk space for the 7B model and the retrieval models
- CPU inference through llama.cpp; a GPU is not required

## Setup

```bat
py -3.10 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Model weights are not stored in this repository. Download them and place the files as follows.

| Role | Download | Put the files here |
| --- | --- | --- |
| Chat model | [Qwen2.5-Coder-7B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/tree/main) | `models_cache/qwen2.5-coder-7b-instruct-q4_k_m.gguf` |
| Optional smaller model | [Qwen2.5-3B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/tree/main) | `models_cache/qwen2.5-3b-instruct-q4_k_m.gguf` |
| Embeddings | [Xenova/multilingual-e5-base](https://huggingface.co/Xenova/multilingual-e5-base) | `models_cache/e5-base/model.onnx` and `tokenizer.json` |
| Reranker | [bge-reranker-v2-m3-ONNX](https://huggingface.co/onnx-community/bge-reranker-v2-m3-ONNX) | `models_cache/reranker/model.onnx` and `tokenizer.json` |

Use one complete GGUF file, not the `00001-of-00002` parts. For the ONNX models, copy the quantized `model.onnx` (or rename `onnx/model_quantized.onnx` to `model.onnx`) and the matching `tokenizer.json`.

`models_cache/manifest.json` lists the same download pages. RapidOCR installs with `requirements.txt` and uses its own bundled recognition models.

If the GGUF lives outside the project, set `LLM_HOME_WEIGHTS` to that folder, or write the folder path into `models_cache/weights.path`. That pointer file is local and is not committed.

## Run

```bat
.venv\Scripts\python.exe run.py
```

or double-click `run.bat`.

The app opens a chat window and a tray icon. Add a project, wait until indexing finishes, then ask a question about the files in that folder.

The server binds to `127.0.0.1:8765`. Set `LLM_HOME_PORT` to use another port.

## Models and privacy

- Inference is local. The chat model does not send project files to a hosted LLM API.
- Agent calls leave the machine only when you enable an agent that needs the network, such as web search or an SAP site.
- Outlook, browser, and screenshot agents read what is already open on this computer. They do not ask for a password.
- Runtime data lives in `data/`: the project registry, per-project SQLite files, FAISS indexes, logs, and exports. That folder is gitignored.

## Agents

Built-in agent files are in `agents/`. Each file is Markdown with a small header: `kind`, `keywords`, `input`, and `output`. A project can turn agents on or off. You can also add your own `.md` agent that points at an `http` or `https` endpoint.

## Repository layout

```
app/            FastAPI server, services, and the chat UI
agents/         Built-in agent prompts
models_cache/   Manifest and local model files (weights are gitignored)
scripts/        Diagram generator for the README
docs/           Component diagram
run.py          Starts the desktop app
requirements.txt
```

## License notes

Qwen, e5, BGE, and RapidOCR keep their own licenses on the download pages above. Review those terms before you redistribute the weights.
