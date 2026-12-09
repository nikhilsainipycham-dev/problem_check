from pathlib import Path
import os
import re
import subprocess
import sys
import uuid
import wave
import unicodedata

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
# Text cleanup: remove invalid Unicode before it reaches Piper/eSpeak
# ---------------------------------------------------------------------

def clean_tts_text(text):
    """
    Convert input to safe Unicode text.
    In particular, remove lone UTF-16 surrogate code points such as U+DC8D.
    Piper/eSpeak cannot encode those characters as UTF-8.
    """
    if text is None:
        return ""

    if isinstance(text, bytes):
        # Decode damaged input without allowing invalid bytes through.
        text = text.decode("utf-8", errors="replace")
    else:
        text = str(text)

    # Remove all surrogate code points explicitly (U+D800 through U+DFFF).
    text = "".join(
        ch for ch in text
        if not (0xD800 <= ord(ch) <= 0xDFFF)
    )

    # Remove non-printing control/format characters, preserving whitespace.
    cleaned = []
    for ch in text:
        category = unicodedata.category(ch)
        if ch in ("\n", "\r", "\t", " "):
            cleaned.append(ch)
        elif category not in ("Cc", "Cf", "Cs"):
            cleaned.append(ch)

    text = "".join(cleaned)

    # Normalize Hindi combining characters and collapse whitespace.
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    text = re.sub(r"\s+", " ", text).strip()

    # Final strict UTF-8 round-trip check.
    text = text.encode("utf-8", errors="strict").decode("utf-8")
    return text


# ---------------------------------------------------------------------
# Speech recognition: English audio -> English transcript
# ---------------------------------------------------------------------

def get_whisper():
    global _whisper_model

    if _whisper_model is None:
        from faster_whisper import WhisperModel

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
    segments, _info = model.transcribe(
        str(audio_path),
        language="en",
        beam_size=1,
        vad_filter=True,
        condition_on_previous_text=False,
    )

    parts = [
        segment.text.strip()
        for segment in segments
        if segment.text and segment.text.strip()
    ]
    transcript = " ".join(parts).strip()

    if not transcript:
        raise RuntimeError(
            "No clear English speech was detected. Try a clearer audio file."
        )

    return transcript


# ---------------------------------------------------------------------
# Translation: English text -> Hindi text
# ---------------------------------------------------------------------

def translate_en_hi(text):
    if not text or not str(text).strip():
        raise ValueError("There is no English text to translate.")

    try:
        import argostranslate.translate as argos_translate

        installed_languages = argos_translate.get_installed_languages()
        english = next(
            (lang for lang in installed_languages if lang.code == "en"), None
        )
        hindi = next(
            (lang for lang in installed_languages if lang.code == "hi"), None
        )

        if english is None or hindi is None:
            raise RuntimeError(
                "English or Hindi language data is missing. "
                "Run INSTALL_HINDI_TRANSLATION.bat."
            )

        translation_package = english.get_translation(hindi)
        if translation_package is None:
            raise RuntimeError(
                "English-to-Hindi model is not installed. "
                "Run INSTALL_HINDI_TRANSLATION.bat."
            )

        sentences = [
            part.strip()
            for part in re.split(r"(?<=[.!?])\s+|[\r\n]+", str(text))
            if part.strip()
        ]

        translated_parts = []
        for sentence in sentences:
            result = translation_package.translate(sentence)
            if result and str(result).strip():
                translated_parts.append(str(result).strip())

        translated = " ".join(translated_parts).strip()

    except Exception as exc:
        if isinstance(exc, RuntimeError):
            raise
        raise RuntimeError(
            "English-to-Hindi translation failed. Check that the Argos "
            f"English-to-Hindi model is installed. Details: {exc!r}"
        ) from exc

    if not translated:
        raise RuntimeError("The Hindi translation returned empty text.")

    return translated


# ---------------------------------------------------------------------
# Text-to-speech: Hindi text -> selected Piper voice
# ---------------------------------------------------------------------

