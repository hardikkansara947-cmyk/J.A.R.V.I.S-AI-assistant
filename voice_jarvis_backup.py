import sounddevice as sd
import numpy as np
import requests
import subprocess
import queue
import time

from faster_whisper import WhisperModel


# =========================
# JARVIS CONFIG
# =========================

SAMPLE_RATE = 16000
MIC_DEVICE = 8

LLM_URL = "http://127.0.0.1:8080/v1/chat/completions"

PIPER_MODEL = "/home/hardik/jarvis/voices/en_US-lessac-medium.onnx"
OUTPUT_WAV = "/home/hardik/jarvis/jarvis_reply.wav"


# =========================
# VOICE DETECTION
# =========================

BLOCK_SIZE = 1600          # 0.1 second
START_THRESHOLD = 0.008
SILENCE_THRESHOLD = 0.0045

SILENCE_DURATION = 1.0
MAX_RECORDING_TIME = 15

PRE_ROLL_SECONDS = 0.5
PRE_ROLL_BLOCKS = int(PRE_ROLL_SECONDS * 10)


# =========================
# LOAD WHISPER
# =========================

print("🧠 Loading Whisper...")

whisper = WhisperModel(
    "base.en",
    device="cpu",
    compute_type="int8"
)

print("✅ Whisper loaded")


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
# ASK QWEN
# =========================

def ask_jarvis(text):

    messages.append({
        "role": "user",
        "content": text
    })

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

    messages.append({
        "role": "assistant",
        "content": reply
    })

    return reply


# =========================
# PIPER TTS
# =========================

def speak(text):

    print("🔊 JARVIS:", text)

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
# RECORD USING PERSISTENT STREAM
# =========================

def record_until_silence():

    audio_queue = queue.Queue()

    def callback(indata, frames, time_info, status):

        if status:
            print("⚠️ Mic:", status)

        audio_queue.put(
            indata[:, 0].copy()
        )

    print("🎙️ Listening...")

    pre_roll = []

    recording = False
    recorded_audio = []

    silence_time = 0.0
    recording_start = None

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE,
        blocksize=BLOCK_SIZE,
        callback=callback
    ):

        while True:

            audio = audio_queue.get()

            volume = float(
                np.sqrt(np.mean(audio ** 2))
            )

            # -------------------------
            # WAITING FOR SPEECH
            # -------------------------

            if not recording:

                pre_roll.append(audio)

                if len(pre_roll) > PRE_ROLL_BLOCKS:

                    pre_roll.pop(0)

                if volume >= START_THRESHOLD:

                    print("🗣️ Speech detected...")

                    recording = True
                    recording_start = time.time()

                    recorded_audio.extend(pre_roll)

                    pre_roll = []

                continue

            # -------------------------
            # RECORDING
            # -------------------------

            recorded_audio.append(audio)

            if volume < SILENCE_THRESHOLD:

                silence_time += BLOCK_SIZE / SAMPLE_RATE

            else:

                silence_time = 0.0

            # -------------------------
            # END OF SPEECH
            # -------------------------

            if silence_time >= SILENCE_DURATION:

                break

            # -------------------------
            # MAXIMUM RECORDING TIME
            # -------------------------

            if time.time() - recording_start >= MAX_RECORDING_TIME:

                print("⏱️ Maximum recording time reached.")

                break

    if not recorded_audio:

        return ""

    audio = np.concatenate(recorded_audio)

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
# MAIN LOOP
# =========================

print()
print("🤖 JARVIS is ready.")
print("🎙️ Speak normally.")
print("🛑 Say 'exit' or 'quit' to stop.")
print()


while True:

    try:

        text = record_until_silence()

        if not text:

            continue

        print("👤 You:", text)

        if text.lower() in [
            "exit",
            "quit",
            "goodbye",
            "stop"
        ]:

            speak(
                "Goodbye. I will be here when you need me."
            )

            break

        reply = ask_jarvis(text)

        speak(reply)

        print()

    except KeyboardInterrupt:

        print("\n🛑 JARVIS stopped.")

        break

    except Exception as e:

        print("❌ Error:", e)
