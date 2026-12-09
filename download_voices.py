
from pathlib import Path
from urllib.request import urlretrieve

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
MODELS.mkdir(exist_ok=True)

BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"

VOICES = {
    "Pratham": (
        "hi/hi_IN/pratham/medium/hi_IN-pratham-medium"
    ),
    "Priyamvada": (
        "hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium"
    ),
    "Ryan": (
        "en/en_US/ryan/medium/en_US-ryan-medium"
    ),
    "Amy": (
        "en/en_US/amy/medium/en_US-amy-medium"
    ),
}

def download_file(url, destination):
    if destination.exists() and destination.stat().st_size > 1000:
        print(f"Already downloaded: {destination.name}")
        return

    print(f"\nDownloading: {destination.name}")

    try:
        urlretrieve(url, destination)
        if destination.stat().st_size < 1000:
            destination.unlink(missing_ok=True)
            raise RuntimeError("Downloaded file appears incomplete.")

        print(f"SUCCESS: {destination.name}")

    except Exception as error:
        destination.unlink(missing_ok=True)
        raise RuntimeError(
            f"Could not download {destination.name}: {error}"
        )

def main():
    for name, model_path in VOICES.items():
        print(f"\n========== {name} ==========")

        for extension in (".onnx", ".onnx.json"):
            filename = model_path.split("/")[-1] + extension
            url = f"{BASE}/{model_path}{extension}"
            destination = MODELS / filename

            download_file(url, destination)

    print("\nAll voice downloads completed.")
    print(f"Models folder: {MODELS}")

if __name__ == "__main__":
    main()
