# 🎙️ InterviewIQ – Real-Time AI Interview Evaluator  ----------->  AI Interviewer

An intelligent, real-time AI-powered interview system that evaluates students on their projects using live audio, optional screen capture via OCR, adaptive follow-up questions, and a detailed scoring report — all over WebSocket.

---

## 🚀 Quick Start — How to Run

### 1. Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.10+ |
| Tesseract OCR | Latest (Windows: `C:\Program Files\Tesseract-OCR\tesseract.exe`) |
| PortAudio | Required by PyAudio / sounddevice |

Install Tesseract OCR from: https://github.com/UB-Mannheim/tesseract/wiki

### 2. Clone & Install Dependencies

```bash
git clone https://github.com/your-username/ai-interviewer.git
cd ai-interviewer

pip install -r requirements.txt
```

### 3. Set Up Environment Variables

Create a `.env` file in the root directory:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Get your free Groq API key at: https://console.groq.com

### 4. Start the Server

```bash
uvicorn main:app --reload
```

The server will start at `http://127.0.0.1:8000`

### 5. Run the Client

In a **new terminal**:

```bash
python client.py
```

You will be prompted:

```
🖥️  Are you sharing your screen? (yes/no):
```

- Type `yes` to enable screen capture + OCR (extracts project code/text from your screen)
- Type `no` to use audio transcript only

