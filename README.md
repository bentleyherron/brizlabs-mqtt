# BrizLabs MQTT

A Home Assistant integration for BrizLabs RY smart string lights, controlled over
**local MQTT** with no cloud and no Bluetooth.

> Status: scaffold. The config flow and entities aren't written yet.

## How it works

The lights run the white-label "Rino" IoT firmware. They connect to a cloud MQTT broker
(`mqtt.brizlabs.com`, plain MQTT on port 1883) and talk on these topics:

| Topic | Direction |
|---|---|
| `rlink/v2/<productId>/<deviceId>/report` | light → broker (state reports) |
| `rlink/v2/<productId>/<deviceId>/issue` | broker → light (commands) |

If you point that hostname at your own broker with a DNS rewrite, the lights connect locally.
This integration then uses Home Assistant's MQTT integration to read reports and send
commands. It has no MQTT client of its own.

The lights sign in with a password that changes, so the broker they connect to has to accept
any login. Use a separate broker for them, bridged to Home Assistant's broker for the
`rlink/#` topics only. Don't open Home Assistant's own broker to anonymous clients.

## Planned features

- Discovery of lights from their MQTT reports, or manual add by product and device ID.
- Light entity: on/off, brightness, colour, and effects for the 20 scenes and 8 music modes.
- Scene speed, scene direction, music sensitivity and an off timer.
- Services for custom scene colours and raw property writes.

## Installation

This repository is private, so HACS can't fetch it. To install, copy
`custom_components/brizlabs_mqtt` into your Home Assistant `config/custom_components/`
folder and restart.

## Development

```bash
uv venv --python 3.14 && source .venv/bin/activate
uv pip install -r requirements_test.txt
pytest
```

## License

MIT
