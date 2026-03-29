import pyttsx3

def speak(text: str):
    """
    Reinitialise pyttsx3 on every call.
    This avoids the Windows COM/thread handle issue when speak() is called
    from asyncio.to_thread() (a worker thread that is different each time).
    """
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()
    engine.stop()