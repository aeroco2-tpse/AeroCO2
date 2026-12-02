"""Tests for the electrical load model."""

import pytest
from aeroco2.cabin.electrical import fuel_model_a, fuel_model_c, co2_from_fuel

"model a is the formel without traction"
def test_model_a_8h():
    # 1.8173 kW → 3.486 kg fuel over 8 h
    assert abs(fuel_model_a(1.8173, 8.0) - 3.486) < 0.01

"model c is the formel with traction, a bit more precise"
def test_model_c_8h():
    # 1.8173 kW → 2.066 kg fuel over 8 h
    assert abs(fuel_model_c(1.8173, 8.0) - 2.066) < 0.01


def test_co2():
    assert abs(co2_from_fuel(3.486) - 11.016) < 0.01