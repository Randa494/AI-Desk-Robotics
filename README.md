# AI Desk Robot – Laptop Application (Team 2)

Desktop application for the AI Desk Robot: computer vision, productivity tools
and the connections to the robot and the AI backend.

## Features

- Focus monitoring from the camera: face detection, head pose and gaze
  (`FOCUSED`, `DISTRACTED`, `AWAY`)
- Focus statistics and history
- Schedule, reminders with sound, and daily tasks
- PC control (websites, programs, volume, media, lock)
- Smart Home and Robot Control pages
- Voice commands received from the AI backend

## Run (Windows, Python 3.11)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Data is saved locally in `data/app.db`, which is not part of the repository.

## Folders

| Folder | Content |
|---|---|
| `application/` | User interface and local storage |
| `computer_vision/` | Face, head pose, gaze and focus detection |
| `communication/` | WebSocket connection to the AI backend |
| `assistant/` | Voice commands |
| `pc_control/` | Actions on the laptop |
| `robot_control/` | Connection to the robot (ESP32) |
| `smart_home/` | Connection to the smart home devices |
| `tests/` | Try one part alone: `python -m tests.camera_test` |

## Connecting the other parts

All addresses are in [`connections.py`](connections.py).

- **Team 1 (robot):** the message format is described at the top of
  [`robot_control/link.py`](robot_control/link.py) and
  [`smart_home/link.py`](smart_home/link.py). `tests/fake_robot.py` stands in for
  the robot while testing.
- **Team 3 (AI backend):** see
  [`communication/communication_contract.md`](communication/communication_contract.md).

## Status

The connections to the robot, the smart home and the AI backend have been
tried with stand-ins only, not with the real hardware or backend.
