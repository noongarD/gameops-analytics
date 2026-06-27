from __future__ import annotations

import csv
import math
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Iterable


COUNTRIES = [
    ("US", 0.28),
    ("PL", 0.12),
    ("DE", 0.11),
    ("BR", 0.10),
    ("GB", 0.09),
    ("FR", 0.08),
    ("JP", 0.07),
    ("CA", 0.06),
    ("ES", 0.05),
    ("SE", 0.04),
]

PLATFORMS = [("PC", 0.42), ("PlayStation", 0.22), ("Xbox", 0.17), ("Switch", 0.11), ("Mobile", 0.08)]
CHANNELS = [("organic", 0.36), ("creator", 0.20), ("paid_social", 0.18), ("steam_event", 0.14), ("referral", 0.12)]
ARCHETYPES = [("competitive", 0.26), ("collector", 0.22), ("casual", 0.21), ("social", 0.18), ("speedrunner", 0.13)]
MODES = [("ranked", 0.32), ("arena", 0.28), ("co-op", 0.22), ("boss_rush", 0.18)]
CLASSES = [("vanguard", 0.25), ("ranger", 0.24), ("medic", 0.18), ("engineer", 0.18), ("shadow", 0.15)]
SKUS = [
    ("starter_pack", 4.99, 0.28),
    ("battle_pass", 9.99, 0.24),
    ("skin_bundle", 14.99, 0.19),
    ("currency_small", 2.99, 0.16),
    ("currency_large", 24.99, 0.09),
    ("founder_pack", 39.99, 0.04),
]


@dataclass(frozen=True)
class PlayerProfile:
    player_id: str
    signup_date: date
    country: str
    platform: str
    acquisition_channel: str
    archetype: str
    skill_score: float
    spend_affinity: float
    loyalty_score: float


