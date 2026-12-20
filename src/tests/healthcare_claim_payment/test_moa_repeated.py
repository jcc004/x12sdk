"""
test_moa_repeated.py

A MOA segment repeated inside one 835 claim loop (2100), where the guide allows
it once: the file stays refused, and the message says what is wrong instead of
"Input should be a valid dictionary or instance of MoaSegment".

Inputs are the medicare-part-a sample, edited inline.
"""

import os

from x12sdk.io import X12ModelReader
from x12sdk.v5010.segments import MoaSegment
from x12sdk.validation import check

from ..support import assert_eq_model, resources_directory

SAMPLE = os.path.join(resources_directory, "835_005010X221A1", "medicare-part-a.835")
MOA = "MOA***MA02~\n"


def sample() -> str:
    with open(SAMPLE) as handle:
        return handle.read()


def repeated(text: str, se_count: str = "SE*29") -> str:
    assert text.count(MOA) == 1 and "SE*28" in text
    return text.replace(MOA, MOA + MOA, 1).replace("SE*28", se_count, 1)


def test_the_unedited_sample_is_valid():
    result = check(sample(), allow_paths=False)
    assert result.valid is True
    assert result.problems == []


def test_a_repeated_moa_is_still_refused():
    result = check(repeated(sample()), allow_paths=False)
    assert result.valid is False
    assert result.transactions == []


def test_a_repeated_moa_is_reported_once_and_in_words():
    result = check(repeated(sample()), allow_paths=False)
    assert len(result.problems) == 1, result.problems
    message = result.problems[0].message
    assert "MOA segment is repeated" in message
    assert "only once" in message
    assert "valid dictionary or instance" not in message


def test_the_segment_count_alone_is_not_the_signal():
    # with SE01 left stale the file is refused too, and still says why
    result = check(repeated(sample(), se_count="SE*28"), allow_paths=False)
    assert result.valid is False
    assert any("MOA segment is repeated" in p.message for p in result.problems)


def test_the_unedited_sample_round_trips_byte_for_byte():
    assert_eq_model(SAMPLE)


def test_a_segment_instance_still_builds_and_validates_again():
    # the fix must not break building models from instances
    with X12ModelReader(sample(), allow_paths=False) as reader:
        model = next(iter(reader.models()))
    loop = model.loop_2000[1].loop_2100[0]
    built = MoaSegment(claim_payment_remark_code_1="MA02")
    assert built.x12() == "MOA***MA02~"

    again = type(loop).model_validate(loop)
    assert again.x12() == loop.x12()
    assert again.moa_segment.x12() == "MOA***MA02~"

    rebuilt = type(loop)(
        clp_segment=loop.clp_segment,
        cas_segment=loop.cas_segment,
        nm1_segment=loop.nm1_segment,
        moa_segment=built,
        dtm_segment=loop.dtm_segment,
    )
    assert rebuilt.x12() == loop.x12()

    again_model = type(model).model_validate(model)
    assert again_model.x12() == model.x12()
