# DiscLine | Brake disc production

[Website](https://kr1sh69.github.io/inkline/) · [Browser demo](https://kr1sh69.github.io/inkline/demo.html) · [Test screenshots](evidence/) · [Source ZIP](https://kr1sh69.github.io/inkline/source.zip)

DiscLine follows each brake disc from casting to final inspection. The operator sets an order target, controls the line and can trace a rejection to a specific measurement. The model uses teaching values. They cannot establish whether a real brake disc is safe.

## Start the simulation

Extract the ZIP or clone this repository. Open a terminal in the folder containing [simulation.py](simulation.py). With Python 3.12 and Tkinter installed, run the desktop application.

    python simulation.py

Choose **5 good discs**, press **Start**, then **Inject defect**. The first disc reaches inspection after five production ticks. Select a rejected row to compare the measured value with the allowed range. This standalone mode needs no database. Check Tk support with `python -m tkinter`.

![Python operator panel showing the active order, four stations and inspection log](evidence/01-running.png)

## Production stages

| Station | Measurement | Inclusive range | Ticks |
| --- | --- | --- | ---: |
| 1. Casting | Blank mass | 6.8–7.2 kg | 1 |
| 2. CNC turning | Outer diameter | 299.8–300.2 mm | 2 |
| 3. Face grinding | Thickness | 24.9–25.1 mm | 1 |
| 4. Final inspection | Axial runout | 0–0.08 mm | 1 |

A two-slot first-in, first-out queue feeds the lathe. The line processes downstream stations first, so a casting can never skip a station. Each serial keeps all four readings. Final inspection counts a disc once, even when several checks fail. A failed disc releases its place in the order for a replacement.

**Stop** preserves the queue. **Start** resumes the order. **Transfer jam** blocks further production. **Reset** clears the jam and discards unfinished discs while retaining completed totals. Three rejects in the last ten inspections trigger a warning. **Export JSON** saves every finished disc and the discarded serials. After completion, choose a target and press **New order**.

## Monitored operation

Start Docker Desktop or a Docker engine with Compose v2 and Linux containers. Run the following in the project folder to launch the monitored desktop and Grafana.

    python simulation.py --monitor

To start the services manually, run `docker compose up --build -d`. Open the [browser panel](http://127.0.0.1:8000) or use `python hmi.py --connect` for the same order in Tkinter. The [Grafana dashboard](http://127.0.0.1:3000) opens read-only. Check `docker compose ps -a` if startup stalls. The setup job should exit with code 0. Check ports 8000 and 3000 and inspect `docker compose logs` for any errors.

The Python service sends three measurements to the InfluxDB 2 bucket `factory` in the `lecture` organization.

| Measurement | When it is recorded | Example fields |
| --- | --- | --- |
| `machine` | Each one-second tick | Mode, E10 category, spindle temperature, queue and counts |
| `inspection` | Once per finished disc | Serial, four readings, decision and reasons |
| `operator` | Each accepted command, batched on the next tick | Timestamp, action, order, resulting mode and fault message |

Grafana uses Flux to read 12 panels. Running is productive, stopped and complete are standby, and a jam is unscheduled downtime. The simulated spindle approaches 38 °C in operation and 22 °C otherwise, closing 12% of the difference per tick.

The desktop shows confirmed batches and failed writes. If a write fails, the line keeps operating and tries the next batch. Missed samples leave gaps. Export the order before running `python simulation.py --down` or `docker compose down`. The current queue and serial counter live in memory. Docker volumes retain measurements and generated credentials.

## Reproducible experiment

    python prod.py --seed 42 --target 5 --rate 0 --trace
    python prod.py --seed 42 --target 5 --rate 0.04 --trace

| Failure probability per check | Inspected | Accepted | Rejected | Ticks | Yield | Order OEE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 5 | 5 | 0 | 13 | 100% | 76.9% |
| 4% | 7 | 5 | 2 | 17 | 71.4% | 58.8% |

At 4%, discs D001 and D002 both have 0.10 mm runout, above the 0.08 mm limit. Each failure costs another lathe cycle. Interactive runs use fresh random samples. A failed reading is one quarter of the allowed range above its upper limit. A passing value is uniformly sampled within the limits and rounded to three decimal places.

Order OEE is a teaching approximation. Availability is running time divided by elapsed order time. Performance is two ideal ticks multiplied by inspections and divided by running time. Quality is accepted divided by inspected. The product of these three ratios gives OEE. Undefined ratios display zero.

[Watch the Python replay](docs/brake_disc_production_line.gif). To generate it locally, install the optional animation dependencies with `python -m pip install -r requirements.txt`, then run `python anim.py`. For a JSON snapshot of the last ten inspections, use `python -m src.line --seed 42`.

## Code and verification

- [simulation.py](simulation.py) launches the desktop and manages optional services. [hmi.py](hmi.py) implements the Tkinter controls.
- [src/line.py](src/line.py) owns the clock, work orders and state changes. [src/stations.py](src/stations.py) defines the disc, checks and final decision.
- [src/server.py](src/server.py) serves the local API. [src/db_logger.py](src/db_logger.py) records samples, inspections and operator actions. [src/setup_db.py](src/setup_db.py) provisions separate read and write tokens.
- [docker-compose.yml](docker-compose.yml) starts the services. [grafana/provisioning](grafana/provisioning/) contains the dashboard and data source.
- [docs/](docs/) contains the GitHub Pages website and an independent JavaScript demo. That demo stores no data after a refresh. The local browser panel uses the Python service.
- [prod.py](prod.py) prints the measurements and [anim.py](anim.py) renders the same run using Matplotlib and Pillow.

Run `python -m unittest discover -s tests -v` for the model tests and `python tests/desktop.py` in a graphical session for the controls. On a **fresh, idle test stack only**, `python tests/integration.py` operates a ten-disc order and verifies fault recovery, operator actions and all 12 Grafana queries. GitHub Actions runs the unit and integration checks in isolation.

The [course lesson](https://advancedprogrammingsrh.github.io/production-line.html) and [class example](https://github.com/AdvancedProgrammingSRH/BallPenProductionLine) informed the station model, queue and separate visualisation. ChatGPT assisted with design, code, tests, documentation and debugging.