def generate_sources(
    output_dir: str | Path,
    players: int = 800,
    days: int = 90,
    seed: int = 42,
    end_date: str | date | None = None,
) -> dict[str, Any]:
    """Generate deterministic game telemetry CSV files."""
    if players < 10:
        raise ValueError("players must be at least 10")
    if days < 7:
        raise ValueError("days must be at least 7")

    raw_dir = Path(output_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    final_day = _coerce_date(end_date) if end_date else date.today()
    first_day = final_day - timedelta(days=days - 1)

    profiles = _build_player_profiles(rng, players, first_day, final_day)
    sessions: list[dict[str, Any]] = []
    purchases: list[dict[str, Any]] = []
    matches: list[dict[str, Any]] = []

    session_id = 1
    purchase_id = 1
    match_id = 1

    for profile in profiles:
        for active_date in _date_range(profile.signup_date, final_day):
            age = (active_date - profile.signup_date).days
            active_probability = _activity_probability(profile, age)
            if age != 0 and rng.random() > active_probability:
                continue

            sessions_today = 1
            if rng.random() < 0.22 + profile.loyalty_score * 0.20:
                sessions_today += 1
            if profile.archetype in {"competitive", "speedrunner"} and rng.random() < 0.11:
                sessions_today += 1

            for session_number in range(1, sessions_today + 1):
                minutes = _session_minutes(rng, profile)
                levels_completed = max(0, int(minutes / rng.uniform(8.0, 15.0)))
                ads_watched = _ads_watched(rng, profile)
                sessions.append(
                    {
                        "session_id": f"S{session_id:08d}",
                        "player_id": profile.player_id,
                        "session_date": active_date.isoformat(),
                        "session_number": session_number,
                        "session_minutes": f"{minutes:.1f}",
                        "levels_completed": levels_completed,
                        "ads_watched": ads_watched,
                    }
                )

                if rng.random() < _purchase_probability(profile, age, session_number):
                    sku, amount = _pick_sku(rng, profile)
                    purchases.append(
                        {
                            "purchase_id": f"T{purchase_id:08d}",
                            "player_id": profile.player_id,
                            "purchase_date": active_date.isoformat(),
                            "sku": sku,
                            "amount_usd": f"{amount:.2f}",
                            "currency": "USD",
                        }
                    )
                    purchase_id += 1

                match_count = max(1, min(5, int(minutes / rng.uniform(10.0, 22.0))))
                for _ in range(match_count):
                    mode = _pick_mode(rng, profile)
                    character_class = _weighted_choice(rng, CLASSES)
                    result = _match_result(rng, profile, character_class, mode)
                    damage = max(120, int(rng.gauss(720 + profile.skill_score * 680, 170)))
                    match_minutes = max(3.5, rng.gauss(10.0, 2.8))
                    if mode == "boss_rush":
                        match_minutes *= 1.25
                    matches.append(
                        {
                            "match_id": f"M{match_id:08d}",
                            "player_id": profile.player_id,
                            "match_date": active_date.isoformat(),
                            "mode": mode,
                            "character_class": character_class,
                            "result": result,
                            "damage_dealt": damage,
                            "match_minutes": f"{match_minutes:.1f}",
                        }
                    )
                    match_id += 1

                session_id += 1

    _write_csv(raw_dir / "players.csv", _player_rows(profiles))
    _write_csv(raw_dir / "sessions.csv", sessions)
    _write_csv(raw_dir / "purchases.csv", purchases)
    _write_csv(raw_dir / "matches.csv", matches)

    return {
        "players": len(profiles),
        "sessions": len(sessions),
        "purchases": len(purchases),
        "matches": len(matches),
        "start_date": first_day.isoformat(),
        "end_date": final_day.isoformat(),
        "seed": seed,
    }


def _build_player_profiles(rng: random.Random, players: int, first_day: date, final_day: date) -> list[PlayerProfile]:
    profiles: list[PlayerProfile] = []
    total_days = (final_day - first_day).days
    for index in range(1, players + 1):
        signup_offset = int(rng.betavariate(1.35, 1.75) * total_days)
        signup_date = first_day + timedelta(days=signup_offset)
        archetype = _weighted_choice(rng, ARCHETYPES)
        channel = _weighted_choice(rng, CHANNELS)
        skill_score = min(0.98, max(0.04, rng.betavariate(2.1, 2.0)))
        spend_affinity = min(0.98, max(0.01, rng.betavariate(1.4, 5.2) + _spend_bonus(archetype, channel)))
        loyalty_score = min(0.98, max(0.02, rng.betavariate(1.8, 2.5) + _loyalty_bonus(archetype, channel)))
        profiles.append(
            PlayerProfile(
                player_id=f"P{index:06d}",
                signup_date=signup_date,
                country=_weighted_choice(rng, COUNTRIES),
                platform=_weighted_choice(rng, PLATFORMS),
                acquisition_channel=channel,
                archetype=archetype,
                skill_score=round(skill_score, 3),
                spend_affinity=round(spend_affinity, 3),
                loyalty_score=round(loyalty_score, 3),
            )
        )
    return profiles


def _player_rows(profiles: Iterable[PlayerProfile]) -> list[dict[str, Any]]:
    return [
        {
            "player_id": player.player_id,
            "signup_date": player.signup_date.isoformat(),
            "country": player.country,
            "platform": player.platform,
            "acquisition_channel": player.acquisition_channel,
            "archetype": player.archetype,
            "skill_score": f"{player.skill_score:.3f}",
            "spend_affinity": f"{player.spend_affinity:.3f}",
            "loyalty_score": f"{player.loyalty_score:.3f}",
        }
        for player in profiles
    ]


def _activity_probability(profile: PlayerProfile, age: int) -> float:
    if age == 0:
        return 1.0
    decay = 0.54 * math.exp(-age / 34.0)
    long_tail = 0.055 + profile.loyalty_score * 0.18
    channel_bonus = 0.035 if profile.acquisition_channel in {"creator", "referral"} else 0.0
    return min(0.92, max(0.03, decay + long_tail + channel_bonus))


def _session_minutes(rng: random.Random, profile: PlayerProfile) -> float:
    multiplier = {
        "competitive": 1.22,
        "collector": 1.06,
        "casual": 0.78,
        "social": 1.02,
        "speedrunner": 1.14,
    }[profile.archetype]
    minutes = rng.gammavariate(2.15, 10.8) * multiplier
    return round(min(145.0, max(4.0, minutes)), 1)


def _ads_watched(rng: random.Random, profile: PlayerProfile) -> int:
    if profile.platform != "Mobile" and rng.random() < 0.68:
        return 0
    if profile.spend_affinity > 0.58 and rng.random() < 0.56:
        return 0
    return min(8, int(rng.expovariate(0.9)))


def _purchase_probability(profile: PlayerProfile, age: int, session_number: int) -> float:
    onboarding_boost = 0.018 if age <= 3 else 0.0
    repeat_penalty = 0.72 if session_number > 1 else 1.0
    return (0.004 + profile.spend_affinity * 0.065 + onboarding_boost) * repeat_penalty


def _pick_sku(rng: random.Random, profile: PlayerProfile) -> tuple[str, float]:
    adjusted = []
    for sku, amount, weight in SKUS:
        if profile.archetype == "collector" and "skin" in sku:
            weight *= 1.55
        if profile.archetype == "competitive" and sku == "battle_pass":
            weight *= 1.35
        if profile.spend_affinity < 0.28 and amount > 15:
            weight *= 0.35
        adjusted.append((sku, amount, weight))
    selected = _weighted_choice(rng, [(sku, weight) for sku, _, weight in adjusted])
    amount = next(amount for sku, amount, _ in adjusted if sku == selected)
    return selected, amount


def _pick_mode(rng: random.Random, profile: PlayerProfile) -> str:
    mode_weights = list(MODES)
    if profile.archetype == "competitive":
        mode_weights = [(mode, weight * (1.6 if mode == "ranked" else 1.0)) for mode, weight in mode_weights]
    if profile.archetype == "social":
        mode_weights = [(mode, weight * (1.45 if mode == "co-op" else 1.0)) for mode, weight in mode_weights]
    if profile.archetype == "speedrunner":
        mode_weights = [(mode, weight * (1.55 if mode == "boss_rush" else 1.0)) for mode, weight in mode_weights]
    return _weighted_choice(rng, mode_weights)


def _match_result(rng: random.Random, profile: PlayerProfile, character_class: str, mode: str) -> str:
    class_bonus = {"vanguard": 0.015, "ranger": 0.01, "medic": -0.005, "engineer": 0.0, "shadow": 0.02}[character_class]
    mode_bonus = {"ranked": -0.035, "arena": 0.0, "co-op": 0.045, "boss_rush": -0.02}[mode]
    win_probability = min(0.78, max(0.22, 0.39 + profile.skill_score * 0.24 + class_bonus + mode_bonus))
    roll = rng.random()
    if roll < win_probability:
        return "win"
    if roll > 0.975:
        return "draw"
    return "loss"


def _weighted_choice(rng: random.Random, weighted_values: list[tuple[Any, float]]) -> Any:
    total = sum(weight for _, weight in weighted_values)
    pick = rng.random() * total
    current = 0.0
    for value, weight in weighted_values:
        current += weight
        if current >= pick:
            return value
    return weighted_values[-1][0]


def _spend_bonus(archetype: str, channel: str) -> float:
    return {
        "collector": 0.16,
        "competitive": 0.08,
        "casual": -0.02,
        "social": 0.04,
        "speedrunner": 0.01,
    }[archetype] + (0.05 if channel in {"creator", "steam_event"} else 0.0)


def _loyalty_bonus(archetype: str, channel: str) -> float:
    return {
        "competitive": 0.13,
        "collector": 0.08,
        "casual": -0.03,
        "social": 0.11,
        "speedrunner": 0.10,
    }[archetype] + (0.045 if channel == "referral" else 0.0)


def _date_range(start: date, end: date) -> Iterable[date]:
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def _coerce_date(value: str | date) -> date:
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"Cannot write empty CSV: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
