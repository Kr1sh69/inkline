# DiscLine | Brake disc production

[Project website](https://kr1sh69.github.io/inkline/) · [Browser demo](https://kr1sh69.github.io/inkline/demo.html) · [Source ZIP](https://kr1sh69.github.io/inkline/source.zip)

DiscLine simulates a cast-iron brake disc from blank to final inspection. Choose a work order, introduce a defect or jam, and follow the serial numbers through four stations. All measurements, thresholds, times and probabilities are educational assumptions. Never use them to inspect real brakes.

## Run the Python project

Extract the [source ZIP](https://kr1sh69.github.io/inkline/source.zip) and open a terminal in the folder containing `prod.py`. With Python 3.12, run either command.

    python prod.py --trace
    python hmi.py

[`prod.py`](prod.py) prints a tick-by-tick trace and the measurements behind each decision. [`hmi.py`](hmi.py) opens a desktop panel using Tkinter. Check Tk support with `python -m tkinter`. On Debian or Ubuntu install `python3-tk` if needed. Standalone mode runs without Docker or a database. Choose a target, press **Start**, then **Inject defect**. Select the rejected row to see the failed measurement.

![A Python replay of the five-disc order with two runout failures](docs/brake_disc_production_line.gif)

To regenerate the replay, run the following in a Python environment. [`anim.py`](anim.py) uses Matplotlib and Pillow to render the same seed-42 simulation as `prod.py`. It saves `brake_disc_production_line.gif` in the current folder.

    python -m pip install -r requirements.txt
    python anim.py

The [public demo](https://kr1sh69.github.io/inkline/demo.html) runs a portable JavaScript model in one tab. Refreshing clears it. For persistent measurements and Grafana, follow the instructions below.

## Start the full application

Install Docker with Compose v2 and start the engine in Linux container mode. Extract the whole ZIP, or clone this repository. Open a terminal in the folder containing `compose.yaml`.

    docker compose up --build -d
    docker compose ps -a

1. Allow time for the first image downloads. The setup job should exit with code 0. InfluxDB, the HMI and Grafana stay running.
2. Open [the operator HMI](http://localhost:8000) and [the Grafana dashboard](http://localhost:3000). Or run `python hmi.py --connect` on your computer to control the same Python service from Tkinter. Both ports are local. Grafana opens as a read-only viewer. No manual imports or passwords are needed.
3. Select 5, 10 or 25 accepted discs and press **Start**. After five production ticks the first inspection appears. Panels for individual discs need a completed inspection.
4. To finish, run `docker compose down`. Named volumes retain measurements and generated credentials. Export the active order before shutdown. The in-memory work order and serial counter restart with the Python process.

Windows users can also run `Start.cmd` and `Stop.cmd` after opening Docker Desktop. If startup stalls, run `docker compose logs --tail 60`. Check for port conflicts on 8000 and 3000. If InfluxDB is offline the HMI flags it and retries on the next sample. Missed points are lost. Keep the database, configuration and key volumes together.

## Operate and inspect

- **Stop** pauses transport without emptying stations. **Start** resumes the same order.
- **Inject defect** raises the next available measurement above its limit. A red station marks a failed check. The disc continues to final inspection, where it counts once even if multiple checks failed.
- **Transfer jam** blocks production. **Reset** clears the jam and discards unfinished work. The line waits for Start. Discarded serials are recorded separately. Completed counts and station statistics remain. Reset also clears work if pressed during normal operation.
- Filter the last ten inspections by result. Three or more rejects in this window cause a quality warning. **Export JSON** includes the entire current order and the list of discarded serials. After completion select a target and press **New order** to clear order totals.
- The nominal probability of a failed measurement is 4% per station. The simulation samples independently. A passing value is uniform within its limits, rounded to three decimal places. A failed value is one quarter of the range above the upper limit.

| Station | Check | Inclusive range | Ticks |
| --- | --- | --- | --- |
| Casting | Blank mass | 6.8–7.2 kg | 1 |
| CNC turning | Outer diameter | 299.8–300.2 mm | 2 |
| Face grinding | Thickness | 24.9–25.1 mm | 1 |
| Final inspection | Axial runout | 0–0.08 mm | 1 |

A two-slot first-in, first-out buffer holds castings before CNC. Each tick processes downstream stations first. Casting stops when the queue is full or accepted plus unfinished discs reach the target. Each rejection frees one slot for a replacement.

## Reproduce the experiment

Python 3.12 and the standard library are sufficient for the model and unit tests.

    python line.py --seed 42 --target 5 --rate 0
    python line.py --seed 42 --target 5 --rate 0.04
    python -m unittest discover -s tests -v

| Seed 42 | Inspected | Accepted | Rejected | Ticks | Yield | Order OEE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 5 | 5 | 0 | 13 | 100% | 76.9% |
| 4% | 7 | 5 | 2 | 17 | 71.4% | 58.8% |

At 4%, discs 1 and 2 fail with 0.10 mm runout. With a fixed seed the measurements repeat, while timestamps reflect the current run. Try `--rate 1 --max-ticks 25` to see the run terminate with an error when the target is impossible. The JSON snapshot from `line.py` shows at most ten recent inspections. Run `prod.py` with the same options to print all inspections.

Order OEE is a teaching approximation. Availability is running ticks divided by elapsed ticks between first start and completion, including pauses and faults. Performance is two ideal ticks times inspected count divided by running ticks. Quality is accepted divided by inspected. OEE multiplies these three ratios before rounding. Undefined ratios display zero. A short fault-free order still loses time filling the line.

On a **fresh, idle test stack only**, `python tests/integration.py` starts a ten-disc order, forces a defect and a jam, resets the line and checks actual results from all 12 Grafana panels. GitHub Actions runs this check on an isolated Compose stack on each push.

## Implementation and course connections

The [production-line lesson](https://advancedprogrammingsrh.github.io/production-line.html) and [class example](https://github.com/AdvancedProgrammingSRH/BallPenProductionLine) inspired the station contract, serialised workpieces, bounded buffer and separate visualisation. Here the same disc accumulates four measurements. No assembly of separate components is required.

- `stations.py` defines dataclasses, an abstract station, measuring stations, final inspection and a quality enum. `line.py` owns the state machine, deque, clock and work orders.
- `prod.py` captures the station and queue positions after each tick. `anim.py` interpolates the movement between these snapshots. `hmi.py` drives its own Line or polls the server once per second.
- `server.py` advances the simulation about once per second and protects commands and snapshots with a lock. GET `/api/state` returns the display snapshot and GET `/api/order` includes the full history. POST to `/api/start`, `/api/stop`, `/api/reset`, `/api/jam`, `/api/reject` or `/api/new` with the header `X-DiscLine: control`. Start and new accept a JSON target from 1 to 1000.
- `web/` renders the Python snapshot. `docs/` hosts the portfolio, standalone simulator, recorded screenshots and downloadable project. Git tracks source and dashboard changes together. The ZIP omits its own copy.
- `setup_db.py` provisions InfluxDB 2.7.11 and separate read and write tokens. `producer.py` writes line protocol to organization `lecture`, bucket `factory`. Each tick produces a machine sample. A completed disc adds one inspection event containing its serial, order, four values, result and reasons.
- `monitoring/` provisions Grafana 11.6.0 with Flux queries. The state history uses three E10-inspired categories. Running is productive, stopped and complete are standby, and a jam is unscheduled downtime. Temperature approaches 38 °C in operation and 22 °C otherwise, closing 12% of the gap each tick.

This is a local teaching system. A real line would need validated sensors, independent safety controls, authenticated operators and durable order recovery. ChatGPT assisted with design, code, tests, documentation and debugging.

### Repository languages

The GitHub Languages panel counts the Python application and tests. The optional browser interface uses HTML, CSS and JavaScript. GitHub Pages serves the portfolio. The Windows launchers and Dockerfile handle setup. The path rules in `.gitattributes` exclude these supporting files from the percentage. All files remain available for inspection.
