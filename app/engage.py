"""
GreenLoop app — "My actions" progress: levels, badges, streak, CO2 saved so far
==============================================================================

Plain functions with no Flask or database, so each rule is easy to test and to
explain. They only look at the participant's own commitments (from db.py).

Healthy-engagement rules (SPEC §14):
  * Progress comes only from actions the person marked as done, never from
    visits or clicks.
  * Nothing is ever taken away or "lost": a level only depends on actions done,
    and a missed day never shows a warning.
  * The streak is shown gently and forgives one missed day (the "grace day").
"""

from __future__ import annotations

from datetime import date

# A level depends on the CO2 that the DONE actions save per year (their estimated
# annual saving). Thresholds are in kg CO2e per year.
LEVELS = [("Seedling", 0), ("Sapling", 100), ("Tree", 300), ("Grove", 700)]

TOPIC_BADGES = {"energy": "Energy", "transport": "Transport", "waste": "Waste",
                "water": "Water", "consumption": "Food and shopping"}
GRACE_DAYS = 1           # one missed day does not break the streak
STREAK_BADGE_DAYS = 3


def _d(s) -> date:
    return s if isinstance(s, date) else date.fromisoformat(s)


def done_only(items: list) -> list:
    return [c for c in items if c.get("done_date")]


def yearly_saving(items: list) -> float:
    """kg CO2e per year saved by the actions marked done."""
    return sum(c["saving_kg"] for c in done_only(items))


def saved_so_far(items: list, today=None) -> float:
    """
    CO2 saved since each action was marked done: annual saving x days / 365.
    An action marked done today has saved 0 kg so far; after a year, its full
    annual saving.
    """
    today = _d(today or date.today())
    return sum(c["saving_kg"] * max(0, (today - _d(c["done_date"])).days) / 365
               for c in done_only(items))


def level(kg_per_year: float) -> dict:
    """
    The level for a yearly saving, and how far it is to the next one.
    level(0) -> Seedling; level(150) -> Sapling (25% of the way to Tree).
    """
    idx = max(i for i, (_, lo) in enumerate(LEVELS) if kg_per_year >= lo)
    name, lo = LEVELS[idx]
    if idx + 1 < len(LEVELS):
        nxt, hi = LEVELS[idx + 1]
        progress = (kg_per_year - lo) / (hi - lo)
        return {"name": name, "index": idx, "next": nxt, "next_at": hi,
                "to_next": hi - kg_per_year, "progress": progress}
    return {"name": name, "index": idx, "next": None, "next_at": None, "to_next": 0.0, "progress": 1.0}


def streak_runs(days: list) -> list:
    """
    Group active days (days with at least one action marked done) into runs.
    Two active days belong to the same run when at most GRACE_DAYS days are
    missed in between: Mon, Wed, Thu is ONE run of 3 active days.
    Returns a list of runs, each a sorted list of dates.
    """
    days = sorted({_d(x) for x in days})
    runs = []
    for d in days:
        if runs and (d - runs[-1][-1]).days <= GRACE_DAYS + 1:
            runs[-1].append(d)
        else:
            runs.append([d])
    return runs


def streak(items: list, today=None) -> dict:
    """
    current = active days in the run that is still going (the last active day
    is today, yesterday, or the day before: one grace day); best = the longest
    run ever. A run that has ended is simply not shown — no warning.
    """
    today = _d(today or date.today())
    runs = streak_runs([c["done_date"] for c in done_only(items)])
    best = max((len(r) for r in runs), default=0)
    current = len(runs[-1]) if runs and (today - runs[-1][-1]).days <= GRACE_DAYS + 1 else 0
    return {"current": current, "best": best}


def badges(items: list, topics: dict, today=None) -> list:
    """
    Every badge with whether it is earned. `topics` maps action id -> topic.
    Badges, once earned, stay earned (they are worked out from the done dates).
    """
    done = done_only(items)
    done_topics = {topics.get(c["action_id"]) for c in done}
    out = [{"id": "first", "name": "First step", "earned": bool(done),
            "how": "Mark your first action as done."}]
    for t, label in TOPIC_BADGES.items():
        out.append({"id": f"topic-{t}", "name": f"{label}", "earned": t in done_topics,
                    "how": f"Mark {'an' if label[0] in 'AEIOU' else 'a'} {label.lower()} action as done."})
    out.append({"id": "streak", "name": f"{STREAK_BADGE_DAYS}-day streak",
                "earned": streak(items, today)["best"] >= STREAK_BADGE_DAYS,
                "how": f"Mark actions done on {STREAK_BADGE_DAYS} days close together "
                       f"(one day off is fine)."})
    return out


# Which part of the living house each action changes (SPEC §14). The house's
# data-actions attribute takes these tokens; any done action also adds plants.
def house_tokens(action_ids) -> str:
    ids = list(action_ids)
    return " ".join(ids + (["plants"] if ids else []))
