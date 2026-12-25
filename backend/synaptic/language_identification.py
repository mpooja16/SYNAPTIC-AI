"""Character-profile language identification for Latin-script inputs."""
from collections import Counter
from functools import lru_cache
import json
from math import sqrt
from pathlib import Path
import re


def profile(text):
    normalized = " " + " ".join(re.findall(r"[^\W\d_]+", text.casefold())) + " "
    return Counter(normalized[i:i+n] for n in (3, 4)
                   for i in range(len(normalized) - n + 1))


def unit(counts):
    norm = sqrt(sum(v * v for v in counts.values()))
    return {k: v / norm for k, v in counts.items()} if norm else {}


@lru_cache(maxsize=1)
def language_profiles():
    data = json.loads((Path(__file__).parent / "data" / "language_profiles.json").read_text(encoding="utf8"))
    return {language: unit(counts) for language, counts in data["profiles"].items()}


def rank_languages(text):
    query = unit(profile(text))
    return sorted(((language, sum(v * counts.get(k, 0) for k, v in query.items()))
                   for language, counts in language_profiles().items()),
                  key=lambda item: (-item[1], item[0]))


def identify_latin(text):
    if len(re.findall(r"[^\W\d_]", text, flags=re.UNICODE)) < 4:
        return "und"
    ranked = rank_languages(text)
    return ranked[0][0] if ranked[0][1] - ranked[1][1] >= 0.025 else "und"
