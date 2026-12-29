# Broadlink Magic Home

A Home Assistant integration for BroadLink Magic Home families, maintained by
BroadLink.

The integration connects Home Assistant to a Magic Home family through a Magic
Home gateway, such as the `RM MAX` universal remote. Instead of adding devices
one by one, you import the whole family from the BroadLink Magic Home app. The
gateway then connects to Home Assistant on the local network, and all control
and state updates stay local.

This integration is for Magic Home families. Other BroadLink devices, such as
the `RM4 pro` or the `SP4` smart plug, use the built-in
[Broadlink](https://www.home-assistant.io/integrations/broadlink/) integration.
The Magic Home integration from another manufacturer is
[Magic Home](https://www.home-assistant.io/integrations/flux_led/).

<!-- ha-marketplace:exclude-start -->
## Installation

Requires Home Assistant 2026.12 or newer.

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ibroadlink&repository=ha-broadlink-magic-home&category=integration)

1. Select the badge above, or in Home Assistant go to **Settings** >
   **Marketplace**, and add `https://github.com/ibroadlink/ha-broadlink-magic-home`
   as a custom repository of the type **Integration**.
2. Install **Broadlink Magic Home**.

To install it by hand, copy `custom_components/broadlink_magic_home` into the
`custom_components` folder of your Home Assistant configuration, and restart
Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Prerequisites

- BroadLink Magic Home app for iOS 5.3.2 (14) or newer. Earlier versions
  cannot upload a family to Home Assistant.
- The phone can reach the Home Assistant URL in the QR code. After scanning,
  the app uploads the family directly to this URL, for example
  `http://192.168.1.10:8123`. Home Assistant uses its local URL when one is
  available, and its external URL otherwise. The dialog shows the URL, so check
  it before scanning. To keep the upload on the local network, set a local URL
  under **Settings** > **System** > **Network** and connect the phone to the
  same local network.
- UDP port 12346 is open on the Home Assistant host. The gateway connects to
  Home Assistant on this port. If the host or the network has a firewall, allow
  inbound UDP 12346. No other application may use this port.
- The gateway can reach the Home Assistant host. If the gateway and Home
  Assistant are on different subnets or VLANs, make sure traffic is routed
  between them.
- The gateway is added to the Magic Home app and shows as online.
- Gateway Wi-Fi firmware 62341 or newer, which is required for device state
  reports.

## Setup

Setting up a family has two parts, and both are required:

1. Import the family: scan the QR code shown by Home Assistant with the Magic
   Home app, then confirm the import in Home Assistant.
2. Connect the gateway to Home Assistant: in the Magic Home app, set the
   gateway's third-party connection to **As client** with the Home Assistant IP
   address and port 12346.

Some Magic Home app screenshots below show the Chinese interface. The menu
labels in the steps are the English ones.

### Add the integration

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=broadlink_magic_home)

Go to **Settings** > **Devices & services**, select **Add integration**, and
search for **Broadlink Magic Home**.

The integration has no settings to enter. Adding it shows the **Import a Magic
Home family** dialog with a QR code. Keep this dialog open.

The QR code contains a one-time identifier. It expires after three minutes and
cannot be reused after a successful upload. If it expires, select **Submit**.
Home Assistant shows **Import timed out**. Select **Submit** again to get a new
code.

### Scan the QR code with the Magic Home app

1. Make sure the phone is connected to a Wi-Fi network on the same local
   network as Home Assistant.
2. In the Magic Home app, tap **+** in the upper-right corner of the home page.

   <img src="https://raw.githubusercontent.com/ibroadlink/ha-broadlink-magic-home/main/docs/images/app_01_home.png" alt="Magic Home app home page" width="300">

3. Select **Scan**.

   <img src="https://raw.githubusercontent.com/ibroadlink/ha-broadlink-magic-home/main/docs/images/app_02_scan_menu.png" alt="Scan menu entry" width="300">

4. Scan the QR code shown in the Home Assistant dialog.

   <img src="https://raw.githubusercontent.com/ibroadlink/ha-broadlink-magic-home/main/docs/images/app_03_scan_qr.jpg" alt="Scanning the Home Assistant QR code" width="300">

5. After the app reports a successful upload, return to Home Assistant. The
   dialog moves on to **Confirm Magic Home family** by itself. If it still shows
   the QR code, select **Submit**.
6. Check the family name and the number of gateways and devices, then select
   **Submit**. Home Assistant creates the family, or updates it if the family
   was imported before.

The family is not imported until you submit the confirmation in Home Assistant.
Scanning alone is not enough.

### Connect the gateway to Home Assistant

