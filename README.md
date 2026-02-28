# Elgato Ring Light HTTP Control

CLI tool and provisioning script for the Elgato Ring Light. No app required — just HTTP.

## Setup

### Network

The light runs an HTTP API on port `9123`. It only supports **2.4GHz Wi-Fi**.

If the light is on an isolated IoT VLAN, make sure your workstation's network can route to it (stateful firewall rules work fine — no special inbound rule needed if your trusted net allows all outbound).

### First-time Wi-Fi Provisioning

When the light is factory reset, it broadcasts its own AP (`Elgato Ring Light XXXX`).

1. Factory reset: hold the button 10+ seconds
2. Connect to the light's AP
3. Run the provisioning script:

```bash
python3 provision.py --ssid "YourNetwork" --password "YourPassword"
```

4. The light reboots and joins your Wi-Fi. Find its IP via your router's DHCP leases.

**How provisioning works:** The light serves a setup web page at `http://192.168.62.1:9123/`. Credentials are AES-128-CBC encrypted using a key derived from the device's firmware build number and hardware board type, then PUT to `/elgato/wifi-info` as `application/octet-stream`. The script replicates this process.

Dependencies: `pip install cryptography requests`

### CLI Tool

Copy `light` somewhere in your `$PATH`:

```bash
chmod +x light
cp light ~/.local/bin/
```

Set the light IP (default is `192.168.2.77`):

```bash
export ELGATO_LIGHT_IP=192.168.x.x
```

## Usage

```bash
light status              # Show current state
light on                  # Turn on
light on 80               # Turn on at 80% brightness
light on 80 200           # Turn on at 80%, neutral color
light off                 # Turn off
light toggle              # Toggle on/off
light brightness 50       # Set brightness to 50%
light temp 250            # Set color temperature
light set 80 200          # Set brightness and temperature
light info                # Show device info
```

## API Reference

Base URL: `http://<ip>:9123/elgato`

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/lights` | Current light state |
| PUT | `/lights` | Set light state |
| GET | `/accessory-info` | Device info (model, MAC, firmware, serial) |

### Light State Object

```json
{
  "numberOfLights": 1,
  "lights": [
    {
      "on": 1,
      "brightness": 80,
      "temperature": 200
    }
  ]
}
```

### Parameters

| Field | Range | Description |
|-------|-------|-------------|
| `on` | 0-1 | 0 = off, 1 = on |
| `brightness` | 0-100 | Brightness percentage |
| `temperature` | 143-344 | Color temp in mireds (higher = warmer) |

### Temperature Reference

| Mireds | Kelvin | Description |
|--------|--------|-------------|
| 143 | ~7000K | Cool / blue |
| 172 | ~5800K | Daylight |
| 200 | ~5000K | Neutral |
| 250 | ~4000K | Warm white |
| 300 | ~3300K | Warm |
| 344 | ~2900K | Warmest / orange |

### Examples

```bash
# Get state
curl http://192.168.x.x:9123/elgato/lights

# Set state
curl -X PUT http://192.168.x.x:9123/elgato/lights \
  -H "Content-Type: application/json" \
  -d '{"numberOfLights":1,"lights":[{"on":1,"brightness":80,"temperature":200}]}'
```

## Stream Deck Integration

Works with [StreamController](https://github.com/StreamController/StreamController) and the [Elgato Key Light plugin](https://github.com/StreamController/PluginStore):

- **Toggle button**: `com_memclash_elgatokeylight::ToggleButton`
- **Brightness dial**: `com_memclash_elgatokeylight::Dial` with `current_dial_selection: 0`
- **Color temp dial**: `com_memclash_elgatokeylight::Dial` with `current_dial_selection: 1`

Set the light IP in the plugin settings.

## Device Info

- **Model**: Elgato Ring Light
- **Wi-Fi**: 2.4GHz only
- **API Port**: 9123
- **mDNS Service**: `_elg._tcp`