The interview will begin automatically. Speak when prompted 🔴, stop when you see ⏹.

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Workflow Diagram](#-workflow-diagram)
- [File Structure](#-file-structure)
- [Module Breakdown](#-module-breakdown)
- [API Reference](#-api-reference)
- [Configuration](#-configuration)
- [Tech Stack](#-tech-stack)
- [Sample Output](#-sample-output)

---

## 🧠 Overview

The AI Interviewer is a full-stack real-time application that:

1. Connects to the student's microphone over a **WebSocket**
2. Optionally **captures and OCRs the student's screen** to understand their project
3. Transcribes speech using **Groq Whisper** (whisper-large-v3)
4. Generates **adaptive, project-specific questions** using LLaMA 3.1 (via Groq)
5. Conducts up to **5 dynamic follow-up rounds** using a **LangGraph** state machine
6. Produces a **structured JSON evaluation** with scores, strengths, weaknesses, and suggestions

---

## ✨ Features

- 🎤 **Real-time audio streaming** over WebSocket (no file uploads needed)
- 🖥️ **Screen capture + OCR** using PyAutoGUI + Tesseract to read project code on screen
- 🤖 **LLM-driven adaptive questioning** — questions are unique to the student's project
- 🔁 **LangGraph state machine** for structured multi-turn interview flow
- 📊 **Detailed scoring report** — technical depth, clarity, originality, implementation understanding
- 🔇 **Silence detection** — auto-stops recording after 5 seconds of silence
- 🗣️ **Text-to-speech responses** via pyttsx3 (interviewer speaks the questions aloud)
- ✅ **Duplicate question prevention** built-in

---

## 🔄 Workflow Diagram

```mermaid
flowchart TD
    A([🖥️ Client Starts]) --> B{Screen Share?}
    B -- Yes --> C[📸 Capture Screenshot\nscreen_capture.py]
    B -- No --> E
    C --> D[🔍 OCR Text Extraction\nscreen_ocr.py]
    D --> E[🔗 WebSocket Connection\nws://127.0.0.1:8000/ws/interview]

    E --> F[🎤 Start Audio Recording\naudio_recorder.py / sounddevice]
    F --> G[📡 Stream Audio Chunks\nto FastAPI Server]
    G --> H[✍️ Transcribe Speech\nGroq Whisper whisper-large-v3]

    H --> I[🧠 LangGraph Interview Graph\ngraph.py]

    I --> J[🤔 ask_question Node\nnodes.py]
    J --> K{Is content\ntechnical?}
    K -- No --> L([⏭️ Skip Question])
    K -- Yes --> M[💬 Generate Project-Specific\nQuestion via LLaMA 3.1]
    M --> N[🗣️ TTS: Speak Question\nspeaker.py pyttsx3]
    N --> O[🔴 Server: start_recording\nWS Message to Client]

    O --> P[🎙️ Student Answers\nAudio Stream]
    P --> Q[✍️ Transcribe Answer\nGroq Whisper]
    Q --> R[🔁 follow_up Node\nnodes.py]
    R --> S[💬 Generate Follow-up\nQuestion via LLaMA 3.1]
    S --> T{More rounds?\nmax 5}
    T -- Yes --> N
    T -- No --> U

    U[📊 Score Interview\nscoring.py] --> V[🧮 LLaMA 3.1 Evaluates\nAll Questions + Answers]
    V --> W[📋 JSON Score Report\nscores + strengths + weaknesses]
    W --> X[📡 WS: Send Score\nto Client]
    X --> Y([✅ Interview Complete])

    style A fill:#4CAF50,color:#fff
    style Y fill:#4CAF50,color:#fff
    style L fill:#FF9800,color:#fff
    style I fill:#2196F3,color:#fff
    style U fill:#9C27B0,color:#fff
```

---

## 📁 File Structure

```
AI_INTERVIEWER/
│
├── main.py                        # FastAPI app + WebSocket endpoint (entry point)
├── client.py                      # Terminal client — mic streaming + display
├── requirements.txt               # Python dependencies
├── README.md                      # Project documentation
├── .env                           # API keys (not committed to git)
├── .gitignore                     # Git ignore rules
│
└── app/
    ├── interview/
    │   ├── graph.py               # LangGraph interview state machine
    │   ├── nodes.py               # LangGraph nodes: ask_question, follow_up
    │   └── scoring.py             # Final scoring prompt + LLM call
    │
    ├── llm/
    │   └── groq_llm.py            # Groq / LangChain LLM setup (LLaMA 3.1)
    │
    ├── models/
    │   └── state.py               # InterviewState dataclass
    │
    ├── ocr/
    │   ├── screen_capture.py      # PyAutoGUI screenshot
    │   └── screen_ocr.py          # OpenCV + Tesseract OCR
    │
    ├── stt/
    │   ├── audio_recorder.py      # Sounddevice mic stream management
    │   └── speech_to_text.py      # Groq Whisper transcription
    │
    └── tts/
        └── speaker.py             # pyttsx3 text-to-speech
```

---

## 🧩 Module Breakdown

### `client.py` — Terminal Client

The user-facing client that runs in the terminal. It:

- Opens a **sounddevice** input stream for real-time mic capture
- Connects to the FastAPI WebSocket server
- Runs two async coroutines concurrently:
  - `send_audio()` — streams mic chunks to the server whenever `is_recording` is set
  - `receive_messages()` — listens for JSON control frames from the server
- Handles all server messages: `start_recording`, `stop_recording`, `info`, `score`
- Renders the final score report in a formatted table in the terminal

**Key design:** All blocking calls (`input()`) happen **before** `asyncio.run()` to avoid event loop conflicts.

---

### `main.py` — FastAPI Server *(entry point)*

The WebSocket server that orchestrates the entire interview. It:

- Exposes `GET /ws/interview?screen=yes|no`
- On connection: optionally triggers screen capture + OCR
- Sends `start_recording` / `stop_recording` control frames to the client
- Receives audio byte chunks and accumulates them
- Transcribes audio via Groq Whisper after silence detection
- Drives the LangGraph interview graph for Q&A rounds
- Calls the scoring module and sends the final `score` frame

---

### `graph.py` — LangGraph State Machine

Defines the interview flow as a directed graph with two nodes:

```
ask → follow_up → END
```

- **`ask`** node: generates the first project-specific question
- **`follow_up`** node: generates a follow-up based on the last answer
- The graph is compiled and reused for each interview session

---

### `nodes.py` — Interview Logic Nodes

Contains the two LangGraph node functions:

**`ask_question(state)`**
- Receives the full transcript and previous questions
- Prompts LLaMA 3.1 to ask ONE new, project-specific question
- Returns `"NO_QUESTION"` if the content is non-technical
- Prevents duplicate questions

**`follow_up(state)`**
- Receives the last question and the student's last answer
- Prompts LLaMA 3.1 for a relevant follow-up question
- Stays on the same topic — no generic questions

---

### `scoring.py` — Evaluation Engine

After all rounds are complete, sends the full interview transcript, questions, and answers to LLaMA 3.1 for evaluation. Returns a **structured JSON** with:

| Field | Description |
|---|---|
| `scores.technical_depth` | 0–10: How deep is the technical knowledge? |
| `scores.clarity` | 0–10: How clearly did the student explain? |
| `scores.originality` | 0–10: Is the project original/creative? |
| `scores.implementation_understanding` | 0–10: Does the student understand their own implementation? |
| `strengths` | Array of bullet-point strengths |
| `weaknesses` | Array of identified weaknesses |
| `suggestions` | Actionable improvement suggestions |
| `overall_feedback` | Short summary paragraph |

---

### `models/state.py` — Interview State

A Python `dataclass` that holds all interview session data:

```python
@dataclass
class InterviewState:
    extracted_content: str   # OCR text from screen (or empty string)
    transcript: str          # Full speech-to-text transcript
    questions: List[str]     # All questions asked so far
    answers: List[str]       # All student answers so far
    score: Dict              # Final evaluation result
```

---

### `groq_llm.py` — LLM Configuration

Sets up the `ChatGroq` LangChain instance using:

- **Model:** `llama-3.1-8b-instant`
- **Temperature:** `0.3` (low, for consistent interview behaviour)
- **API Key:** loaded from `.env` via `python-dotenv`

---

### `ocr/screen_capture.py` — Screenshot

Uses `pyautogui.screenshot()` to take a full-screen capture and saves it as `screenshot.png`.

---

### `ocr/screen_ocr.py` — Text Extraction from Screen

Uses **OpenCV** to preprocess the screenshot (converts to grayscale) and **Tesseract** to extract all visible text. This is how the AI "reads" the student's project code on screen.

> ⚠️ **Windows Note:** Requires Tesseract installed at `C:\Program Files\Tesseract-OCR\tesseract.exe`. Update the path in `app/ocr/screen_ocr.py` for Linux/macOS.

---

### `stt/audio_recorder.py` — Mic Stream Manager

Manages a persistent `sounddevice.InputStream` for low-latency mic recording. Supports:

- `start_stream()` — opens and starts the device stream
- `stop_stream()` — closes the stream cleanly
- `record_audio(filename, duration)` — records for a fixed duration and saves as `.wav`

> ⚠️ Set `device_index` to your mic's index. Run `python -c "import sounddevice; print(sounddevice.query_devices())"` to find it.

---

### `stt/speech_to_text.py` — Transcription

Sends a `.wav` audio file to **Groq's Whisper API** (`whisper-large-v3`) for English transcription. Returns a plain text string.

---

### `tts/speaker.py` — Text-to-Speech

Uses `pyttsx3` to speak interview questions aloud. Re-initialises the engine on every call to avoid Windows COM/thread handle issues when called from `asyncio.to_thread()`.

---

## 🌐 API Reference

### WebSocket Endpoint

```
WS /ws/interview?screen=yes|no
```

**Query Parameters:**

| Parameter | Values | Description |
|---|---|---|
| `screen` | `yes` / `no` | Enable screen capture + OCR |

**Server → Client Messages (JSON):**

| `action` | `message` | Description |
|---|---|---|
| `info` | String | General status update / interviewer question text |
| `start_recording` | String | Signal client to start streaming mic audio |
| `stop_recording` | String | Signal client to stop streaming |
| `score` | JSON string | Final evaluation report |

**Client → Server:**

Raw binary audio chunks (`int16`, 16 kHz, mono) sent as WebSocket binary frames while recording is active.

---

## ⚙️ Configuration

| Setting | Location | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | `.env` | — | Required. Your Groq API key |
| `SAMPLE_RATE` | `client.py` | `16000` | Audio sample rate (Hz) |
| `CHUNK_SECONDS` | `client.py` | `0.5` | Audio chunk size in seconds |
| `device_index` | `app/stt/audio_recorder.py` | `7` | Mic device index (change to your mic) |
| `tesseract_cmd` | `app/ocr/screen_ocr.py` | Windows path | Path to Tesseract executable |
| LLM model | `app/llm/groq_llm.py` | `llama-3.1-8b-instant` | Groq model name |
| Temperature | `app/llm/groq_llm.py` | `0.3` | LLM creativity level |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Web Framework** | FastAPI + Uvicorn |
| **Real-time Comms** | WebSockets |
| **LLM Provider** | Groq (LLaMA 3.1 8B Instant) |
| **Speech-to-Text** | Groq Whisper (whisper-large-v3) |
| **Text-to-Speech** | pyttsx3 |
| **Interview Orchestration** | LangGraph + LangChain |
| **Audio Capture** | sounddevice + PyAudio |
| **Screen Capture** | PyAutoGUI |
| **OCR** | OpenCV + Tesseract |
| **Env Management** | python-dotenv |

---

## 📊 Sample Output

```
═══════════════════════════════════════════════════════
📊  INTERVIEW EVALUATION
═══════════════════════════════════════════════════════

  Scores (out of 10):
    Technical Depth                     8
    Clarity                             7
    Originality                         9
    Implementation Understanding        7

  Strengths:
    • Strong understanding of the data pipeline
    • Creative use of LangGraph for stateful Q&A
    • Well-articulated explanation of WebSocket flow

  Weaknesses:
    • Could not explain the silence detection threshold
    • Limited discussion of error handling

  Suggestions:
    • Add logging for dropped audio frames
    • Explore streaming LLM responses for lower latency
    • Consider replacing pyttsx3 with a cloud TTS for quality

  Overall: The student demonstrated solid project ownership
  and technical depth, particularly around the audio pipeline.
  Minor gaps in error handling and edge cases noted.

═══════════════════════════════════════════════════════
```

---

## 🔑 Getting a Groq API Key

1. Go to https://console.groq.com
2. Sign up for a free account
3. Navigate to **API Keys** → **Create API Key**
4. Copy the key into your `.env` file

Groq's free tier is generous and sufficient for development and testing.

---

## 📝 License

MIT License — feel free to fork, modify, and build on this project.

---

## 🙌 Acknowledgements

- [Groq](https://groq.com) — ultra-fast LLM inference
- [LangGraph](https://github.com/langchain-ai/langgraph) — stateful agent orchestration
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) — open-source OCR engine
- [FastAPI](https://fastapi.tiangolo.com) — modern async Python web framework
