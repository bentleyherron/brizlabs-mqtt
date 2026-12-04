#!/bin/sh
# Writes the bridge to Home Assistant's Mosquitto from the environment, then
# starts Mosquitto. Keeps the bridge password out of Git.
#
# BRIDGE_TOPICS is a space-separated list of topic filters bridged both
# ways, e.g. "rlink/#". Never bridge "#": that would expose all of Home
# Assistant's MQTT traffic to devices on this open broker.
set -eu

: "${HA_MQTT_HOST:?}" "${HA_MQTT_USER:?}" "${HA_MQTT_PASSWORD:?}" "${BRIDGE_TOPICS:?}"

umask 077
mkdir -p /tmp/bridge.d
conf=/tmp/bridge.d/home-assistant.conf
cat > "$conf" <<EOF
connection home-assistant
address ${HA_MQTT_HOST}:1883
remote_username ${HA_MQTT_USER}
remote_password ${HA_MQTT_PASSWORD}
remote_clientid thegrid-iot-mqtt
cleansession true
try_private true
notifications false
restart_timeout 5 60
EOF

set -f  # keep '#' and '+' in topic filters from being globbed
for topic in $BRIDGE_TOPICS; do
    case "$topic" in
        "#"|"+"*) echo "Refusing to bridge '$topic': too broad" >&2; exit 1 ;;
    esac
    echo "topic $topic both 1" >> "$conf"
    echo "Bridging $topic to Home Assistant"
done

# Mosquitto reads its config as root, then drops to the mosquitto user.
exec /usr/sbin/mosquitto -c /mosquitto/config/mosquitto.conf
