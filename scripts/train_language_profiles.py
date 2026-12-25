"""Build Latin language profiles from the official MASSIVE training split."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from synaptic.language_identification import profile

LOCALES = {"en-US": "en", "es-ES": "es", "fr-FR": "fr"}
SOURCE = "https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz"


def train(path, limit=1500, seed=42):
    profiles = {}
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            locale = Path(member.name).name.removesuffix(".jsonl")
            if not member.isfile() or locale not in LOCALES:
                continue
            if LOCALES[locale] in profiles:
                raise ValueError("Duplicate locale")
            stream = archive.extractfile(member)
            rows = [json.loads(line) for line in stream if line.strip()]
            texts = [r["utt"] for r in rows if r["partition"] == "train"]
            if not texts:
                raise ValueError("Missing training examples")
            selected = random.Random(seed).sample(texts, min(limit, len(texts)))
            counts = Counter()
            for text in selected:
                counts.update(profile(text))
            profiles[LOCALES[locale]] = dict(sorted(counts.items()))
    if set(profiles) != set(LOCALES.values()):
        raise ValueError("Missing locale")
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    return {"source": SOURCE, "attribution": "Amazon MASSIVE 1.1, FitzGerald et al., CC BY 4.0",
            "sha256": digest, "split": "train", "limit": limit, "seed": seed, "profiles": profiles}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT / ".cache/massive-1.1.tar.gz")
    args = parser.parse_args()
    output = ROOT / "backend/synaptic/data/language_profiles.json"
    output.write_text(json.dumps(train(args.archive), ensure_ascii=False, sort_keys=True), encoding="utf8")
    print(output)
