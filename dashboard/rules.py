"""Fixed alarm rules. No machine learning here, on purpose."""

HEAT_LIMIT_C = 57.0      # placeholder, calibrate
RISE_LIMIT_C = 8.0       # rise within one minute, placeholder
SMOKE_LIMIT = 2000       # raw ESP32 reading (0-4095), placeholder


def evaluate(temp_c, temp_rise_c, smoke_raw, call_point):
    """Return (status, reason). Status is FIRE, FAULT or NORMAL."""
    if call_point:
        return "FIRE", "call point activated"
    if smoke_raw is not None and smoke_raw >= SMOKE_LIMIT:
        return "FIRE", "smoke level high"
    if temp_c is None:
        return "FAULT", "temperature sensor not responding"
    if temp_c >= HEAT_LIMIT_C:
        return "FIRE", "temperature high"
    if temp_rise_c >= RISE_LIMIT_C:
        return "FIRE", "temperature rising fast"
    return "NORMAL", ""