1. On the app home page, tap the gateway.
2. Tap the menu button in the upper-right corner and select **Device details**.

   <img src="https://raw.githubusercontent.com/ibroadlink/ha-broadlink-magic-home/main/docs/images/app_04_gateway_menu.jpg" alt="Gateway menu" width="300">

3. Select **Connect to 3rd-party**.

   <img src="https://raw.githubusercontent.com/ibroadlink/ha-broadlink-magic-home/main/docs/images/app_05_device_details.jpg" alt="Device details" width="300">

4. Select **As client**. Leave **As server** not set.

   <img src="https://raw.githubusercontent.com/ibroadlink/ha-broadlink-magic-home/main/docs/images/app_06_connect_third_party.png" alt="Connect to 3rd-party" width="300">

5. Enter the connection settings:
   - **Port number**: `12346`
   - **IP address**: the local IPv4 address of the Home Assistant host

   <img src="https://raw.githubusercontent.com/ibroadlink/ha-broadlink-magic-home/main/docs/images/app_07_client.png" alt="As client settings" width="300">

6. Tap **Save** in the upper-right corner. The app sends the settings to the
   gateway, so keep the phone close to the gateway while saving.

After saving, the **As client** row shows the Home Assistant address and port,
for example `192.168.1.10:12346`. The gateway then connects to Home Assistant.
Home Assistant matches the gateway to the imported family by its MAC address,
creates areas for the rooms, and makes the devices available.

### Reimport a family

Import the family again after adding, changing, or removing devices in the app.
Add the integration again, scan the new QR code, and confirm the import. Home
Assistant identifies the family by its family ID, updates the existing entry,
and removes entities of devices that no longer exist. Each QR code can be used
only once. If several imports of the same family are open, the first one you
confirm is used and Home Assistant closes the others.

A gateway can belong to only one imported family. To move a gateway to another
family, remove it from the first family in the app and reimport that family
first.

