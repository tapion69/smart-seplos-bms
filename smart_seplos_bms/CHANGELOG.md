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
