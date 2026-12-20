"""
test_claim_level_nm1_dq_837d.py

An NM1*DQ segment placed in the claim loop (2300) of a 5010 837D, where only
the line level (loop 2310 and the service line) has a place for it: the file
stays refused, and the problem names the segment and the loop instead of only
reporting a wrong SE segment count.

Inputs are the subscriber-restoration sample, edited inline.
"""

import glob
import os

import pytest

from x12sdk.validation import check

from .support import resources_directory

DIRECTORY = os.path.join(resources_directory, "837_005010X224A2")
SAMPLE = os.path.join(DIRECTORY, "subscriber-restoration.837")
SAMPLES = sorted(glob.glob(os.path.join(DIRECTORY, "*.837")))

NM1 = "NM1*DQ*1*SMITH*JANE~\n"
AFTER_CLAIM_DTP = "DTP*472*D8*20260110~\n"
AFTER_FIRST_LINE = "SV3*AD:D0120*45.00****1~\n"
MESSAGE = "NM1 inside loop 2300 is not allowed"


def sample() -> str:
    with open(SAMPLE) as handle:
        return handle.read()


def insert_after(anchor: str, se_count: str) -> str:
    text = sample()
    assert text.count(anchor) == 1 and "SE*26*" in text
    return text.replace(anchor, anchor + NM1, 1).replace("SE*26*", se_count, 1)


def claim_level(se_count: str) -> str:
    return insert_after(AFTER_CLAIM_DTP, se_count)


def messages(text: str) -> str:
    result = check(text, allow_paths=False)
    assert result.valid is False
    return " | ".join(p.message for p in result.problems)


def test_the_unedited_sample_is_valid():
    result = check(sample(), allow_paths=False)
    assert result.valid is True
    assert result.problems == []


# A guard, not a test of the fix: these files were refused before it too.
@pytest.mark.parametrize(
    "se", ["SE*27*", "SE*26*"], ids=["count_raised", "count_stale"]
)
def test_a_claim_level_nm1_dq_is_still_refused(se):
    result = check(claim_level(se), allow_paths=False)
    assert result.valid is False
    assert result.transactions == []


@pytest.mark.parametrize(
    "se", ["SE*27*", "SE*26*"], ids=["count_raised", "count_stale"]
)
def test_a_claim_level_nm1_dq_is_named_with_its_loop(se):
    assert MESSAGE in messages(claim_level(se))


def test_the_count_is_not_the_reported_problem_when_it_is_right():
    # SE01 is correct for the edited file, so the count is not what is wrong
    assert "SE segment count" not in messages(claim_level("SE*27*"))


def test_the_same_segment_at_line_level_is_still_valid():
    text = insert_after(AFTER_FIRST_LINE, "SE*27*")
    result = check(text, allow_paths=False)
    assert result.valid is True, [p.message for p in result.problems]
    assert result.problems == []


def test_all_837d_samples_are_present():
    assert len(SAMPLES) >= 3, SAMPLES


@pytest.mark.parametrize("path", SAMPLES, ids=os.path.basename)
def test_every_837d_sample_stays_valid(path):
    with open(path) as handle:
        result = check(handle.read(), allow_paths=False)
    assert result.valid is True, [p.message for p in result.problems]
