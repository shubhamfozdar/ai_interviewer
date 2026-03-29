import asyncio
import websockets
import sounddevice as sd
import numpy as np
import queue
import json

# ── Audio settings (must match main.py) ──────────────────────────────────────
SAMPLE_RATE   = 16000
CHANNELS      = 1
CHUNK_SECONDS = 0.5
CHUNK_FRAMES  = int(SAMPLE_RATE * CHUNK_SECONDS)
DTYPE         = "int16"

# ── Shared state ──────────────────────────────────────────────────────────────
audio_queue  = queue.Queue()
stop_sending = asyncio.Event()   # set when receive loop exits
is_recording = asyncio.Event()   # controlled by server messages


def mic_callback(indata: np.ndarray, frames: int, time, status):
    """Sounddevice audio callback — runs in a C thread, must be lock-free."""
    if status:
        print(f"  [mic] {status}")
    if is_recording.is_set():
        audio_queue.put(indata.tobytes())


async def send_audio(websocket):
    """Forward mic chunks to the server while is_recording is set."""
    loop = asyncio.get_event_loop()
    while not stop_sending.is_set():
        if not is_recording.is_set():
            await asyncio.sleep(0.02)
            continue
        try:
            # get() with timeout so we can re-check stop_sending
            data = await loop.run_in_executor(
                None, lambda: audio_queue.get(timeout=0.2)
            )
            await websocket.send(data)
        except queue.Empty:
            continue
        except websockets.exceptions.ConnectionClosed:
            break


async def receive_messages(websocket):
    """
    Receive JSON control frames from server and act on them.
    NO blocking calls (input / sleep) inside this coroutine.
    """
    while True:
        try:
            raw = await websocket.recv()

            try:
                msg     = json.loads(raw)
                action  = msg.get("action", "info")
                message = msg.get("message", "")
            except json.JSONDecodeError:
                action  = "info"
                message = raw

            # ── Dispatch on action ────────────────────────────────────────
            if action == "start_recording":
                # Flush any stale audio first
                while not audio_queue.empty():
                    try:
                        audio_queue.get_nowait()
                    except queue.Empty:
                        break
                is_recording.set()
                print(f"\n🔴 {message}")

            elif action == "stop_recording":
                is_recording.clear()
                print(f"\n⏹  {message}")

            elif action == "score":
                print("\n" + "═" * 55)
                print("📊  INTERVIEW EVALUATION")
                print("═" * 55)
                try:
                    score = json.loads(message)
                    # Scores
                    scores = score.get("scores", {})
                    if scores:
                        print("\n  Scores (out of 10):")
                        for k, v in scores.items():
                            print(f"    {k.replace('_', ' ').title():<35} {v}")
                    # Strengths
                    for label, key in [("Strengths", "strengths"),
                                       ("Weaknesses", "weaknesses"),
                                       ("Suggestions", "suggestions")]:
                        items = score.get(key, [])
                        if items:
                            print(f"\n  {label}:")
                            for item in items:
                                print(f"    • {item}")
                    # Overall
                    overall = score.get("overall_feedback", "")
                    if overall:
                        print(f"\n  Overall: {overall}")
                except Exception:
                    print(message)
                print("═" * 55)

            else:  # "info"
                print(f"\n🤖  {message}")

        except websockets.exceptions.ConnectionClosedOK:
            print("\n✅ Interview finished successfully.")
            break
        except websockets.exceptions.ConnectionClosedError as e:
            print(f"\n❌ Connection closed: {e}")
            break
        except Exception as e:
            print(f"\n⚠️  Receive error: {e}")
            break

    stop_sending.set()
    is_recording.clear()


async def run(screen_share: bool):
    param = "yes" if screen_share else "no"
    uri   = f"ws://127.0.0.1:8000/ws/interview?screen={param}"

    print(f"\n🔗 Connecting → {uri}")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype=DTYPE,
        blocksize=CHUNK_FRAMES,
        callback=mic_callback,
    ):
        try:
            async with websockets.connect(uri, ping_interval=None) as websocket:
                print("🟢 Connected!\n")
                # Run sender and receiver concurrently
                await asyncio.gather(
                    send_audio(websocket),
                    receive_messages(websocket),
                )
        except ConnectionRefusedError:
            print("❌ Server not running — start it with:  uvicorn main:app --reload")
        except Exception as e:
            print(f"❌ Error: {e}")

    print("\n🔴 Mic closed. Goodbye!")


# ── Entry point — ALL blocking input() calls BEFORE asyncio.run() ────────────
if __name__ == "__main__":
    print("═" * 55)
    print("  🎙️  AI Interviewer  (Challenge 1)")
    print("═" * 55)
    print("  • Speak freely — stops after 5 s of silence")
    print("  • 5 adaptive LLM follow-up questions")
    print("  • Final score: technical depth, clarity, originality")
    print("═" * 55)

    # ✅ Plain blocking input() — safe here because asyncio hasn't started yet
    ans          = input("\n🖥️  Are you sharing your screen? (yes/no): ").strip().lower()
    screen_share = ans in ("yes", "y")
    print("  Screen share:", "ON ✅" if screen_share else "OFF")
    print()

    asyncio.run(run(screen_share))