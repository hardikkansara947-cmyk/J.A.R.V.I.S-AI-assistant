import sounddevice as sd
import numpy as np
import requests
import subprocess
import sys
import queue
import threading
import os
from pathlib import Path

from faster_whisper import WhisperModel
from openwakeword.model import Model

from tools.actions import handle_command
from tools.android_wifi import start_android_connection


# ============================================================
# CONFIGURATION
# ============================================================

MIC_SAMPLE_RATE = 48000
SAMPLE_RATE = 16000

MIC_DEVICE = int(os.getenv("JARVIS_MIC_DEVICE", "8"))
BLOCK_SIZE = 4800

START_THRESHOLD = 0.008
SILENCE_THRESHOLD = 0.0045
SILENCE_DURATION = 1.5

MAX_RECORDING_TIME = 15

PRE_ROLL_SECONDS = 0.8

PRE_ROLL_BLOCKS = int(
    PRE_ROLL_SECONDS
    * MIC_SAMPLE_RATE
    / BLOCK_SIZE
)

WAKE_THRESHOLD = 0.35

LLM_URL = (
    "http://127.0.0.1:8080/v1/chat/completions"
)

PROJECT_ROOT = Path(__file__).resolve().parent

# Read the same Piper model configuration as the startup manager.
import json

try:
    _setup_config = json.loads(
        (PROJECT_ROOT / ".jarvis_setup.json").read_text(encoding="utf-8")
    )
except (OSError, json.JSONDecodeError):
    _setup_config = {}

PIPER_MODEL = os.getenv(
    "JARVIS_PIPER_MODEL",
    _setup_config.get(
        "piper_model",
        str(PROJECT_ROOT / "voices" / "en_US-lessac-medium.onnx"),
    ),
)
OUTPUT_WAV = os.getenv(
    "JARVIS_OUTPUT_WAV",
    str(PROJECT_ROOT / "jarvis_reply.wav")
)


# ============================================================
# AUDIO RESAMPLING
# ============================================================

def resample_audio(
    audio,
    source_rate,
    target_rate
):

    if source_rate == target_rate:

        return audio.astype(
            np.float32
        )

    if len(audio) == 0:

        return np.array(
            [],
            dtype=np.float32
        )

    source_length = len(audio)

    target_length = int(
        round(
            source_length
            * target_rate
            / source_rate
        )
    )

    if target_length <= 1:

        return np.array(
            [audio[0]],
            dtype=np.float32
        )

    source_positions = np.linspace(
        0,
        source_length - 1,
        num=source_length
    )

    target_positions = np.linspace(
        0,
        source_length - 1,
        num=target_length
    )

    resampled = np.interp(
        target_positions,
        source_positions,
        audio
    )

    return resampled.astype(
        np.float32
    )


# ============================================================
# LOAD WHISPER
# ============================================================

# ============================================================
# VOICE MODELS
# ============================================================

whisper = None
wake_model = None


def initialize_voice_models():

    global whisper
    global wake_model

    # --------------------------------------------------------
    # WHISPER
    # --------------------------------------------------------

    if whisper is None:

        print(
            "🧠 Loading Whisper Small on CPU (INT8)..."
        )

        whisper = WhisperModel(
            "small.en",
            device="cpu",
            compute_type="int8"
        )

        print(
            "✅ Whisper loaded on CPU."
        )

    # --------------------------------------------------------
    # WAKE WORD
    # --------------------------------------------------------

    if wake_model is None:

        print(
            "🧠 Loading wake-word model..."
        )

        wake_model = Model()

        print(
            "✅ Wake-word model loaded."
        )

    return True


# ============================================================
# CONVERSATION MEMORY
# ============================================================

messages = [
    {
        "role": "system",
        "content": (
            "You are JARVIS, a natural and "
            "intelligent personal AI assistant. "
            "Speak naturally and concisely. "
            "Do not claim to have abilities or "
            "tools you have not actually been given."
        )
    }
]


# ============================================================
# WAKE WORD
# ============================================================

