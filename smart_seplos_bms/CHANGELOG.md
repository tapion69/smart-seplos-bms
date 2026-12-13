# 0.1.6 — experimental
- Set MQTT suggested display precision for all cell voltages and cell voltage settings to 3 decimals; all pack/system voltages and voltage limits to 2 decimals.
- Preserve underlying numeric values, existing unique IDs, and current precision. HA user precision overrides take precedence.

# 0.1.5 — experimental
- Read and expose documented V3 EIA/EIB telemetry registers already received, including recommended limits and reported capacities.
- Optional periodic read-only SPA protection/settings and device information (one separate attempt per interval, failures isolated from telemetry).
- Keep existing computed entities; no new calculated energy, runtime or statistics.
- Reduce unrelated BlueZ/D-Bus debug output.

# 0.1.4 — experimental
- Decode single-pack Seplos V3 nested cell voltages and temperature sensors.
- Fix eligibility of one-pack nested responses for aggregate and per-device energy counters.
- Publish MOSFET and ambient temperatures when identified, estimated runtime, and global extrema.
- Keep multi-pack master responses excluded to prevent double counting; debug nested payload shape.

# 0.1.3 — experimental
- Four optional named MAC slots; strict allowlist takes precedence over automatic discovery and the legacy MAC list.
- Disabled slots excluded from polling and aggregate. MAC-based MQTT identities preserved.
- FR/EN slot configuration labels; old options remain valid.

# 0.1.2 — experimental
- Preserve configuration compatibility with 0.1.0: new BLE recovery options are optional in Supervisor validation and use safe runtime defaults when absent or null.
- Existing MQTT and device configuration is unchanged.

# 0.1.1 — experimental
- Docan-style configurable BLE rescans, per-address retry backoff and optional targeted stale disconnect.
- 30 s BMS read timeout, healthy devices polled first.
- No adapter-wide restart or BMS writes.

# 0.1.0 — experimental
- Local BLE scan and protocol identification; MQTT auto-discovery.
- Per-device telemetry and conservative parallel aggregate.
- Persistent estimated per-battery energy counters.
- No control commands. Pending hardware validation.
