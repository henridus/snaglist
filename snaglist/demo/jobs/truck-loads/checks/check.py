from loads import truck_loads

for volume, capacity, trips in ((48, 12, 4), (49, 12, 5), (5, 12, 1), (0, 12, 0)):
    got = truck_loads(volume, capacity)
    assert got == trips, f"{volume} m³ in trucks of {capacity} m³ should be {trips} trips, got {got}"
try:
    truck_loads(10, 0)
except ValueError:
    pass
else:
    raise AssertionError("a capacity of 0 was accepted")
