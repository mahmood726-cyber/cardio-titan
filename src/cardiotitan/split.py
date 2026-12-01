"""Deterministic, pre-registered review->split assignment (blinding).

Rule fixed on 2026-12-01 BEFORE any data or model existed (v1.1 same day, before any model/result: hash on base CD id so review versions share a split). Do not change the
salt or cut-offs: doing so would invalidate every sealed-test result.
"""
import hashlib
import re

SALT = "cardiotitan-v1:"
SEALED_CUT = 25   # bucket <  25      -> SEALED_TEST
VALID_CUT = 35    # 25 <= bucket < 35 -> VALIDATION ; else TRAIN


def base_id(review_id: str) -> str:
    """CD006742_pub3 and CD006742_pub4 are versions of ONE review (same trials): they must share a split."""
    return re.sub(r"_pub\d+$", "", review_id.strip())


def bucket(review_id: str) -> int:
    if not isinstance(review_id, str) or not review_id.strip():
        raise ValueError("review_id must be a non-empty string")
    h = hashlib.sha256((SALT + base_id(review_id)).encode("utf-8")).hexdigest()
    return int(h, 16) % 100


def split_of(review_id: str) -> str:
    b = bucket(review_id)
    if b < SEALED_CUT:
        return "sealed"
    if b < VALID_CUT:
        return "valid"
    return "train"
