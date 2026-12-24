# SafeNode

SafeNode: a low-cost fire and electrical early-warning prototype. Student hostels are the first use case; the design also fits homes, markets and schools. It combines fixed alarm rules, a live dashboard, phone alerts and early warning of unusual electrical load. A **node** is one small sensor unit in a room; **safe** is the goal.

## Demo

![SafeNode dashboard: Room B in FIRE state](dashboard-fire.png)

Two simulated rooms. Room B heats up quickly, so the fixed rules raise a FIRE alert and the dashboard shows the reason.

![Telegram FIRE alert on a phone](alert-telegram.png)

The same kind of alert arriving through Telegram, from simulated readings.

## How it works

1. A node in each room reads temperature, smoke and a manual call point.
2. Fixed rules decide NORMAL, FAULT or FIRE. The AI never delays or silences an alarm.
3. The dashboard shows every room live, and can send a Telegram alert to a phone. The demo is fed by the simulator. The node has code to send its readings over Wi-Fi, but this is not yet tested on hardware.
4. A separate demo flags unusual electrical load in simulated data. It is not yet connected to the node or the dashboard.

## Related work

Low-cost ESP32 fire alarms with phone alerts already exist, in research and in Ghana. SafeNode focuses on a multi-room view for hostels, early warning from electrical load, and a design that fails safe.

**Status:** early prototype. Not certified fire safety equipment. Do not rely on it to protect people or property.

## What is here

| Folder | Contents | Needs hardware? |
| --- | --- | --- |
| `dashboard/` | Local web dashboard and a data simulator | No |
| `ai/` | Unusual-load detection on **simulated** data | No |
| `tests/` | Tests for the alarm rules | No |
| `firmware/` | ESP32 sketch for one room node | Yes |

## Run it without hardware

Python 3.9 or newer.

```
python dashboard/server.py
```

Open http://127.0.0.1:8000, then in a second terminal:

```
python dashboard/simulate.py
```

Run the tests:

```
python -m unittest discover -s tests
```

Run the AI demo:

```
pip install -r requirements.txt
python ai/anomaly.py
```

## Bench hardware

| Part | ESP32 pin | Note |
| --- | --- | --- |
| DS18B20 temperature sensor | GPIO4 | 4.7 kOhm pull-up to 3.3 V |
| MQ-2 smoke/gas module, analog out | GPIO34 | Power from 5 V; divide the output to below 3.3 V |
| Push button as call point | GPIO33 to GND | Wired normally closed |
| Active buzzer module (3.3 V logic) | GPIO26 | Use a transistor if it is a bare buzzer |

Without a normally closed button, use a jumper wire from GPIO33 to GND and pull it out to trigger the alarm.

Arduino IDE libraries: `OneWire` and `DallasTemperature`. The MQ-2 is only for learning; it is not a proper smoke detector. The thresholds are placeholders to calibrate.

Never connect this prototype to mains electricity.

## Connect a node over Wi-Fi (not yet tested on hardware)

1. In `firmware/safenode_node/`, copy `secrets.example.h` to `secrets.h` and fill it in. Git ignores `secrets.h`.
2. In PowerShell, start the dashboard so the node can reach it. Use a long random key, the same as `API_KEY` in `secrets.h`:

```powershell
$env:SAFENODE_KEY="your-long-random-key"
$env:SAFENODE_HOST="0.0.0.0"
python dashboard/server.py
```

To run the simulator against a dashboard that has a key, set `SAFENODE_KEY` in its terminal too.

The buzzer is set before each report is sent, and the alarm does not need Wi-Fi.

## Roadmap

- [x] Dashboard and simulator running
- [ ] One ESP32 node with buzzer and call point
- [ ] Send node readings to the dashboard
- [x] Phone alerts
- [ ] Test the load model on real, supervised measurements

## Limits

- The electrical load data is invented by a script, so the AI results say nothing about real hostels.
- The AI never controls the alarm.
- The dashboard has no login. By default only your own computer can open it. If you open it to the network, the key protects incoming readings, but anyone on that network can view the dashboard. Use only a trusted Wi-Fi network; the connection is not encrypted.

## Telegram alerts (optional)

The dashboard can message your phone when a zone enters FIRE or FAULT. This is
an extra notification only: the siren never depends on it.

1. In Telegram, message **@BotFather**, send `/newbot`, and copy the token.
2. Open your new bot and send it any message.
3. Open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy the `chat` `id`.
4. Set both values before starting the server (never commit them):

```bash
export TELEGRAM_BOT_TOKEN="123456:ABC..."
export TELEGRAM_CHAT_ID="123456789"
python dashboard/server.py
```

The same alert is not repeated for a zone within 10 minutes. Without the two
variables, alerts are off. Test it with `python dashboard/simulate.py`.
Keep the token private; if it leaks, revoke it with @BotFather.
