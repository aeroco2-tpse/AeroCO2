def calculate_weight_saving(
    quantity: float,
    unit_mass: float,
    reduction_percent: float
) -> float:
    """
    Calculate the weight saving based on the number of components, their unit mass, and the reduction percentage.
    """
    if quantity < 0:
        raise ValueError("Quantity cannot be negative")

    if unit_mass < 0:
        raise ValueError("Unit mass cannot be negative")

    if not 0 <= reduction_percent <= 100:
        raise ValueError("Reduction must be between 0 and 100")

    return (
        quantity
        * unit_mass
        * reduction_percent / 100
    )

def calculate_total_weight_saving(selected_components):
    """
    Calculate the total weight saving for a list of selected components.

    Args:
        selected_components : Each dict should contain 'quantity', 'unit_mass', and 'reduction_percent'.
    Returns:
        float: Total weight saving in kg.
    """
    total_saving = 0.0
    for component in selected_components:
        saving = calculate_weight_saving(
            quantity=component["quantity"],
            unit_mass=component["unit_mass"],
            reduction_percent=component["reduction_percent"]
        )
        total_saving += saving
    return total_saving

def calculate_new_weight(old_weight, savings ):
    """
    Calculate the new weight based on the old weight.
    
    Parameters:
    old_weight (float): The previous weight value.
    savings (float): The amount by which to reduce the weight.

    Returns:
    float: The new weight value.
    """
    if old_weight <= 0:
        raise ValueError("Old weight must be positive")

    if savings < 0:
        raise ValueError("Savings cannot be negative")

    new_weight = old_weight - savings

    if new_weight < 0:
        raise ValueError("New weight must be positive")

    return new_weight