def synthesize_hindi(hindi_text, voice_label, output_path):
    # Clean text immediately before passing it to Piper.
    hindi_text = clean_tts_text(hindi_text)

    if not hindi_text:
        raise ValueError(
            "Hindi text is empty after cleaning. Check the translation output."
        )

    if voice_label not in VOICE_MODELS:
        raise ValueError(
            f"Unknown voice selection: {voice_label!r}. "
            "Please select Male – Pratham or Female – Priyamvada."
        )

    model_path = VOICE_MODELS[voice_label]
    config_path = Path(str(model_path) + ".json")

    if not model_path.is_file():
        raise FileNotFoundError(
            f"Voice model is missing: {model_path}\n"
            "Run CHECK_MODELS.bat and download the missing voice model."
        )

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Voice configuration is missing: {config_path}\n"
            "The matching .onnx.json file is required by Piper."
        )

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.unlink(missing_ok=True)

    command = [
        sys.executable,
        "-m",
        "piper",
        "--model",
        str(model_path),
        "--output_file",
        str(output_path),
    ]

    # Use bytes, not subprocess text mode. This guarantees that Piper receives
    # only valid UTF-8 bytes and avoids Windows surrogate-encoding surprises.
    piper_input = (hindi_text + "\n").encode("utf-8", errors="strict")

    try:
        result = subprocess.run(
            command,
            input=piper_input,
            capture_output=True,
            cwd=str(ROOT),
            timeout=600,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        output_path.unlink(missing_ok=True)
        raise RuntimeError(
            "Piper voice generation timed out after 10 minutes."
        ) from exc
    except Exception as exc:
        output_path.unlink(missing_ok=True)
        raise RuntimeError(f"Could not start Piper: {exc}") from exc

    stderr_text = (result.stderr or b"").decode("utf-8", errors="replace").strip()
    stdout_text = (result.stdout or b"").decode("utf-8", errors="replace").strip()

    if result.returncode != 0:
        output_path.unlink(missing_ok=True)
        details = stderr_text or stdout_text or "No Piper error details."
        raise RuntimeError(
            f"Piper failed for {voice_label}.\n{details[-3000:]}"
        )

    if not output_path.is_file() or output_path.stat().st_size < 100:
        output_path.unlink(missing_ok=True)
        raise RuntimeError(
            "Piper finished but did not create a valid audio file. "
            "Check the voice model and Piper installation."
        )

    try:
        with wave.open(str(output_path), "rb") as wav_file:
            channels = wav_file.getnchannels()
            frames = wav_file.getnframes()
            sample_rate = wav_file.getframerate()

        if channels < 1 or frames < 1 or sample_rate < 1:
            raise wave.Error("WAV has invalid audio properties.")
    except Exception as exc:
        output_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"Piper created an invalid WAV file: {exc}"
        ) from exc

    return str(output_path)


# ---------------------------------------------------------------------
# Main dubbing workflow
# ---------------------------------------------------------------------

def dub_audio(audio_path, voice_label, progress=gr.Progress()):
    english_text = ""
    hindi_text = ""

    try:
        if not voice_label:
            raise ValueError("Please select Male or Female voice first.")

        progress(0.02, desc="Preparing your audio...")
        english_text = transcribe_audio(audio_path, progress)

        progress(0.52, desc="Translating English into Hindi...")
        hindi_text = translate_en_hi(english_text)

        # Clean the translation once here and again at the Piper boundary.
        hindi_text = clean_tts_text(hindi_text)
        if not hindi_text:
            raise RuntimeError(
                "Hindi translation became empty after removing invalid characters."
            )

        progress(0.78, desc=f"Generating {voice_label} voice...")
        output_path = OUTPUTS / (
            f"VoiceForgeAI_Hindi_{uuid.uuid4().hex[:8]}.wav"
        )
        synthesize_hindi(hindi_text, voice_label, output_path)

        progress(1.0, desc="Hindi audio is ready.")
        return (
            english_text,
            hindi_text,
            str(output_path),
            str(output_path),
            f"COMPLETED — {voice_label} voice generated successfully.",
        )

    except Exception as exc:
        return (
            english_text,
            hindi_text,
            None,
            None,
            f"ERROR — {exc}",
        )


def voice_changed(voice_label):
    if not voice_label:
        return "Please select a voice."
    return f"SELECTED — {voice_label}. This voice will be used for generation."


# ---------------------------------------------------------------------
# User interface
# ---------------------------------------------------------------------

CUSTOM_CSS = """
.gradio-container {
    max-width: 1220px !important;
    margin: 0 auto !important;
    background: #0b1020 !important;
    color: #f4f7ff !important;
}
body { background: #0b1020 !important; }
#vf-header {
    padding: 30px;
    border: 1px solid #34365f;
    border-radius: 20px;
    margin-bottom: 20px;
    background:
        radial-gradient(circle at 85% 15%, rgba(124, 101, 255, .25), transparent 32%),
        linear-gradient(120deg, #24204b, #141d32, #20204b);
}
#vf-header h1 { color: #ffffff; font-size: 34px; margin-bottom: 8px; }
#vf-header p { color: #bac6dc; }
.vf-card {
    background: #151f32 !important;
    border: 1px solid #2b3952 !important;
    border-radius: 17px !important;
    padding: 18px !important;
}
#vf-generate button {
    background: linear-gradient(90deg, #7958f5, #526ff5) !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    min-height: 54px;
    font-size: 16px !important;
    font-weight: 700 !important;
}
#vf-generate button:hover { filter: brightness(1.12); }
textarea, input { background: #101a2c !important; color: #f4f7ff !important; }
footer { display: none !important; }
"""

