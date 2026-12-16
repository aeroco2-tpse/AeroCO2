# aeroco2/cabin.py

class CabinConfig:
    COUNT_FIELDS = (
        "first_seats", "business_seats", "premium_economy_seats", "economy_seats",
        "carpet_area_m2", "cabin_lights", "meal_trolleys",
        "galley_chillers", "water_boilers",
    )

    def __init__(self, aircraft, first_seats, business_seats, premium_economy_seats,
                 economy_seats, carpet_area_m2, cabin_lights, meal_trolleys,
                 galley_chillers, water_boilers):
        self.aircraft = aircraft

        # seats
        self.first_seats = first_seats
        self.business_seats = business_seats
        self.premium_economy_seats = premium_economy_seats
        self.economy_seats = economy_seats

        # other counts
        self.carpet_area_m2 = carpet_area_m2
        self.cabin_lights = cabin_lights
        self.meal_trolleys = meal_trolleys
        self.galley_chillers = galley_chillers
        self.water_boilers = water_boilers

        self._validate()

    def _validate(self):
        for name in self.COUNT_FIELDS:
            if getattr(self, name) < 0:
                raise ValueError(f"{name} cannot be negative")

    @property
    def total_seats(self):
        return (self.first_seats + self.business_seats
                + self.premium_economy_seats + self.economy_seats)

    def copy_with(self, **changes):
        """Return a NEW config with some values changed. The original stays the same."""
        values = {name: getattr(self, name) for name in self.COUNT_FIELDS}
        values.update(changes)
        return CabinConfig(self.aircraft, **values)

    def __repr__(self):
        return (f"CabinConfig({self.aircraft}: F{self.first_seats} J{self.business_seats} "
                f"W{self.premium_economy_seats} Y{self.economy_seats}, total seats {self.total_seats})")