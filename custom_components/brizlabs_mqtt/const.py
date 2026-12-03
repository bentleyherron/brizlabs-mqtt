"""Constants for the BrizLabs MQTT integration."""

DOMAIN = "brizlabs_mqtt"

# Topic layout used by the lights' Rino "rlink" firmware.
TOPIC_PREFIX = "rlink/v2"
TOPIC_REPORT = "report"  # set -> Home Assistant
TOPIC_ISSUE = "issue"  # Home Assistant -> set
