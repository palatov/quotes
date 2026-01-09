"""Text normalization and hashing for quote deduplication."""

import hashlib
import re
import unicodedata


def normalize_text(text: str) -> str:
    """
    Normalize quote text for deduplication.

    Steps:
    1. Normalize unicode (NFKC)
    2. Replace fancy quotes and dashes with standard ones
    3. Collapse whitespace
    4. Strip and lowercase
    """
    # Unicode normalization
    text = unicodedata.normalize("NFKC", text)

    # Replace fancy quotes with standard ones
    quote_map = {
        "\u2018": "'",  # '
        "\u2019": "'",  # '
        "\u201c": '"',  # "
        "\u201d": '"',  # "
        "\u00ab": '"',  # «
        "\u00bb": '"',  # »
    }
    for fancy, standard in quote_map.items():
        text = text.replace(fancy, standard)

    # Replace fancy dashes with standard hyphen
    text = re.sub(r"[\u2013\u2014\u2015]", "-", text)  # –, —, ―

    # Collapse whitespace (spaces, tabs, newlines) to single space
    text = re.sub(r"\s+", " ", text)

    # Strip and lowercase
    text = text.strip().lower()

    return text


def compute_hash(normalized_text: str) -> str:
    """Compute SHA256 hash of normalized text."""
    return hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()
