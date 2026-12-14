"""Gibt die Arbeitsdaten eines TOML-Falls für die ausführende Rolle aus."""

import argparse
import tomllib
from pathlib import Path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fall", type=Path)
    args = parser.parse_args()
    try:
        with args.fall.open("rb") as stream:
            case = tomllib.load(stream)
        for key in ("given", "request"):
            if not isinstance(case.get(key), str) or not case[key].strip():
                raise ValueError(f"Feld {key} fehlt oder ist leer")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Szenariofehler: {error}\n")
    print(case["given"].strip(), case["request"].strip(), sep="\n\n")
