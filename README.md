# BrizLabs MQTT

Control BrizLabs RY smart string lights from Home Assistant over your own network: no
cloud, no Bluetooth.

> A maintained fork of [mjmcg/brizlabs-mqtt](https://github.com/mjmcg/brizlabs-mqtt), the
> original project by Matt McGarry (@mjmcg). Report problems with this fork
> [here](https://github.com/bentleyherron/brizlabs-mqtt/issues).

> Status: early. This fork is tested on one set (firmware 0.3.4); the original is in use
> on three.

## What you get

- **A light** with on/off, brightness, color and effects: the app's 20 scenes and 8 music
  modes.
- **Three dropdowns:**
  - **Scene:** the 20 animated scenes, named as in the BrizLabs app.
  - **Color scheme:** the app's 26 multicolor schemes (Control → Schemes), named by their
    colors, like "White/Red".
  - **Color:** the nine single colors those schemes are built from.
- **Controls:** Scene speed, Scene reverse, Music sensitivity, and an Off timer in
  minutes.
- **Discovery:** when a set is heard from, Home Assistant offers to add it.
- **The firmware version** on the device page.

A scene picked while a scheme shows runs in that scheme's colors, and the scheme stays
selected.

## What you need

- Home Assistant 2026.10 or later, with its MQTT integration set up.
- A machine that can run a second, small MQTT broker in Docker. It can be the one that
  runs Home Assistant's broker, but not the same broker.
- A DNS server you control (AdGuard Home, Pi-hole or your router).

Once the lights are moved, the BrizLabs app and cloud no longer reach them. Bluetooth
control in the app may stop too: it did on a set with firmware 0.3.4.

## Set it up

### 1. Bring the lights onto your network

The lights only talk to the broker their firmware names, `mqtt.brizlabs.com`, and sign in
with a password that changes. To bring them local you need three things:

1. **An open broker for the lights.** `broker/` has a Docker Compose file for one: Mosquitto
   that accepts any login and bridges only the `rlink/#` topics to Home Assistant's broker.

   ```bash
   cd broker
   cp .env.example .env    # set HA_MQTT_HOST, HA_MQTT_USER, HA_MQTT_PASSWORD
   docker compose up -d
   ```

   Create the bridge login on Home Assistant's broker first. The container refuses to
   bridge `#`, which would expose all of Home Assistant's MQTT traffic.
2. **A DNS rewrite** of `mqtt.brizlabs.com` to the broker's IP, for the lights' IPs only
   if your DNS server can. Give the lights DHCP reservations first.
3. **A firewall rule** that lets only the lights' IPs reach the broker on TCP 1883, since
   it checks no logins.

Then power-cycle the lights.

[DEPLOY.md](DEPLOY.md) walks through all of this step by step, with a check after each
step. It's written so you can point an AI agent at it to help.

### 2. Install the integration

With the Marketplace (Home Assistant 2026.11 and later) or HACS: add
`bentleyherron/brizlabs-mqtt` as a custom repository (type Integration), install
**BrizLabs MQTT**, and restart Home Assistant.

Or copy `custom_components/brizlabs_mqtt` into your Home Assistant
`config/custom_components/` folder and restart.

### 3. Add the lights

Home Assistant offers to add each set the first time it hears from it, usually when the
set powers on. To add one by hand, go to **Settings → Devices & services → Add
integration → BrizLabs MQTT** and enter the two IDs from its MQTT topic,
`rlink/v2/<product ID>/<device ID>/report`.

## Use it in automations

Automations and service calls name a scene, scheme, color or effect by its key: the name
in lower case, with `_` for spaces and `/`. "Alternate Flowing" is `alternate_flowing`,
"Red/Green" is `red_green`, "Music: Rock & Roll" is `music_rock_and_roll`.

```yaml
action: select.select_option
target:
  entity_id: select.front_string_1_color_scheme
data:
  option: red_green
```

`brizlabs_mqtt.set_scene_colors` sets the colors scenes run in, and can switch scene at
the same time:

```yaml
action: brizlabs_mqtt.set_scene_colors
target:
  entity_id: light.front_string_1
data:
  colors: ["ff0000", "00ff00", [0, 0, 255]]
  scene: chasing
```

`brizlabs_mqtt.set_properties` sends raw data point values, for anything the entities
don't cover:

```yaml
action: brizlabs_mqtt.set_properties
target:
  entity_id: light.front_string_1
data:
  properties: {speed: 80, isForward: false}
```

## Limits

A set can't be asked for its state. It reports only whether it is on, its scene and that
scene's colors, and it sends no heartbeat. So:

- **Entities show what Home Assistant last sent or heard.** They are right as long as
  changes are made in Home Assistant. A press of the set's own button is not seen.
- **Unknown until first set:** Scene speed, Music sensitivity and Off timer. Scene reverse
  reads as off until it is switched on.
- **A set that loses power still shows its last state.** When it comes back, the
  integration switches it on again with its last color or scheme, or the scene picked
  from one, and its scene speed and direction. Music modes are not restored.
- **Home Assistant restarts** keep the last known state.

## How it works

The lights run the white-label "Rino" IoT firmware. They connect to an MQTT broker at
`mqtt.brizlabs.com` (plain MQTT on port 1883) and talk on these topics:

| Topic | Direction |
|---|---|
| `rlink/v2/<productId>/<deviceId>/report` | light → broker (state reports) |
| `rlink/v2/<productId>/<deviceId>/issue` | broker → light (commands) |

With that hostname pointed at your own broker, the lights connect locally. The integration
reads their reports and sends commands through Home Assistant's MQTT integration; it has
no MQTT client of its own.

The broker the lights connect to has to accept any login, because theirs changes. That is
why it is a separate broker, bridged to Home Assistant's for the `rlink/#` topics only.
Don't open Home Assistant's own broker to anonymous clients.

## Development

```bash
uv venv --python 3.14 && source .venv/bin/activate
uv pip install -r requirements_test.txt
ruff check . && ruff format --check . && mypy && pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

MIT
