import pytest

from aeroco2.calculations import calculate_new_weight


@pytest.mark.parametrize(
    "old_weight, savings, expected",
    [
        (66000, 1000, 65000),   # typical case
        (66000, 0, 66000),      # no savings -> remains the same
        (100.5, 0.5, 100.0),    # Decimal numbers
        (1000, 1000, 0),        # Edge case: saved everything
    ],
)
def test_calculate_new_weight(old_weight, savings, expected):
    assert calculate_new_weight(old_weight, savings) == pytest.approx(expected)

def test_negative_savings_are_rejected():
    with pytest.raises(ValueError):
        calculate_new_weight(66000, -500)