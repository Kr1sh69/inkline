"""Run a brake disc order and print the measurements behind every decision."""
import argparse
from dataclasses import dataclass

from src.line import Line, Mode


@dataclass
class Frame:
    state: dict
    positions: dict[int, str]
    finished: dict | None


def run_frames(line, max_ticks=10000):
    """Advance the real model once per frame. Never sample values in the renderer."""
    line.command("start")
    yield Frame(line.snapshot(), {}, None)
    for _ in range(max_ticks):
        before = len(line.history)
        line.tick()
        state = line.snapshot()
        finished = line.history[-1] if len(line.history) > before else None
        positions = {}
        for index, disc in enumerate(line.queue):
            positions[disc.serial] = f"buffer{index}"
        for index, activity in enumerate(state["activity"]):
            if activity:
                positions[activity["id"]] = ("cast", "turn", "grind", "inspect")[index]
        yield Frame(state, positions, finished)
        if line.mode == Mode.COMPLETE:
            return
    raise TimeoutError("Target not met within the tick budget.")


def report(line):
    """Summarise all inspections, including those outside the HMI's recent list."""
    state = line.snapshot()
    rows = [f"Order {line.order:03} | target {line.target} accepted discs",
            "Serial  Mass/kg  Diameter/mm  Thickness/mm  Runout/mm  Result"]
    for part in line.history:
        mass, diameter, thickness, runout = part["values"]
        rows.append(f"D{part['id']:03}    {mass:7.3f}  {diameter:11.3f}  "
                    f"{thickness:12.3f}  {runout:9.3f}  {part['result']}")
        if part["reason"]:
            rows.append("        " + part["reason"])
    rows.append("")
    for s in line.stations:
        rows.append(f"{s.limit.station:<17} {s.processed:4} measured  "
                    f"{s.failures:4} outside limits")
    rows.append(f"Accepted {line.good} | Rejected {line.bad} | Ticks {line.elapsed} "
                f"| Yield {state['quality']:.1f}% | OEE {state['oee']:.1f}%")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--rate", type=float, default=0.04, help="failure probability per check")
    parser.add_argument("--max-ticks", type=int, default=10000)
    parser.add_argument("--trace", action="store_true", help="show work in progress each tick")
    args = parser.parse_args()
    try:
        line = Line(args.seed, args.target, args.rate)
        for frame in run_frames(line, args.max_ticks):
            if args.trace:
                parts = "  ".join(f"D{i:03} {stage}" for i, stage in frame.positions.items())
                print(f"{frame.state['elapsed']:3} s   {parts}")
        print(report(line))
    except (ValueError, TimeoutError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
