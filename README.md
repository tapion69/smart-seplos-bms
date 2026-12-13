# Smart Seplos BMS 0.1.5 — experimental

Home Assistant add-on for local Bluetooth monitoring of Seplos BMS via MQTT. Read-only; no settings or switches can be modified. Uses [aiobmsble](https://github.com/patman15/aiobmsble) (Apache-2.0, pinned 1.0.0b6). Hardware compatibility remains to be validated.

## Installation FR

Dans Home Assistant : Paramètres > Modules complémentaires > Boutique > menu ⋮ > Dépôts. Ajouter https://github.com/tapion69/smart-seplos-bms puis installer Smart Seplos BMS. Mosquitto et l'intégration MQTT doivent être opérationnels. Démarrer et consulter les logs. Bluetooth local via BlueZ/D-Bus, pas de proxy ESPHome. Fermer l'application officielle pendant les essais.

## Installation EN

Add this repository URL to the Home Assistant add-on store, install Smart Seplos BMS, configure MQTT and start. Local BlueZ adapter required. Close the official BMS app during testing.

## Configuration

Automatic discovery with empty mac_addresses; explicit MAC list restricts polling and defines expected packs. MQTT auto uses Supervisor broker service; manual mode supports external broker and TLS. Poll interval is a minimum cycle interval. Data becomes unavailable after stale_after. Global measurements require fresh samples for every known pack; multi-pack responses are excluded to avoid double counting. Global SOC additionally requires known design capacities. Discovery cannot detect missing, never-seen packs. Energy counters are estimated and persisted; HA Utility Meter can create daily/monthly/yearly counters.

## Validation

Experimental release, not a safety system. Unit tests cover simulated measurements, not real BLE frames. Docker, live BLE and MQTT require validation. RS485, ESPHome proxy, dashboard generation and advanced settings are not included yet.

## BLE recovery

Docan-style options: rescan_seconds (180), missing_rescan_seconds (30), recover_stale_connections (false), stale_connection_after_seconds (180). Targeted disconnect only, at most once per address per hour in the running process. No adapter reset. See DOCS.md.

## Manual slots

Four named MAC slots are available. Configuring any slot address restricts polling to enabled slots; leave all empty for legacy automatic discovery. See DOCS.md.

Additional read-only BMS parameters and direct telemetry in 0.1.5. See DOCS.md. Hardware validation pending.
