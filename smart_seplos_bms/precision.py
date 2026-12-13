"""Default display precision for MQTT numeric sensors (no value rounding)."""

def display_precision(field, unit):
    if unit == 'V':
        # All cell voltages, including alarms, protections and balancing deltas.
        if field.startswith(('cell_', 'reported_cell_', 'setting_cell_', 'setting_balance_')):
            return 3
        # Pack/system voltages, including recommended and PCS voltage limits.
        return 2
    if field == 'current':
        return 2
    return None
