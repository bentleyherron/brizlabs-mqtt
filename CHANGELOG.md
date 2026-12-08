# Changelog

## 0.2.0

### Breaking

- Scenes, color schemes, colors and effects are named by keys in automations and service calls: `alternate_flowing` for "Alternate Flowing", `red_green` for "Red/Green", `music_jazz` for "Music: Jazz". The names shown in Home Assistant are unchanged, and can now be translated. Update automations that select one by name.

### Changed

- **Scene reverse** reads as off until it is switched on. It read as unknown before.
- **Color scheme** stays selected while a scene runs in that scheme's colors.
- A set that only reconnects to the broker is no longer treated as rebooted, so its look is not sent again.
- Icons for Color, Color scheme, Scene speed, Music sensitivity, Off timer and Scene reverse.

### Fixed

- **Scene speed** and **Scene reverse** went unknown after a set rebooted. They are kept, and sent to the set again.

## 0.1.1

The first release of this fork, from [mjmcg/brizlabs-mqtt](https://github.com/mjmcg/brizlabs-mqtt) 0.1.0.

### Added

- **Color** dropdown with nine named colors.

### Fixed

- Switching a set on, or changing its brightness, restarted its stock pattern.
- A set that rebooted came back on its stock pattern.
- A scene picked over a color scheme ran in its previous colors.
