"""Manual battery slots, preserving MAC-based MQTT identities."""
import re

def mac(value):
    value=str(value or '').strip().upper()
    if not re.fullmatch(r'(?:[0-9A-F]{2}:){5}[0-9A-F]{2}',value):
        raise ValueError(f'Invalid MAC address: {value!r}')
    return value

def select_devices(options, remembered):
    """Return expected devices, custom names, allowed MACs, and strict mode."""
    slots={}
    seen=set()
    configured=False
    for i in range(1,5):
        addr=str(options.get(f'slot_{i}_address') or '').strip()
        if not addr:
            continue
        configured=True
        addr=mac(addr)
        if addr in seen:
            raise ValueError(f'Duplicate MAC address in slot {i}: {addr}')
        seen.add(addr)
        if options.get(f'slot_{i}_enabled') is False:
            continue
        slots[addr]=str(options.get(f'slot_{i}_name') or f'Batterie {i}').strip() or f'Batterie {i}'
    if configured:
        if not slots:
            raise ValueError('All configured battery slots are disabled')
        return {a:remembered.get(a,a) for a in slots},slots,set(slots),True
    allowed={mac(a) for a in (options.get('mac_addresses') or [])}
    if not options.get('auto_discover',True) and not allowed:
        raise ValueError('No MAC addresses configured; enable discovery or set battery slots')
    if allowed:
        return {a:remembered.get(a,a) for a in sorted(allowed)}, {},allowed,True
    return dict(remembered),{},set(),False

def display_name(address, known, names):
    return names.get(address, f'Seplos {known.get(address,address)}')
