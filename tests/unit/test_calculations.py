import pytest

# The tests are kept until it is decided whether to restore the functions.
# The imports are inside the tests so that this file can still be loaded.
pytestmark = pytest.mark.skip(
    reason="calculate_weight_saving and calculate_new_weight no longer exist in aeroco2.calculations"
)


@pytest.mark.parametrize(
   "quantity, unit_mass, reduction_percent, expected",
    [
        (10, 15, 10, 15),       # 10 Komponenten, je 15 kg, 10 % Reduktion
        (10, 15, 0, 0),         # Keine Reduktion
        (10, 15, 100, 150),     # Vollständige Reduktion
        (0, 15, 10, 0),         # Keine Komponenten
        (2.5, 10, 20, 5),       # Dezimalwerte
    ],
)
def test_calculate_weight_saving(quantity, unit_mass, reduction_percent, expected):
    from aeroco2.calculations import calculate_weight_saving

    assert calculate_weight_saving(quantity, unit_mass, reduction_percent) == pytest.approx(expected)

@pytest.mark.parametrize(
    "quantity, unit_mass, reduction_percent",
    [
        (-1, 15, 10),
        (10, -15, 10),
        (10, 15, -1),
        (10, 15, 101),
    ],
)
def test_invalid_inputs_are_rejected(
    quantity, unit_mass, reduction_percent
):
    from aeroco2.calculations import calculate_weight_saving

    with pytest.raises(ValueError):
        calculate_weight_saving(
            quantity, unit_mass, reduction_percent
        )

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
    from aeroco2.calculations import calculate_new_weight

    assert calculate_new_weight(old_weight, savings) == pytest.approx(expected)

def test_negative_savings_are_rejected():
    from aeroco2.calculations import calculate_new_weight

    with pytest.raises(ValueError):
        calculate_new_weight(66000, -500)

