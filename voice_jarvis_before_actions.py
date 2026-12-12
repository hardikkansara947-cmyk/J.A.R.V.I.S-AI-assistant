import sounddevice as sd
import numpy as np
import requests
import subprocess
import queue
import threading

from faster_whisper import WhisperModel
from openwakeword.model import Model


# =========================
# SETTINGS
# =========================

SAMPLE_RATE = 16000
MIC_DEVICE = 8

BLOCK_SIZE = 1600

START_THRESHOLD = 0.008
SILENCE_THRESHOLD = 0.0045
SILENCE_DURATION = 1.0
MAX_RECORDING_TIME = 15

PRE_ROLL_SECONDS = 0.5
PRE_ROLL_BLOCKS = int(PRE_ROLL_SECONDS * 10)

LLM_URL = "http://127.0.0.1:8080/v1/chat/completions"

PIPER_MODEL = "/home/hardik/jarvis/voices/en_US-lessac-medium.onnx"
OUTPUT_WAV = "/home/hardik/jarvis/jarvis_reply.wav"


# =========================
# LOAD MODELS
# =========================

print("🧠 Loading Whisper...")
whisper = WhisperModel(
    "base.en",
    device="cpu",
    compute_type="int8"
)

print("🧠 Loading wake-word model...")
wake_model = Model()

print("✅ Models loaded.")


# =========================
# CONVERSATION MEMORY
# =========================

messages = [
    {
        "role": "system",
        "content": (
            "You are JARVIS, a natural and intelligent personal AI assistant. "
            "Speak naturally and concisely. "
            "Do not claim to have abilities or tools you have not actually been given."
        )
    }
]


# =========================
# WAKE WORD
# =========================

def wait_for_wake_word():

    print("\n🟢 JARVIS is sleeping.")
    print("🎙️ Say: HEY JARVIS")

    wake_event = threading.Event()

    def callback(indata, frames, time, status):

        if status:
            print(status)

        # Ignore any further detections once JARVIS has already woken up
        if wake_event.is_set():
            return

        audio = (indata[:, 0] * 32767).astype(np.int16)

        predictions = wake_model.predict(audio)

        score = predictions.get("hey_jarvis", 0)

        if score > 0.5 and not wake_event.is_set():

            print(f"🔥 HEY JARVIS DETECTED! score={score:.2f}")

            wake_event.set()

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE,
        blocksize=1280,
        callback=callback
    ):

        while not wake_event.wait(0.1):
            pass


# =========================
# TEXT TO SPEECH
# =========================

def speak(text):

    print(f"\n🔊 JARVIS: {text}")

    subprocess.run(
        [
            "python3",
            "-m",
            "piper",
            "-m",
            PIPER_MODEL,
            "-f",
            OUTPUT_WAV
        ],
        input=text,
        text=True,
        check=True
    )

    subprocess.run(
        ["paplay", OUTPUT_WAV],
        check=True
    )


# =========================
# LISTEN FOR USER
# =========================

def record_until_silence():

    audio_queue = queue.Queue()

    def callback(indata, frames, time, status):

        if status:
            print(status)

        audio_queue.put(indata[:, 0].copy())

    print("\n🎤 Listening...")

    chunks = []
    pre_roll = []

    speaking = False
    silence_time = 0

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE,
        blocksize=BLOCK_SIZE,
        callback=callback
    ):

        elapsed = 0

        while elapsed < MAX_RECORDING_TIME:

            audio = audio_queue.get()

            rms = float(np.sqrt(np.mean(audio ** 2)))

            elapsed += BLOCK_SIZE / SAMPLE_RATE

            if not speaking:

                pre_roll.append(audio)

                if len(pre_roll) > PRE_ROLL_BLOCKS:
                    pre_roll.pop(0)

                if rms >= START_THRESHOLD:

                    speaking = True

                    chunks.extend(pre_roll)

                    print("🎙️ Speech detected...")

            else:

                chunks.append(audio)

                if rms < SILENCE_THRESHOLD:

                    silence_time += BLOCK_SIZE / SAMPLE_RATE

                    if silence_time >= SILENCE_DURATION:
                        break

                else:

                    silence_time = 0

    if not chunks:
        return ""

    audio = np.concatenate(chunks)

    print("🧠 Transcribing...")

    segments, info = whisper.transcribe(
        audio,
        beam_size=5
    )

    text = " ".join(
        segment.text.strip()
        for segment in segments
    ).strip()

    return text


# =========================
# ASK QWEN
# =========================

def ask_jarvis(user_text):

    messages.append(
        {
            "role": "user",
            "content": user_text
        }
    )

    response = requests.post(
        LLM_URL,
        json={
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 300
        },
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    reply = data["choices"][0]["message"]["content"].strip()

    messages.append(
        {
            "role": "assistant",
            "content": reply
        }
    )

    return reply


# =========================
# MAIN JARVIS LOOP
# =========================

print("\n================================")
print("        JARVIS ONLINE")
print("================================")

while True:

    try:

        # Wait for "Hey JARVIS"
        wait_for_wake_word()

        # Confirm wake-up
        speak("Yes, I'm listening.")

        # Listen to actual question
        user_text = record_until_silence()

        if not user_text:

            print("⚠️ I didn't hear anything.")

            continue

        print(f"\n👤 You: {user_text}")

        # Exit commands
        if user_text.lower().strip() in {
            "exit",
            "quit",
            "goodbye",
            "stop"
        }:

            speak("Goodbye.")

            break

        # Ask local Qwen
        reply = ask_jarvis(user_text)

        # Speak answer
        speak(reply)

    except KeyboardInterrupt:

        print("\n\n🛑 JARVIS stopped.")

        break

    except Exception as e:

        print(f"\n❌ Error: {e}")
