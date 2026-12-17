import math
from io import StringIO

import pytest

from scripts.compare_origins import PREFIX, SUFFIX, compare

HEADER = ",".join(PREFIX + SUFFIX)


def row(prediction=49956.473305456544, **changes):
    e = prediction - 50000
    fields = dict(
        zip(
            PREFIX + SUFFIX,
            (
                "fixture,USA,exports,v2-expanding,evaluation,Lag ridge,3,True,2020-01,1,"
                "2020-02,2014-01,2020-01,73,50000,"
                f"{prediction},{e},{abs(e)},{e * e},100,20000,49000,51000"
            ).split(","),
            strict=True,
        )
    )
    return ",".join((fields | changes).values())


def ledger(*rows):
    return StringIO("\n".join((HEADER, *rows)))


def test_roundoff_and_material_forecast():
    assert compare(ledger(row()), ledger(row(49956.47330545655)), "v2") == 1
    with pytest.raises(ValueError, match="predicted"):
        compare(ledger(row()), ledger(row(49956.47330546)), "v2")


@pytest.mark.parametrize(
    "field,value",
    [
        ("market", "CAN"),
        ("flow", "imports"),
        ("vintage", "new"),
        ("method", "v3-separated"),
        ("origin", "2020-02"),
        ("target", "2020-03"),
        ("selected", "False"),
        ("model", "other"),
        ("lead", "2"),
        ("horizon", "6"),
        ("n", "72"),
        ("observed", "50000.0"),
        ("lower", ""),
        ("upper", "51000.000001"),
        ("squared", "1"),
        ("absolute", "0"),
        ("residual", "0"),
        ("scale", "NaN"),
        ("scale2", "inf"),
        ("predicted", "-inf"),
    ],
)
def test_reject_change(field, value):
    with pytest.raises(ValueError, match=field):
        compare(ledger(row()), ledger(row(**{field: value})), "v2")


def test_structure_and_alignment():
    a, b = row(), row(market="JPN")
    for left, right in [
        (ledger(a, b), ledger(a)),
        (ledger(a), ledger(a, b)),
        (ledger(a, b), ledger(b, a)),
        (ledger(a, a), ledger(a, a)),
        (ledger(a), ledger(a + ",")),
        (ledger(a), StringIO(HEADER.replace("lead", "step") + "\n" + a)),
    ]:
        with pytest.raises(ValueError):
            compare(left, right, "v2")


def test_empty_bounds_and_near_zero_squared_error():
    a = row(block="selection", lower="", upper="")
    assert compare(ledger(a), ledger(a), "v2") == 1
    with pytest.raises(ValueError, match="lower"):
        compare(ledger(a), ledger(row(block="selection", lower="0", upper="")), "v2")
    with pytest.raises(ValueError, match="inconsistent"):
        compare(ledger(row(50000)), ledger(row(50000, squared="1e-24")), "v2")
    assert compare(ledger(row(50000)), ledger(row(math.nextafter(50000, math.inf))), "v2")
