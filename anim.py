"""Render a repeatable brake disc order using Matplotlib and the Python model."""
from math import cos, sin, tau
from pathlib import Path

from src.line import Line
from prod import run_frames

# X coordinates on the conveyor. The two queue slots fill from the right.
STOPS = {"cast": 68, "buffer1": 154, "buffer0": 210, "turn": 308,
         "grind": 458, "inspect": 604}
INK = "#162735"
MUTED = "#536b7d"
GREEN = "#007469"
RED = "#b83420"
PAPER = "#f4f7f9"
STEPS = 6


def make_animation(output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter
    from matplotlib.patches import Circle, Rectangle

    frames = list(run_frames(Line(seed=42, target=5, defect_rate=0.04)))
    fig = plt.figure(figsize=(8.4, 3.7), dpi=100, facecolor=PAPER)
    ax = fig.add_axes((0, 0, 1, 1))

    def text(x, y, value, size=10, color=INK, align="center", bold=False):
        ax.text(x, y, value, fontsize=size, ha=align, va="center", color=color,
                weight="bold" if bold else "normal", family="DejaVu Sans", zorder=8)

    def disc(x, y, serial, angle, edge):
        for radius, color in [(20, edge), (18, "#c0d0da"), (14, "#ecf2f6"),
                              (12, "#90a8ba"), (6, INK)]:
            ax.add_patch(Circle((x, y), radius, color=color, linewidth=0, zorder=4))
        for hole in range(5):
            phi = angle + hole * tau / 5
            cx, cy = x + 9 * cos(phi), y + 9 * sin(phi)
            ax.add_patch(Circle((cx, cy), 1.65, color=INK, linewidth=0, zorder=5))
        text(x, y + 33, f"D{serial:03}", 9, edge, bold=True)

    def draw(index):
        ax.clear()
        ax.set(xlim=(0, 840), ylim=(370, 0))
        ax.axis("off")
        # Freeze the last readings while the final disc enters the accepted tray.
        step, substep = divmod(index, STEPS)
        previous = frames[min(step, len(frames) - 1)]
        current = frames[min(step + 1, len(frames) - 1)]
        state = previous.state
        t = min(1.0, substep / (STEPS - 2))
        t = t * t * (3 - 2 * t)
        leaving = step >= len(frames) - 1
        if step >= len(frames):
            t = 1.0
        ax.add_patch(Rectangle((0, 0), 840, 56, color=INK))
        text(22, 28, "DiscLine   /   Brake disc production", 14, "white", "left", True)
        text(814, 28, f"{state['mode']}     {state['elapsed']:02} s", 12,
             "#8df5dc", "right", True)
        for label, x in [("Casting", 68), ("CNC queue", 182), ("Turning", 308),
                         ("Grinding", 458), ("Inspection", 604)]:
            text(x, 92, label, 11, bold=True)
        for x in (68, 308, 458, 604):
            ax.add_patch(Rectangle((x - 55, 116), 110, 108, color="#e2eaf0"))
        ax.plot([0, 604], [163, 163], color="#adbfcb", linewidth=5)
        for y, label, color in [(116, "PASS", GREEN), (202, "REJECT", RED)]:
            ax.plot([604, 690, 741], [163, y, y], color=color, linewidth=3)
            text(774, y, label, 10, color, "left", True)
        for i in range(2):
            fill = "#cc8209" if len(state["queue"]) == 2 else GREEN
            ax.add_patch(Rectangle((144 + 40*i, 110), 36, 7,
                                   color=fill if i < len(state["queue"]) else "#ccd8df"))
        for serial, source in previous.positions.items():
            x, y = STOPS[source], 163
            edge = INK
            if source == "inspect":
                accepted = previous.finished["result"] == "Accepted"
                edge = GREEN if accepted else RED
                x += (734 - x) * t
                y += (-47 if accepted else 39) * min(1, t * 1.45)
            elif not leaving:
                x += (STOPS[current.positions[serial]] - x) * t
            disc(x, y, serial, (x + index) / 20, edge)
        text(24, 262, f"Accepted   {state['good']} / {state['target']}", 12, GREEN, "left", True)
        text(220, 262, f"Rejected   {state['bad']}", 12, RED, "left", True)
        text(408, 262, f"Yield   {state['quality']:.1f}%", 12, INK, "left", True)
        text(614, 262, f"Order OEE   {state['oee']:.1f}%", 12, INK, "left", True)
        ax.add_patch(Rectangle((20, 294), 800, 57, color="#ffffff"))
        if state["history"]:
            item = state["history"][0]
            detail = item["reason"] or "All four measurements within limits"
            text(34, 322, f"D{item['id']:03}   {item['result']}     {detail}", 10,
                 RED if item["reason"] else GREEN, "left", True)
        else:
            text(34, 322, "Order 001    /    Waiting for the first inspection", 10, MUTED, "left")

    animation = FuncAnimation(fig, draw, frames=len(frames) * STEPS + 6,
                              repeat=False, cache_frame_data=False)
    animation.save(str(output), writer=PillowWriter(fps=8))
    plt.close(fig)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("brake_disc_production_line.gif"))
    args = parser.parse_args()
    make_animation(args.output)
    print(f"Saved {args.output}")
