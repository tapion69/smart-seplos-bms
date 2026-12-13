# Smart Seplos BMS 0.1.1 — experimental

Home Assistant add-on for local Bluetooth monitoring of Seplos BMS through MQTT. No BMS settings or switches can be modified. Uses the Apache-2.0 licensed [aiobmsble](https://github.com/patman15/aiobmsble) library (pinned 1.0.0b6). Protocol compatibility and Docker installation still require hardware testing. This is not a safety system.

## Installation / Installation FR

Add the repository https://github.com/tapion69/smart-seplos-bms to the HA add-on store, install Smart Seplos BMS, start Mosquitto and configure the HA MQTT integration. Enable the add-on and inspect the logs. No internet connection is needed at runtime in local mode, but the build downloads Python dependencies.

Ajouter le dépôt dans la boutique de modules complémentaires et installer le module. Mosquitto et l'intégration MQTT doivent être opérationnels. Le Bluetooth est local (BlueZ via D-Bus), pas via un proxy ESPHome. Aucun accès complet au système n'est demandé. Les lectures sont séquentielles, avec nouvelle tentative au cycle suivant. L'application officielle peut monopoliser la connexion BLE : la fermer pendant les essais.

## Configuration

`auto_discover: true` and empty `mac_addresses` scans Seplos-like advertisements; a protocol matcher and successful read are required. Setting MAC addresses restricts polling to the list, even in auto mode. For reliable global values enter every expected battery MAC explicitly. `poll_interval` is a minimum cycle interval, not a guaranteed per-pack refresh; weak radio signals may lengthen it. `stale_after` sets the freshness cutoff. `mqtt_mode: auto` reads the broker service from Supervisor; manual mode permits external MQTT and TLS with standard certificate validation. Default adapter hci0. Persisted counters start at zero on first install, and do not estimate energy during long gaps. HA Utility Meter can derive daily/monthly/yearly counters. Per-device MQTT entities are generated only for data provided by the protocol. Multi-pack aggregate responses are deliberately excluded from global sums pending validation of master/slave topology. Global SOC is only published when every expected sample is fresh and design capacities are known. With automatic discovery and no MAC allowlist, completeness covers known batteries only, not undetected ones. Auto-discovered MACs persist in /data/devices.json. To remove an old battery from the group, set an explicit allowlist. Energy is estimated by integration, not a billing meter. All readings are advisory only.

## Validation

`python -m unittest discover -s tests -v`. Pure computation tests only; no live BLE, Docker or MQTT validation yet. Advanced thresholds, RS485, ESPHome proxy, dashboard generation, adapter-wide reset and dedicated period counters are not implemented in this version. Tests cover simulated data, not actual frame decoding. Supported data depends on hardware and firmware.

## Bluetooth recovery / Récupération Bluetooth

- rescan_seconds: 180 — normal rediscovery interval.
- missing_rescan_seconds: 30 — rediscovery when a known BMS is absent or unreadable.
- recover_stale_connections: false — opt in to a targeted disconnect only; does not restart the adapter or reset the BMS.
- stale_connection_after_seconds: 180 — minimum absence and no successful read; requires two missed successful scans; at most one attempt per address per hour during the running process.
- stale_after: 180 — telemetry freshness, independent from recovery.

Les lectures sont limitées à 30 s par batterie, avec temporisation progressive après erreur. La cadence réelle dépend du nombre de batteries et du signal. Une déconnexion ciblée peut interrompre une autre application qui utilise le même BMS; laisser désactivé si nécessaire. Un contrôleur Bluetooth totalement bloqué peut nécessiter une intervention manuelle. Aucune réinitialisation du contrôleur partagé.

## Manual battery slots / Emplacements manuels

Four optional slots: slot_1_enabled, slot_1_address, slot_1_name, through slot_4. If any slot address is entered, only enabled configured slots are polled, even with auto_discover true. The old mac_addresses list is ignored in this mode. Leave all slot addresses empty to retain legacy behavior. Duplicate and malformed MACs are rejected. At least one configured slot must be enabled. Existing MQTT identifiers remain MAC-based; custom names update discovery metadata (HA user custom names take precedence). Previously monitored excluded devices remain in HA but are marked offline; their historical data is not deleted. Explicit slots define the global expected count, including missing batteries.

## Seplos V3 nested data

Single-pack responses may include cell voltages and temperature sensors under packs[0]. These are decoded without summing a master response with its subpacks. Multi-pack responses are not treated as individual batteries. The per-battery energy counters start when valid samples become eligible; missing historical energy is not reconstructed. Remaining runtime is estimated from remaining Ah and current only during discharge. Hardware-reported temperatures are published only when present.

## Additional direct BMS data

Version 0.1.5 decodes documented EIA/EIB telemetry already received by aiobmsble 1.0.0b6 and, for V3, documented SPA configuration registers using the library's existing CRC-validated read commands. Protocol map: https://github.com/syssi/esphome-seplos-bms/blob/main/docs/XZH%20BMS%20Modbus-RTU%20Protocol.md . These registers are EMS/enclosure values, not necessarily per-pack when the BMS reports multiple packs. Protection values are diagnostic only, never charge/discharge setpoints. Recommended limits are reported by the BMS, not calculated or applied by the add-on. Register semantics and actual BLE SPA response still require hardware validation. Firmware/serial information only if supplied by device. No write functions. read_bms_parameters defaults true; parameters_interval_seconds defaults 3600. Existing computed entities are retained unchanged. Unsupported fields are omitted; previous parameter data is invalidated on a failed refresh. Protocol selection and historical records are not included until BLE read support is verified.

## Voltage display precision

Cell voltages, cell thresholds and balancing voltage/delta settings in V default to three decimal places. Pack/system voltages and voltage limits in V default to two decimal places. The MQTT suggested display precision is set on every discovery message; Home Assistant entity-specific user overrides may take precedence. No measured values are rounded by this display rule. Existing mV deltas are unchanged.
