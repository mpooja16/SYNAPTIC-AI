import json
from pathlib import Path

import pytest

from synaptic.agents import identify_language
from synaptic.language_identification import identify_latin, profile, rank_languages, unit


@pytest.mark.parametrize(("text", "language"), [
    ("Please summarize the research report", "en"),
    ("Por favor resume el informe de investigación", "es"),
    ("Veuillez résumer le rapport de recherche", "fr"),
    ("அறிக்கையை சுருக்கவும்", "ta"),
    ("அறிக்கையை summarize செய்யவும்", "ta-en"),
    ("कृपया रिपोर्ट का सारांश दें", "hi"),
])
def test_language_identification(text, language):
    assert identify_language(text) == language


@pytest.mark.parametrize("text", ["", "42", "a", "🙂"])
def test_short_or_empty_input_abstains(text):
    assert identify_latin(text) == "und"


def test_profile_normalization_and_ranking():
    assert profile(" HELLO   WORLD ") == profile("hello world")
    assert unit({}) == {}
    ranks = rank_languages("Veuillez résumer le rapport de recherche")
    assert {language for language, _ in ranks} == {"en", "es", "fr"}
    assert ranks[0][0] == "fr"


def test_profile_provenance():
    path = Path(__file__).resolve().parents[1] / "synaptic/data/language_profiles.json"
    data = json.loads(path.read_text(encoding="utf8"))
    assert data["split"] == "train"
    assert len(data["sha256"]) == 64
    assert set(data["profiles"]) == {"en", "es", "fr"}
