import pytest

from aeroco2.cabin import CabinConfig


@pytest.fixture
def config():
    return CabinConfig(
        aircraft="b789",
        first_seats=8, business_seats=30, premium_economy_seats=21, economy_seats=228,
        carpet_area_m2=230, cabin_lights=200, meal_trolleys=30,
        galley_chillers=5, water_boilers=6,
    )


# ---------- __init__: values are stored ----------

def test_stores_aircraft(config):
    assert config.aircraft == "b789"


def test_stores_seats(config):
    assert config.first_seats == 8
    assert config.business_seats == 30
    assert config.premium_economy_seats == 21
    assert config.economy_seats == 228


def test_stores_other_counts(config):
    assert config.carpet_area_m2 == 230
    assert config.cabin_lights == 200
    assert config.meal_trolleys == 30
    assert config.galley_chillers == 5
    assert config.water_boilers == 6


# ---------- _validate: negative values are rejected ----------

@pytest.mark.parametrize("field", CabinConfig.COUNT_FIELDS)
def test_negative_value_raises(config, field):
    with pytest.raises(ValueError, match=field):
        config.copy_with(**{field: -1})


def test_zero_is_allowed(config):
    cfg = config.copy_with(first_seats=0)
    assert cfg.first_seats == 0


# ---------- total_seats ----------

def test_total_seats(config):
    assert config.total_seats == 8 + 30 + 21 + 228      # 287


def test_total_seats_follows_changes(config):
    edited = config.copy_with(economy_seats=200)
    assert edited.total_seats == 8 + 30 + 21 + 200      # 259


def test_total_seats_is_read_only(config):
    with pytest.raises(AttributeError):
        config.total_seats = 500


# ---------- copy_with ----------

def test_copy_with_changes_value(config):
    edited = config.copy_with(economy_seats=250)
    assert edited.economy_seats == 250


def test_copy_with_keeps_other_values(config):
    edited = config.copy_with(economy_seats=250)
    assert edited.business_seats == 30
    assert edited.carpet_area_m2 == 230
    assert edited.aircraft == "b789"


def test_copy_with_leaves_original_unchanged(config):
    config.copy_with(economy_seats=250)
    assert config.economy_seats == 228


def test_copy_with_returns_new_object(config):
    edited = config.copy_with()
    assert edited is not config


def test_copy_with_several_changes(config):
    edited = config.copy_with(premium_economy_seats=0, economy_seats=260)
    assert edited.premium_economy_seats == 0
    assert edited.economy_seats == 260


def test_copy_with_unknown_field_raises(config):
    with pytest.raises(TypeError):
        config.copy_with(economy_seat=250)       # typo: missing "s"


# ---------- __repr__ ----------

def test_repr(config):
    assert repr(config) == "CabinConfig(b789: F8 J30 W21 Y228, total seats 287)"