import sys

try:
    import argostranslate.package
    import argostranslate.translate

    print("Updating Argos Translate language package index...")
    argostranslate.package.update_package_index()
    packages = argostranslate.package.get_available_packages()
    match = next(
        (p for p in packages if p.from_code == "en" and p.to_code == "hi"),
        None,
    )
    if match is None:
        raise RuntimeError("Argos Translate did not list an English → Hindi package.")
    print("Downloading English → Hindi translation model...")
    package_path = match.download()
    print("Installing model...")
    argostranslate.package.install_from_path(package_path)
    print("Checking installed translation...")
    sample = argostranslate.translate.translate("Hello, how are you?", "en", "hi")
    print("Test translation:", sample)
    print("SUCCESS: English → Hindi model is installed.")
except Exception as exc:
    print("\nFAILED:", exc)
    print("Check your internet connection and run this file again.")
    sys.exit(1)
