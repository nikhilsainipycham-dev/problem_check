from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import uuid
import wave

import gradio as gr

# ---------------------------------------------------------------------
# VoiceForgeAI paths and configuration
# ---------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
OUTPUTS = ROOT / "outputs"
UPLOADS = ROOT / "uploads"

for folder in (MODELS, OUTPUTS, UPLOADS):
    folder.mkdir(parents=True, exist_ok=True)

VOICE_MODELS = {
    "Male – Pratham": MODELS / "hi_IN-pratham-medium.onnx",
    "Female – Priyamvada": MODELS / "hi_IN-priyamvada-medium.onnx",
}

_whisper_model = None


# ---------------------------------------------------------------------
# Speech recognition: English audio -> English transcript
# ---------------------------------------------------------------------

def get_whisper():
    global _whisper_model

    if _whisper_model is None:
        from faster_whisper import WhisperModel

        # CPU int8 is suitable for a Windows PC with modest RAM / no NVIDIA GPU.
        _whisper_model = WhisperModel(
            "tiny",
            device="cpu",
            compute_type="int8",
            cpu_threads=max(1, min(4, os.cpu_count() or 2)),
        )

    return _whisper_model


def transcribe_audio(audio_path, progress):
    if not audio_path or not Path(audio_path).is_file():
        raise ValueError("Please upload an English audio file first.")

    progress(0.10, desc="Loading speech recognition model...")
    model = get_whisper()

    progress(0.25, desc="Recognizing English speech...")
    segments, info = model.transcribe(
        str(audio_path),
        language="en",
        beam_size=1,
        vad_filter=True,
        condition_on_previous_text=False,
    )

    transcript_parts = [
        segment.text.strip()
        for segment in segments
        if segment.text and segment.text.strip()
    ]
    transcript = " ".join(transcript_parts).strip()

    if not transcript:
        raise RuntimeError(
            "No clear English speech was detected. Try a clearer audio file."
        )

    return transcript


# ---------------------------------------------------------------------
# Translation: English text -> Hindi text
# ---------------------------------------------------------------------

def translate_en_hi(text):
    if not text or not text.strip():
        raise ValueError("There is no English text to translate.")

    try:
        # Import Argos only when translation is requested.
        import argostranslate.translate as argos_translate

        installed_languages = argos_translate.get_installed_languages()