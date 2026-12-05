"""Conservative identity matching and duplicate submission handling."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from app.core.validator import ValidApplicationRecord
from app.utils.normalization import (
    normalize_email,
    normalize_name,
    normalize_phone,
    normalize_text,
)


@dataclass(slots=True)
class SupersededRecord:
    """Represents an earlier submission replaced by a newer submission."""

    application_id: str
    replaced_by: str


def _same_person(a: ValidApplicationRecord, b: ValidApplicationRecord) -> bool:
    """Return True if two validated applications conservatively refer to the same person.

    Strategy:
    1. Must share at least one normalized contact channel (email or phone).
    2. If both provide date_of_birth and they differ, they are distinct people
       (prevents merging siblings who share a family email like kulkarni.family@example.net).
    3. Normalized applicant names must match, unless both email AND phone match
       (and DOB does not conflict), which tolerates minor name formatting differences.
    """
    app_a = a.data["applicant"]
    app_b = b.data["applicant"]

    email_a = normalize_email(app_a.get("email"))
    email_b = normalize_email(app_b.get("email"))
    phone_a = normalize_phone(app_a.get("phone"))
    phone_b = normalize_phone(app_b.get("phone"))

    email_match = bool(email_a and email_b and email_a == email_b)
    phone_match = bool(phone_a and phone_b and phone_a == phone_b)

    if not (email_match or phone_match):
        return False

    dob_a = normalize_text(app_a.get("date_of_birth"))
    dob_b = normalize_text(app_b.get("date_of_birth"))
    if dob_a and dob_b and dob_a != dob_b:
        return False

    name_a = normalize_name(app_a.get("name"))
    name_b = normalize_name(app_b.get("name"))
    if name_a and name_b and name_a != name_b:
        # Only allow differing name strings if BOTH normalized email and phone match
        # and DOB (if present on both) already matched above.
        return email_match and phone_match and bool(dob_a and dob_b and dob_a == dob_b)

    return True


def deduplicate_applications(
    records: list[ValidApplicationRecord],
) -> tuple[list[ValidApplicationRecord], list[SupersededRecord]]:
    """Collapse exact duplicate application_ids and supersede earlier submissions per person.

    Returns:
        current_records: Latest unique submission for each applicant, in stable order.
        superseded_records: List of (earlier_application_id, replaced_by_application_id).
    """
    if not records:
        return [], []

    # Step 1: Collapse exact duplicate application_ids (e.g. re-exported identical rows)
    by_app_id: dict[str, ValidApplicationRecord] = {}
    for rec in records:
        app_id = normalize_text(rec.data["application_id"])
        existing = by_app_id.get(app_id)
        if existing is None or (rec.submitted_at_dt, rec.line_number) > (
            existing.submitted_at_dt,
            existing.line_number,
        ):
            by_app_id[app_id] = rec

    unique_records = sorted(by_app_id.values(), key=lambda r: r.line_number)
    n = len(unique_records)

    # Step 2: Build candidate pairs via inverted index on normalized email & phone
    email_buckets: dict[str, list[int]] = defaultdict(list)
    phone_buckets: dict[str, list[int]] = defaultdict(list)
    for idx, rec in enumerate(unique_records):
        app = rec.data["applicant"]
        em = normalize_email(app.get("email"))
        ph = normalize_phone(app.get("phone"))
        if em:
            email_buckets[em].append(idx)
        if ph:
            phone_buckets[ph].append(idx)

    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x: int, y: int) -> None:
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[ry] = rx

    candidate_pairs: set[tuple[int, int]] = set()
    for bucket in (*email_buckets.values(), *phone_buckets.values()):
        if len(bucket) > 1:
            for i in range(len(bucket)):
                for j in range(i + 1, len(bucket)):
                    a, b = bucket[i], bucket[j]
                    candidate_pairs.add((min(a, b), max(a, b)))

    for i, j in sorted(candidate_pairs):
        if _same_person(unique_records[i], unique_records[j]):
            union(i, j)

    # Step 3: Group by connected component and keep the latest submission
    groups: dict[int, list[ValidApplicationRecord]] = defaultdict(list)
    for idx, rec in enumerate(unique_records):
        groups[find(idx)].append(rec)

    current_records: list[ValidApplicationRecord] = []
    superseded_records: list[SupersededRecord] = []

    for group in groups.values():
        ordered = sorted(group, key=lambda r: (r.submitted_at_dt, r.line_number), reverse=True)
        latest = ordered[0]
        latest_id = normalize_text(latest.data["application_id"])
        current_records.append(latest)

        for earlier in ordered[1:]:
            earlier_id = normalize_text(earlier.data["application_id"])
            if earlier_id != latest_id:
                superseded_records.append(
                    SupersededRecord(application_id=earlier_id, replaced_by=latest_id)
                )

    current_records.sort(key=lambda r: r.line_number)
    superseded_records.sort(key=lambda s: s.application_id)
    return current_records, superseded_records
