"""Deterministic journal cue extraction.

The analyser only reports literal matched terms and selected self-report
sentences. It does not score writing quality, estimate ability, or infer a
diagnosis.
"""

from __future__ import annotations

from .taxonomy import FocusCatalogue
from .text import contains_phrase, normalise, split_sentences, tokens, truncate

SIGNAL_CUES = (
    "i want",
    "i need",
    "i have",
    "i keep",
    "i feel",
    "i can",
    "i get",
    "i think",
    "i am",
    "i'm",
    "my ",
)


def analyse_journal(text: str, catalogue: FocusCatalogue) -> dict:
    token_set = tokens(text)
    scores: list[dict] = []
    for area in catalogue.areas:
        matched_phrases = [
            phrase for phrase in area["phrases"] if contains_phrase(text, phrase)
        ]
        matched_keywords = [
            keyword for keyword in area["keywords"] if keyword.casefold() in token_set
        ]
        score = len(matched_phrases) * 3 + len(matched_keywords)
        scores.append(
            {
                "focus_area_id": area["id"],
                "focus_area_name": area["name"],
                "score": score,
                "matched_phrases": matched_phrases,
                "matched_keywords": matched_keywords,
            }
        )
    scores.sort(key=lambda item: (-item["score"], item["focus_area_id"]))
    top = scores[0] if scores else None
    second = scores[1] if len(scores) > 1 else None
    top_score = top["score"] if top else 0
    second_score = second["score"] if second else 0

    if top_score == 0:
        confidence = "none"
        recommended = None
    elif top_score == second_score:
        confidence = "ambiguous"
        recommended = None
    elif top_score >= 3:
        confidence = "clear"
        recommended = top
    else:
        confidence = "tentative"
        recommended = top

    barriers: list[dict] = []
    for barrier in catalogue.barriers:
        phrases = [
            phrase for phrase in barrier["phrases"] if contains_phrase(text, phrase)
        ]
        keywords = [
            keyword for keyword in barrier["keywords"] if keyword.casefold() in token_set
        ]
        if phrases or keywords:
            barriers.append(
                {
                    "id": barrier["id"],
                    "name": barrier["name"],
                    "matched_phrases": phrases,
                    "matched_keywords": keywords,
                }
            )

    signals = []
    for sentence in split_sentences(text):
        lowered = normalise(sentence)
        if any(cue in lowered for cue in SIGNAL_CUES):
            signals.append(truncate(sentence, 220))
        if len(signals) >= 4:
            break

    return {
        "focus_area_id": recommended["focus_area_id"] if recommended else None,
        "focus_area_name": recommended["focus_area_name"] if recommended else None,
        "focus_confidence": confidence,
        "focus_scores": scores[:3],
        "barriers": barriers,
        "signals": signals,
        "characters": len(text),
        "note": (
            "These are literal cues from your own journal entry, not an "
            "assessment of your ability."
        ),
    }
