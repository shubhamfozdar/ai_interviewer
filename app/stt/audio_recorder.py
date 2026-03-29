import sounddevice as sd
import numpy as np
from scipy.io.wavfile import write

fs = 44100
device_index = 7  # 👈 SET THIS AFTER STEP 1

stream = None


def start_stream():
    global stream

    if stream is None:
        stream = sd.InputStream(
            samplerate=fs,
            channels=1,
            dtype='int16',
            device=device_index  # 🔥 FIX
        )
        stream.start()


def stop_stream():
    global stream

    if stream:
        stream.stop()
        stream.close()
        stream = None


def record_audio(filename="input.wav", duration=4):
    global stream

    start_stream()

    print("🎤 Recording...")

    frames = []

    frames_needed = int(duration * fs / 1024)

    for _ in range(frames_needed):
        data, _ = stream.read(1024)
        frames.append(data)

    audio = np.concatenate(frames, axis=0)

    write(filename, fs, audio)

    print("✅ Recording done")

    return filename