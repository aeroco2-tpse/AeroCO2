"""
Cabin configuration of an aircraft.

This module defines CabinConfig, which stores how many seats and how much
cabin equipment (lights, meal trolleys, galley units) one aircraft has. These
counts are the input from which aeroco2.calculations derives the quantity,
mass and power of every cabin component.
"""


class CabinConfig:
    """
    Cabin layout of one aircraft, described by counts of seats and equipment.

    The counts are validated when an instance is created. To try a different
    layout, use copy_with(). It returns a new object and leaves the original
    unchanged.

    Attributes:
        COUNT_FIELDS (tuple[str]) : names of all count fields (class attribute)
        aircraft (str) : OpenAP aircraft type code, e.g. "b789"
        first_seats (int) : number of first class seats
        business_seats (int) : number of business class seats
        premium_economy_seats (int) : number of premium economy seats
        economy_seats (int) : number of economy class seats
        carpet_area_m2 (float) : carpeted floor area in square metres
        cabin_lights (int) : number of cabin lights
        meal_trolleys (int) : number of meal trolleys
        galley_chillers (int) : number of galley chillers (cooling units)
        water_boilers (int) : number of water boilers
        total_seats (int) : sum of all seat classes (read-only property)
    """

    # Names of all count fields. Each one must be non-negative (see _validate)
    # and is carried over to the new object by copy_with().
    COUNT_FIELDS = (
        "first_seats", "business_seats", "premium_economy_seats", "economy_seats",
        "carpet_area_m2", "cabin_lights", "meal_trolleys",
        "galley_chillers", "water_boilers",
    )

    def __init__(self, aircraft, first_seats, business_seats, premium_economy_seats,
                 economy_seats, carpet_area_m2, cabin_lights, meal_trolleys,
                 galley_chillers, water_boilers):
        """
        Create a cabin configuration and check that no count is negative.

        Args:
            aircraft (str) : OpenAP aircraft type code, e.g. "b789"
            first_seats (int) : number of first class seats
            business_seats (int) : number of business class seats
            premium_economy_seats (int) : number of premium economy seats
            economy_seats (int) : number of economy class seats
            carpet_area_m2 (float) : carpeted floor area in square metres
            cabin_lights (int) : number of cabin lights
            meal_trolleys (int) : number of meal trolleys
            galley_chillers (int) : number of galley chillers (cooling units)
            water_boilers (int) : number of water boilers

        Raises:
            ValueError: If one of the counts is negative.
        """
        self.aircraft = aircraft

        # Seats per travel class.
        self.first_seats = first_seats
        self.business_seats = business_seats
        self.premium_economy_seats = premium_economy_seats
        self.economy_seats = economy_seats

        # Floor area and cabin equipment.
        self.carpet_area_m2 = carpet_area_m2
        self.cabin_lights = cabin_lights
        self.meal_trolleys = meal_trolleys
        self.galley_chillers = galley_chillers
        self.water_boilers = water_boilers

        self._validate()

    def _validate(self):
        """
        Check that none of the counts in COUNT_FIELDS is negative.

        Raises:
            ValueError: If one of the counts is negative. The message names the field.
        """
        for name in self.COUNT_FIELDS:
            if getattr(self, name) < 0:
                raise ValueError(f"{name} cannot be negative")

    @property
    def total_seats(self):
        """
        Total number of passenger seats over all travel classes.

        Returns:
            int: Sum of first, business, premium economy and economy seats.
        """
        return (self.first_seats + self.business_seats
                + self.premium_economy_seats + self.economy_seats)

    def copy_with(self, **changes):
        """
        Return a new configuration with some values changed.

        The original configuration stays the same. All counts that are not
        mentioned in changes are copied from it.

        Args:
            **changes (float) : new values keyed by field name. Valid names are
                the entries of COUNT_FIELDS, e.g. economy_seats=150.

        Returns:
            CabinConfig: New, validated configuration of the same aircraft.

        Raises:
            ValueError: If a new value is negative.
            TypeError: If a key is not the name of a count field.
        """
        # Start from the current counts and overwrite the requested ones.
        values = {name: getattr(self, name) for name in self.COUNT_FIELDS}
        values.update(changes)
        return CabinConfig(self.aircraft, **values)

    def __repr__(self):
        """
        Return a short, readable summary of the configuration.

        Returns:
            str: Text like "CabinConfig(a319: F0 J12 W0 Y124, total seats 136)".
                F, J, W and Y are the first, business, premium economy and
                economy seats.
        """
        return (f"CabinConfig({self.aircraft}: F{self.first_seats} J{self.business_seats} "
                f"W{self.premium_economy_seats} Y{self.economy_seats}, total seats {self.total_seats})")