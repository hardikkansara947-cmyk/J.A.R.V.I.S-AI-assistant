import sounddevice as sd
import numpy as np
from openwakeword.model import Model

RATE = 16000
BLOCK = 1280
MIC_DEVICE = 8

print("🧠 Loading wake-word models...")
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
        print(f"🔥 HEY JARVIS DETECTED!  score={score:.2f}")

with sd.InputStream(
    samplerate=RATE,
    channels=1,
    dtype="float32",
    device=MIC_DEVICE,
    blocksize=BLOCK,
    callback=callback
):
    while True:
        sd.sleep(1000)