The gateway client settings are kept, so you usually do not need to configure
the gateway again. If devices cannot be controlled after a reimport, refer to
[Devices cannot be controlled after reimporting a family](#devices-cannot-be-controlled-after-reimporting-a-family).

## Supported devices

The family is a device in Home Assistant. Its gateways and devices are grouped
under it, and each room of the family becomes an area.

- **Gateways**: `RM MAX` (sold as Universal Remote). A family may contain
  several gateways. Commands are sent to every online gateway of the family.
- **Lights**: RGB/CW and white lights, with on, off, and brightness, plus RGB
  color and color temperature when the light supports them.
- **Air conditioners**: a climate entity with on and off, auto, cool, heat,
  fan, and dry modes, a target temperature from 16 to 30 °C in 1 °C steps, and
  auto, low, medium, and high fan speed.
- **Three-in-one thermostat panels**: a climate entity for the air conditioner,
  a climate entity named **Floor heating**, and a fan named **Fresh air** with
  speed and preset modes.
- **Switch panels and plugs**: one switch per channel.
- **Curtains**: a cover with open, close, stop, and position. The position is
  reported by the curtain once its travel limits are set in the Magic Home app.
  Without travel limits, the cover shows the position from the last command.
- **Scenes**: a scene that you can activate.
- **RM child devices**: refer to [RM child devices](#rm-child-devices).

The state of these devices is reported by the device through the gateway.
After a command, Home Assistant shows the requested state right away. A device
report that still carries the old value is ignored for up to 30 seconds, until
the device confirms the change.

Light groups are imported but not shown, because the gateway does not report a
reliable group state.

> [!NOTE]
> Version 0.1.0 was tested with real devices for family import, the gateway
> connection, lights, air conditioners, and scenes. The other device types are
> covered by automated tests. If something does not work with your device,
> please [open an issue](https://github.com/ibroadlink/ha-broadlink-magic-home/issues).

### RM child devices

RM child devices are infrared or RF devices controlled through an `RM MAX`
gateway. The family import includes the key list of each device and the code
of every key. Home Assistant uses the key list to determine available actions.
Air conditioners, curtains, and relay panels use device-specific commands
instead of single key codes. For example, a drying rack that only has a
raise key only offers an open action.

IR and RF devices do not report their state. Their entities show the state from
the last command sent with the entity's own controls. Keys sent with the
**Send RM command** action do not change this state. For an infrared air
conditioner, changes made with the original remote control are not shown.

- **TV, set-top box, smart box**: a TV media player with power, volume, mute,
  playback, and channel up and down.
- **Projector**: a projector media player.
- **DVD player, amplifier**: a receiver media player.
- **Speaker**: a speaker media player.
- **Air conditioner**: a climate entity.
- **Curtain**: a cover with open, close, and stop.
- **Drying rack**: a cover, plus a light when the device has light keys.
- **Fan, air purifier**: a fan with power.
- **Light**: a light with on and off.
- **Water heater, humidifier**: a switch.
- **Robot vacuum**: a vacuum with start and return to base.
- **Relay panel**: up to eight channels. If a key list is available, only
  channels with both on and off keys appear as switches.
- **Learned IR or RF device**: one button per learned key, named after the key.

### Send RM command

To press keys that have no matching entity feature, such as number keys or a
menu key, use the `broadlink_magic_home.send_rm_command` action.

| Field | Description |
| --- | --- |
| `device_id` | The RM child device that sends the key. |
| `command` | Name of a key in the device's imported key list, or the name of a learned key, such as `menu`. |

```yaml
action: broadlink_magic_home.send_rm_command
data:
  device_id: 0123456789abcdef0123456789abcdef
  command: menu
```

## Unsupported devices

- Radar sensors and radar configuration
- Temperature and humidity sensors
- Door sensors and RM door devices
- Energy, runtime, and trigger-count sensors
- The real power and playback state of TVs and set-top boxes

## Data updates

The gateway pushes device state to Home Assistant as soon as it changes. Home
Assistant also asks for the state of a device after sending it a command.

The gateway connects to Home Assistant on UDP port 12346. Home Assistant never
connects to the gateway, so you do not need to enter the gateway IP address or
open any port on the gateway.

- The gateway sends periodic heartbeats. Home Assistant identifies it by MAC
  address and follows changes of its IP address and source port.
- A gateway is offline after 180 seconds without any message. Devices are
  unavailable while all gateways of the family are offline, and recover when a
  gateway sends a heartbeat again.
- After Home Assistant restarts, the gateway reconnects with its next
  heartbeat.

For routed networks, allow UDP traffic in both directions between the gateway
network and Home Assistant.

> [!IMPORTANT]
> Use Magic Home gateways only on a trusted local network. The gateway protocol
> does not authenticate the gateway, so a device on the same network that knows
> the gateway's MAC address could pretend to be the gateway. Do not expose UDP
> port 12346 to the internet or to untrusted networks such as a guest Wi-Fi.

## Data and privacy

The Magic Home app uploads the family data directly to Home Assistant. Home
Assistant only stores the fields required for local control, and control and
state updates stay on the local network. Diagnostics of a family do not include
MAC addresses, device IDs, keys, family and device names, or network addresses.

## Troubleshooting

### The app shows "invalid or expired import session"

The QR code expired after three minutes or was already used. Close the Home
Assistant dialog, add the integration again, and scan the new QR code.

### The app reports an upload failure, or Home Assistant keeps waiting

- Update the Magic Home app. iOS requires version 5.3.2 (14) or newer.
- Connect the phone to a Wi-Fi network on the same local network as Home
  Assistant.
- Make sure the phone can open the Home Assistant URL in the QR code.
- Generate a new QR code if the previous one expired.
- Check whether a reverse proxy blocks the family import request.

### The family is imported, but the gateway is unavailable

- Make sure the gateway's client IP address is the local IPv4 address of the
  Home Assistant host, and that the port is `12346`.
- Allow inbound UDP 12346 in the host and network firewall.
- Check the routing if Home Assistant and the gateway are on different subnets.

### Saving the client settings on the gateway fails

The phone is too far from the gateway. Move closer to the gateway and save
again.

### Devices cannot be controlled after reimporting a family

In the Magic Home app, open the gateway's **Device details** > **Connect to
3rd-party** > **As client** page and save the settings again, as in
[Connect the gateway to Home Assistant](#connect-the-gateway-to-home-assistant).
Keep the same IP address and port, and keep the phone close to the gateway. The
devices can be controlled again once the gateway reconnects.

### Control works, but the state does not update

- Make sure the gateway Wi-Fi firmware is version 62341 or newer.
- Wait for the status query or the next device report.
- RM child devices, and curtains without travel limits, only show the state
  from the last command. Set the curtain travel limits in the Magic Home app to
  get position reports.

### Devices are missing after a change in the app

Reimport the family. The import is a full snapshot of the family and updates
the existing entry.

### Reporting a problem

Turn on debug logging for the integration and its library, reproduce the
problem, and attach the log and the diagnostics of the family to an
[issue](https://github.com/ibroadlink/ha-broadlink-magic-home/issues).

```yaml
logger:
  logs:
    custom_components.broadlink_magic_home: debug
    broadlink_magic: debug
```

## Removing the integration

Go to **Settings** > **Devices & services**, select **Broadlink Magic Home**,
and delete the family. Then open the gateway's **Connect to 3rd-party** page in
the Magic Home app and tap **Clear**. The gateway stops connecting to Home
Assistant.

## License

Apache License 2.0. See [LICENSE](LICENSE).
