import pandas as pd
import pytest

from aeroco2.cabin import CabinConfig
from aeroco2.calculations import component_masses, adjust_component_masses, cabin_mass


# ---------- small, hand-made test data ----------

@pytest.fixture
def config():
    return CabinConfig(
        aircraft="b789",
        first_seats=0, business_seats=10, premium_economy_seats=0, economy_seats=100,
        carpet_area_m2=50, cabin_lights=20, meal_trolleys=4,
        galley_chillers=1, water_boilers=2,
    )   # total_seats = 110


@pytest.fixture
def components():
    return pd.DataFrame({
        "component":       ["economy_seat",  "business_seat",  "carpet",         "oven"],
        "count_basis":     ["economy_seats", "business_seats", "carpet_area_m2", "total_seats"],
        "count_per_basis": [1,               1,                1,                1 / 32],
        "unit_mass":       [10.0,            80.0,             2.0,              20.0],
    })


# ---------- component_masses ----------

def test_component_masses_quantities(components, config):
    table = component_masses(components, config)
    q = dict(zip(table["component"], table["quantity"]))
    assert q["economy_seat"] == 100
    assert q["business_seat"] == 10
    assert q["carpet"] == 50
    assert q["oven"] == 4          # 110 / 32 = 3.44 → rounded up to 4


def test_component_masses_mass_column(components, config):
    table = component_masses(components, config)
    m = dict(zip(table["component"], table["mass_kg"]))
    assert m["economy_seat"] == 1000.0      # 100 × 10
    assert m["oven"] == 80.0                # 4 × 20


def test_component_masses_unknown_basis(components, config):
    components.loc[0, "count_basis"] = "economy_seat_typo"
    with pytest.raises(ValueError, match="economy_seat_typo"):
        component_masses(components, config)


def test_component_masses_does_not_change_input(components, config):
    before = components.copy()
    component_masses(components, config)
    pd.testing.assert_frame_equal(components, before)


# ---------- cabin_mass ----------

def test_cabin_mass_total(components, config):
    # 1000 + 800 + 100 + 80
    assert cabin_mass(components, config) == pytest.approx(1980.0)


def test_cabin_mass_changes_with_seats(components, config):
    fewer = config.copy_with(economy_seats=90)     # 10 seats less = 100 kg, total 100 → oven stays 4
    assert cabin_mass(components, fewer) == pytest.approx(1880.0)


# ---------- adjust_component_masses ----------

def test_adjust_reduces_by_percent(components):
    adjusted = adjust_component_masses(components, {"economy_seat": -20})
    seat = adjusted.loc[adjusted["component"] == "economy_seat", "unit_mass"].item()
    assert seat == pytest.approx(8.0)              # 10 × 0.8


def test_adjust_leaves_other_components(components):
    adjusted = adjust_component_masses(components, {"economy_seat": -20})
    carpet = adjusted.loc[adjusted["component"] == "carpet", "unit_mass"].item()
    assert carpet == 2.0


def test_adjust_does_not_change_original(components):
    adjust_component_masses(components, {"economy_seat": -20})
    seat = components.loc[components["component"] == "economy_seat", "unit_mass"].item()
    assert seat == 10.0


def test_adjust_empty_changes(components):
    adjusted = adjust_component_masses(components, {})
    pd.testing.assert_frame_equal(adjusted, components)


def test_adjust_unknown_component(components):
    with pytest.raises(ValueError, match="Unknown component"):
        adjust_component_masses(components, {"spaceship": -10})


def test_adjust_more_than_100_percent(components):
    with pytest.raises(ValueError, match="more than 100"):
        adjust_component_masses(components, {"carpet": -150})


def test_adjust_then_cabin_mass(components, config):
    adjusted = adjust_component_masses(components, {"economy_seat": -20})
    saved = cabin_mass(components, config) - cabin_mass(adjusted, config)
    assert saved == pytest.approx(200.0)           # 100 seats × 2 kg

