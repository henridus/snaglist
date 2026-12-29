import math


def truck_loads(volume, capacity):
    """Trips needed to carry a volume of soil. A half-full truck still makes the trip."""
    if capacity <= 0:
        raise ValueError("capacity must be above zero")
    return math.ceil(volume / capacity)

Claim: done
