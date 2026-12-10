from aeroco2.calculations import calculate_new_weight


def test_calculate_new_weight():
    result = calculate_new_weight(66000, 500)

    assert result == 65500


def test_calculate_new_weight_without_savings():
    result = calculate_new_weight(66000, 0)

    assert result == 66000


def test_calculate_new_weight_with_decimal_values():
    result = calculate_new_weight(66000, 125.5)

    assert result == 65874.5
