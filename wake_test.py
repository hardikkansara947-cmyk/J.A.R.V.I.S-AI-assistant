import sounddevice as sd
import numpy as np
import subprocess
import threading

from openwakeword.model import Model

RATE = 16000
BLOCK = 1280
MIC_DEVICE = 8

PIPER_MODEL = "/home/hardik/jarvis/voices/en_US-lessac-medium.onnx"
OUTPUT_WAV = "/home/hardik/jarvis/wake_reply.wav"

wake_event = threading.Event()


print("🧠 Loading wake-word model...")
model = Model()

print("🎙️ Listening...")
print("Say: HEY JARVIS")
print("Press Ctrl+C to stop.\n")


def callback(indata, frames, time, status):
    if status:
        print(status)

    audio = (indata[:, 0] * 32767).astype(np.int16)

    predictions = model.predict(audio)

    score = predictions.get("hey_jarvis", 0)

    if score > 0.5:
        print(f"🔥 HEY JARVIS DETECTED! score={score:.2f}")
        wake_event.set()


try:
    with sd.InputStream(
        samplerate=RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE,
        blocksize=BLOCK,
        callback=callback
    ):
        while not wake_event.wait(0.1):
            pass

except KeyboardInterrupt:
    print("\nStopped.")
    raise SystemExit


print("\n🔊 JARVIS: Yes, I'm listening.")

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
    input="Yes, I'm listening.",
    text=True,
    check=True
)

subprocess.run(["paplay", OUTPUT_WAV], check=True)

print("✅ Wake-word test complete.")
