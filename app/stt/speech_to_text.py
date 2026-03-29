from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def transcribe_audio(audio_path: str) -> str:
    with open(audio_path, "rb") as audio:
        result = client.audio.transcriptions.create(
            file=audio,
            model="whisper-large-v3",
            language="en"
        )
    return result.text