with gr.Blocks(
    title="VoiceForgeAI - AI Dubbing Studio",
    theme=gr.themes.Base(
        primary_hue="violet",
        secondary_hue="blue",
        neutral_hue="slate",
    ),
    css=CUSTOM_CSS,
) as demo:

    gr.HTML("""
    <div id="vf-header">
        <div style="display:inline-block;padding:6px 11px;border-radius:30px;
        background:rgba(139,124,255,.16);color:#c9c1ff;font-size:11px;
        font-weight:700;letter-spacing:1px;margin-bottom:12px;">
            LOCAL AI AUDIO WORKSPACE
        </div>
        <h1>🎙️ VoiceForgeAI</h1>
        <h3 style="color:#e4e8f5;">AI Audio Translation & Hindi Dubbing Studio</h3>
        <p>Convert English speech into Hindi and generate a male or female Hindi AI voice.</p>
        <p style="font-size:12px;">🔒 Local processing · No paid voice API · Your audio stays on your PC</p>
    </div>
    """)

    with gr.Row(equal_height=True):
        with gr.Column(scale=1, min_width=320):
            with gr.Group(elem_classes=["vf-card"]):
                gr.Markdown("## ① Upload English audio")
                gr.Markdown("Choose MP3, WAV, M4A, AAC, FLAC or OGG audio.")
                audio_input = gr.Audio(
                    sources=["upload"],
                    type="filepath",
                    label="English audio file",
                )

            with gr.Group(elem_classes=["vf-card"]):
                gr.Markdown("## ② Choose your Hindi AI voice")
                voice = gr.Radio(
                    choices=[
                        ("♂ Male — Pratham", "Male – Pratham"),
                        ("♀ Female — Priyamvada", "Female – Priyamvada"),
                    ],
                    value="Male – Pratham",
                    type="value",
                    label="Select voice",
                    info="Select one option. The selected voice is used when you generate audio.",
                    interactive=True,
                )
                voice_status = gr.Markdown(
                    "SELECTED — Male – Pratham voice."
                )
                voice.change(
                    fn=voice_changed,
                    inputs=voice,
                    outputs=voice_status,
                )

            run_button = gr.Button(
                "✨  Translate & Generate Hindi Voice",
                variant="primary",
                elem_id="vf-generate",
            )

            status = gr.Textbox(
                label="Processing status",
                value="READY — Upload English audio and select a voice.",
                interactive=False,
                lines=3,
            )

        with gr.Column(scale=1, min_width=320):
            with gr.Group(elem_classes=["vf-card"]):
                gr.Markdown("## ③ Hindi dubbed audio preview")
                preview = gr.Audio(
                    label="Hindi audio preview",
                    type="filepath",
                )

            with gr.Group(elem_classes=["vf-card"]):
                gr.Markdown("## ④ Download your audio")
                download = gr.File(label="Download Hindi WAV file")

    with gr.Accordion("📝 View English transcript and Hindi translation", open=False):
        with gr.Row():
            english_output = gr.Textbox(
                label="Recognized English transcript",
                lines=8,
                placeholder="Your recognized English speech will appear here...",
            )
            hindi_output = gr.Textbox(
                label="Hindi translation",
                lines=8,
                placeholder="Your Hindi translation will appear here...",
            )

    gr.Markdown("""
    ---
    <div style="text-align:center;color:#8290a8;font-size:12px;">
        VoiceForgeAI · English → Hindi · Faster-Whisper + Argos Translate + Piper
        <br>
        This version creates a new Hindi narration. It does not clone the original speaker
        or preserve/mix background music.
    </div>
    """)

    run_button.click(
        fn=dub_audio,
        inputs=[audio_input, voice],
        outputs=[
            english_output,
            hindi_output,
            preview,
            download,
            status,
        ],
    )


if __name__ == "__main__":
    demo.queue().launch(
        server_name="127.0.0.1",
        server_port=7860,
        inbrowser=True,
    )
