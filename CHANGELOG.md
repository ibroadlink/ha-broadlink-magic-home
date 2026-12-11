# Changelog

## 0.1.1

- Fix QR family imports from some Magic Home Android builds failing with
  "mtag data is not valid JSON" (#1). Requires `broadlink-magic` 0.1.2.

## 0.1.0

First release in the Home Assistant Marketplace.

- Import a Magic Home family from the BroadLink Magic Home app with a QR code,
  and connect its `RM MAX` gateways to Home Assistant over the local network.
- Lights, air conditioners, three-in-one thermostat panels (air conditioner,
  floor heating, and fresh air), switch panels and plugs, curtains, and scenes.
- RM child devices: media players, climate, covers, fans, lights, switches,
  vacuums, and one button per learned key, plus the `send_rm_command` action.
- Diagnostics without identifiers.
- English and Simplified Chinese translations.