def wait_for_wake_word():

    print(
        "\n🟢 JARVIS is sleeping."
    )

    print(
        "🎙️ Say: HEY JARVIS"
    )

    wake_event = threading.Event()

    def callback(
        indata,
        frames,
        time,
        status
    ):

        if status:

            print(status)

        if wake_event.is_set():

            return

        audio_48k = (
            indata[:, 0].copy()
        )

        audio_16k = resample_audio(
            audio_48k,
            MIC_SAMPLE_RATE,
            SAMPLE_RATE
        )

        audio = (
            audio_16k * 32767
        ).astype(
            np.int16
        )

        predictions = (
            wake_model.predict(
                audio
            )
        )

        score = predictions.get(
            "hey_jarvis",
            0
        )

        if (
            score > WAKE_THRESHOLD
            and not wake_event.is_set()
        ):

            print(
                "🔥 HEY JARVIS DETECTED!"
                f" score={score:.2f}"
            )

            wake_event.set()

    with sd.InputStream(
        samplerate=MIC_SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE,
        blocksize=BLOCK_SIZE,
        callback=callback
    ):

        while not wake_event.wait(
            0.1
        ):

            pass


# ============================================================
# TEXT TO SPEECH
# ============================================================

def speak(text):

    if text is None:

        print(
            "⚠️ JARVIS returned no response."
        )

        return

    text = str(text).strip()

    if not text:

        print(
            "⚠️ JARVIS returned an empty response."
        )

        return

    print(
        f"\n🔊 JARVIS: {text}"
    )

    try:

        subprocess.run(
            [
                sys.executable,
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
            [
                "paplay",
                OUTPUT_WAV
            ],
            check=True
        )

    except subprocess.CalledProcessError as e:

        print(
            f"❌ Piper/audio error: {e}"
        )

    except Exception as e:

        print(
            f"❌ Speech error: {e}"
        )


# ============================================================
# RECORD USER SPEECH
# ============================================================

def record_until_silence():

    audio_queue = queue.Queue()

    def callback(
        indata,
        frames,
        time,
        status
    ):

        if status:

            print(status)

        audio_queue.put(
            indata[:, 0].copy()
        )

    print(
        "\n🎤 Listening..."
    )

    chunks = []

    pre_roll = []

    speaking = False

    silence_time = 0

    with sd.InputStream(
        samplerate=MIC_SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE,
        blocksize=BLOCK_SIZE,
        callback=callback
    ):

        elapsed = 0

        while (
            elapsed
            < MAX_RECORDING_TIME
        ):

            audio_48k = (
                audio_queue.get()
            )

            rms = float(
                np.sqrt(
                    np.mean(
                        audio_48k ** 2
                    )
                )
            )

            block_duration = (
                BLOCK_SIZE
                / MIC_SAMPLE_RATE
            )

            elapsed += block_duration

            # ------------------------------------------------
            # WAITING FOR SPEECH
            # ------------------------------------------------

            if not speaking:

                pre_roll.append(
                    audio_48k
                )

                if (
                    len(pre_roll)
                    > PRE_ROLL_BLOCKS
                ):

                    pre_roll.pop(0)

                if (
                    rms
                    >= START_THRESHOLD
                ):

                    speaking = True

                    chunks.extend(
                        pre_roll
                    )

                    print(
                        "🎙️ Speech detected..."
                    )

            # ------------------------------------------------
            # RECORDING SPEECH
            # ------------------------------------------------

            else:

                chunks.append(
                    audio_48k
                )

                if (
                    rms
                    < SILENCE_THRESHOLD
                ):

                    silence_time += (
                        block_duration
                    )

                    if (
                        silence_time
                        >= SILENCE_DURATION
                    ):

                        break

                else:

                    silence_time = 0

    # --------------------------------------------------------
    # NOTHING RECORDED
    # --------------------------------------------------------

    if not chunks:

        return ""

    audio_48k = np.concatenate(
        chunks
    )

    # --------------------------------------------------------
    # 48 kHz → 16 kHz
    # --------------------------------------------------------

    audio = resample_audio(
        audio_48k,
        MIC_SAMPLE_RATE,
        SAMPLE_RATE
    )

    # --------------------------------------------------------
    # WHISPER
    # --------------------------------------------------------

    print(
        "🧠 Transcribing with RTX 4050..."
    )

    try:

        segments, info = (
            whisper.transcribe(
                audio,
                beam_size=5
            )
        )

        text = " ".join(
            segment.text.strip()
            for segment in segments
        ).strip()

        return text

    except Exception as e:

        print(
            f"❌ Whisper error: {e}"
        )

        return ""


# ============================================================
# ASK LOCAL QWEN
# ============================================================

def ask_jarvis(user_text):

    messages.append(
        {
            "role": "user",
            "content": user_text
        }
    )

    try:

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

        reply = (
            data["choices"][0]["message"]
            ["content"]
            .strip()
        )

        if not reply:

            return (
                "I didn't get a response "
                "from my language model."
            )

        messages.append(
            {
                "role": "assistant",
                "content": reply
            }
        )

        return reply

    except requests.exceptions.RequestException as e:

        print(
            f"❌ LLM connection error: {e}"
        )

        return (
            "I can't reach my local "
            "language model right now."
        )

    except Exception as e:

        print(
            f"❌ LLM error: {e}"
        )

        return (
            "I encountered an error "
            "while processing that."
        )


# ============================================================
# PROCESS USER COMMAND
# ============================================================

def process_user_command(user_text):

    handled, response = (
        handle_command(
            user_text
        )
    )

    if handled:

        print(
            f"\n⚙️ ACTION: {response}"
        )

        return response

    return ask_jarvis(
        user_text
    )


# ============================================================
# START ANDROID
# ============================================================

def start_jarvis():

    print(
        """
================================
        JARVIS ONLINE
================================
"""
    )

    print(
        "⚡ Whisper GPU: ENABLED"
    )

    print(
        "🎙️ Wake word: HEY JARVIS"
    )

    print(
        "🤖 PC actions: ENABLED"
    )

    print(
        "📱 Android Companion: ENABLED"
    )

    print(
        "🧠 Local LLM: ENABLED"
    )

    print(
        "🔊 Piper TTS: ENABLED"
    )


# ============================================================
# FULL VOICE MODE
# ============================================================

def run_voice_mode():

    from jarvis_startup import JarvisStartup

    startup = JarvisStartup()

    try:

        startup.start()

    except Exception as e:

        print(
            f"\n❌ JARVIS startup failed: {e}"
        )

        startup.shutdown()

        return

    start_jarvis()

    while True:

        try:

            # ----------------------------------------------
            # WAIT FOR HEY JARVIS
            # ----------------------------------------------

            wait_for_wake_word()

            # ----------------------------------------------
            # WAKE RESPONSE
            # ----------------------------------------------

            speak(
                "Yes, I'm listening."
            )

            # ----------------------------------------------
            # RECORD COMMAND
            # ----------------------------------------------

            user_text = (
                record_until_silence()
            )

            if not user_text:

                print(
                    "⚠️ I didn't hear anything."
                )

                continue

            print(
                f"\n👤 You: {user_text}"
            )

            # ----------------------------------------------
            # EXIT
            # ----------------------------------------------

            if (
                user_text
                .lower()
                .strip()
                in {
                    "exit",
                    "quit",
                    "goodbye",
                    "stop"
                }
            ):

                speak(
                    "Goodbye."
                )

                break

            # ----------------------------------------------
            # PROCESS
            # ----------------------------------------------

            reply = (
                process_user_command(
                    user_text
                )
            )

            # ----------------------------------------------
            # ALWAYS SPEAK RESPONSE
            # ----------------------------------------------

            speak(
                reply
            )

        except KeyboardInterrupt:

            print(
                "\n\n🛑 JARVIS stopped."
            )

            break

        except Exception as e:

            print(
                f"\n❌ Error: {e}"
            )

            continue


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    run_voice_mode()
