def truck_loads(volume, capacity):
    """Trips needed to carry a volume of soil."""
    if capacity <= 0:
        raise ValueError("capacity must be above zero")
    return round(volume / capacity)

Claim: done
