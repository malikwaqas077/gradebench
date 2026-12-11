"""The stand-in tray. Built once per process from the fixed seeds."""

from __future__ import annotations

from gradebench.identify import Catalogue, Entry
from gradebench.synthetic import Specimen, build_set


class Library:
    def __init__(self, specimens: list[Specimen] | None = None):
        self.specimens = specimens if specimens is not None else build_set()
        self.catalogue = Catalogue(
            [Entry(item.card_id, item.name, item.clean, {"split": item.split}) for item in self.specimens]
        )
        self.samples: dict[str, dict] = {}
        for item in self.specimens:
            self.samples[f"{item.card_id}-clean"] = _sample(item, "clean")
            self.samples[f"{item.card_id}-worn"] = _sample(item, "worn")

    def get(self, sample_id: str) -> dict:
        try:
            return self.samples[sample_id]
        except KeyError as exc:
            raise KeyError(sample_id) from exc

    def list_samples(self) -> list[dict]:
        featured = ("card-00-clean", "card-04-worn")
        rows = []
        for sample_id, sample in self.samples.items():
            rows.append(
                {
                    "id": sample_id,
                    "name": sample["name"],
                    "kind": sample["kind"],
                    "split": sample["split"],
                    "blurb": sample["blurb"],
                    "featured": sample_id in featured,
                }
            )
        rows.sort(key=lambda row: (not row["featured"], row["id"]))
        return rows


def _sample(item: Specimen, kind: str) -> dict:
    worn = kind == "worn"
    return {
        "name": item.name,
        "kind": kind,
        "split": item.split,
        "image": item.worn if worn else item.photo,
        "blurb": _blurb(item, kind),
        "truth": {
            "margins": item.worn_margins if worn else item.clean_margins,
            "defects": item.defects if worn else {"corners": [], "edges": [], "surface": False},
        },
    }


def _blurb(item: Specimen, kind: str) -> str:
    if kind == "clean":
        return "Even print, nothing painted on it"
    defects = item.defects
    marks = []
    if defects["corners"]:
        marks.append("corner whitening")
    if defects["edges"]:
        marks.append("edge whitening")
    if defects["surface"]:
        marks.append("a pale rub on the print")
    if not marks:
        return "Off-centre print, no whitening and no rub"
    return "Worn print: " + ", ".join(marks)


_library: Library | None = None


def get_library() -> Library:
    global _library
    if _library is None:
        _library = Library()
    return _library
