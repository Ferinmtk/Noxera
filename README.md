# Noxera

Noxera is a local first home automation brain that runs on Fedora and exposes a small API for phone control. It uses an event bus a rule engine a state engine and Bluetooth presence detection. No cloud is required.

## Features

• Event driven automations  
• Rules loaded from JSON  
• Cooldowns to prevent spam and loops  
• State aware rules using if_state  
• Phone control via FastAPI docs UI  
• Bluetooth presence detection using BLE scans  
• Safe laptop actions with suspend guard  

## Project structure

config  
• devices.json  
• rules.json  
• presence.json  

core  
• event_bus.py  
• brain.py  
• state.py  

controllers  
• laptop.py  
• tv_tcl.py  

interface  
• console_input.py  
• http_api.py  

modules  
• bluetooth_presence.py  
• memory_store.py  

## Setup

Create venv

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

Run

Normal run safe mode

python main.py


Allow suspend only when you mean it

NOXERA_ALLOW_SUSPEND=1 python main.py

Phone control

Server runs on port 8000.

Open docs on your phone on the same wifi

http://YOUR_LAPTOP_IP:8000/docs


Useful endpoints

• GET /health
• GET /logs?limit=20
• GET /state
• POST /quick enter_bedroom leave_bedroom sit_desk leave_desk
• POST /event with JSON body

Bluetooth presence

Set your phone Bluetooth MAC and zone in config/presence.json.

Example

{
  "devices": [
    {
      "id": "phone_ferrin",
      "type": "bluetooth",
      "mac": "48:b8:a3:46:78:98",
      "zone": "bedroom",
      "enter_event": "presence.enter",
      "leave_event": "presence.leave",
      "scan_interval_s": 3,
      "leave_after_misses": 4
    }
  ]
}


Presence enter and leave will be emitted automatically.

Rules and state aware rules

Rules live in config/rules.json.

Fields

• when event and optional zone
• do list of actions
• cooldown_s optional
• if_state optional supports equals and operators not any_of all_of

Example

{
  "when": { "event": "desk.leave", "zone": "desk" },
  "if_state": { "zone.bedroom.occupied": false },
  "cooldown_s": 120,
  "do": [
    { "device_id": "laptop_main", "action": "sleep" }
  ]
}

Safety

Laptop suspend is blocked unless you set NOXERA_ALLOW_SUSPEND=1. Screen off uses lock session on GNOME Wayland.


## 4 Add sample configs that are safe to commit

Make sure these are in the repo

`config/devices.json`

```json
{
  "devices": [
    { "id": "laptop_main", "type": "laptop", "name": "Fedora Laptop" },
    { "id": "tcl_tv", "type": "tv_tcl", "name": "TCL TV", "host": "192.168.1.50" }
  ]
}


config/presence.json
Use your real MAC if you are ok with it being public. If not then put a fake MAC and keep your real one in config/presence.local.json which is ignored.

config/rules.json
Use the working one you already have.