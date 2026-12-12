import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel

SAMPLE_RATE = 16000
SECONDS = 5
MIC_DEVICE = 8

print("🧠 Loading Whisper...")
model = WhisperModel(
    "base.en",
    device="cpu",
    compute_type="int8"
)

print("\n🎙️ Speak for 5 seconds...")

audio = sd.rec(
    int(SECONDS * SAMPLE_RATE),
    samplerate=SAMPLE_RATE,
    channels=1,
    dtype="float32",
    device=MIC_DEVICE
)

sd.wait()

audio = np.squeeze(audio)

print("🧠 Transcribing...")

segments, info = model.transcribe(
    audio,
    beam_size=5
)

text = " ".join(
    segment.text.strip()
    for segment in segments
)

print(f"\nYou said: {text}")
