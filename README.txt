VOICEFORGEAI – ENGLISH TO HINDI AUDIO DUBBING
================================================

WHAT THIS VERSION DOES
1. Upload English audio (MP3, WAV, M4A, AAC, FLAC, OGG).
2. Faster-Whisper tiny transcribes English speech locally.
3. Argos Translate translates English text to Hindi locally.
4. Choose male Pratham or female Priyamvada Piper voice.
5. Preview and download the generated Hindi WAV audio.

REQUIREMENTS
- Windows 10/11, 64-bit
- Python 3.11 (recommended)
- Internet for initial dependency/model installation
- Existing Piper voice files in the models folder

INSTALL IN YOUR EXISTING PROJECT FOLDER
1. Extract this ZIP into:
   C:\Users\pc code\Desktop\VoiceForgeAI
   Choose overwrite/replace if Windows asks. Do not delete your existing models folder.
2. Make sure these four files exist:
   models\hi_IN-pratham-medium.onnx
   models\hi_IN-pratham-medium.onnx.json
   models\hi_IN-priyamvada-medium.onnx
   models\hi_IN-priyamvada-medium.onnx.json
3. Double-click SETUP.bat and wait for installation to finish.
4. Double-click INSTALL_HINDI_TRANSLATION.bat. This downloads the free English-to-Hindi Argos model once.
5. Double-click CHECK_MODELS.bat to verify the voice files.
6. Double-click RUN.bat.
7. Open http://127.0.0.1:7860 if the browser does not open automatically.

IMPORTANT
- Do not activate an old/broken venv. This project uses its own .venv folder.
- If you already have a .venv folder from an earlier attempt and setup errors persist,
  close the app, rename .venv to .venv_old, then run SETUP.bat again.
- The first transcription can take a few minutes on an Intel i5 CPU because Whisper
  downloads the tiny model on first use.
- This first release generates a new Hindi voice track only. It does not preserve
  original background music or perform speaker cloning.
- Use audio you own or have permission to process.

TROUBLESHOOTING
- "No module named gradio": run SETUP.bat, then RUN.bat. Do not run system Python.
- NumPy import error: rename .venv to .venv_old and rerun SETUP.bat.
- Translation model missing: run INSTALL_HINDI_TRANSLATION.bat with internet connected.
- Piper voice missing: put both the .onnx and matching .onnx.json file in models.
- Port 7860 busy: close the other VoiceForgeAI window before running RUN.bat.
