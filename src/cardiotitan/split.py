"""Deterministic, pre-registered review->split assignment (blinding).

Rule fixed on 2026-12-01 BEFORE any data or model existed. Do not change the
salt or cut-offs: doing so would invalidate every sealed-test result.
"""
import hashlib

SALT = "cardiotitan-v1:"
SEALED_CUT = 25   # bucket <  25      -> SEALED_TEST
VALID_CUT = 35    # 25 <= bucket < 35 -> VALIDATION ; else TRAIN


def bucket(review_id: str) -> int:
    if not isinstance(review_id, str) or not review_id.strip():
        raise ValueError("review_id must be a non-empty string")
    h = hashlib.sha256((SALT + review_id.strip()).encode("utf-8")).hexdigest()
    return int(h, 16) % 100


def split_of(review_id: str) -> str:
    b = bucket(review_id)
    if b < SEALED_CUT:
        return "sealed"
    if b < VALID_CUT:
        return "valid"
    return "train"
