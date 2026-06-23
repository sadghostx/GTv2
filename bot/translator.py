"""
Translation helper.

Uses deep-translator's GoogleTranslator under the hood (no API key
required, suitable for a hobby-scale bot). For higher volume or higher
reliability, swap this out for the official Google Cloud Translate API
or DeepL, both of which deep-translator also supports with minimal
code changes.
"""

from deep_translator import GoogleTranslator


async def translate_text(text: str, target_lang: str) -> str:
    """
    Translate `text` into `target_lang`.

    Returns the original text unchanged if translation fails (e.g. rate
    limit, network error, or empty input) so a translation hiccup never
    blocks a message from being mirrored.
    """
    if not text or not text.strip():
        return text

    try:
        result = GoogleTranslator(source="auto", target=target_lang).translate(text)
        return result if result else text
    except Exception as e:
        print(f"[Translation Error] target={target_lang}: {e}")
        return text
