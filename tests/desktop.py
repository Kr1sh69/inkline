"""Optional Tkinter smoke test. Run in a desktop session from the project root."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hmi import Desktop, tk
from src.line import Line


def check(root):
    panel = Desktop(root)
    panel.line = Line(seed=42, defect_rate=0)
    root.update_idletasks()

    def press(action):
        button = panel.buttons[action]
        assert button.instate(["!disabled"]), action
        button.invoke()
        root.update_idletasks()

    def advance(count):
        for _ in range(count):
            panel.line.tick()
            panel.refresh()
        root.update_idletasks()

    press("start")
    press("reject")
    advance(5)
    assert panel.state["bad"] == 1
    assert "Blank mass" in panel.detail.cget("text")
    press("stop")
    press("start")
    press("jam")
    assert panel.buttons["start"].instate(["disabled"])
    assert "Transfer jam" in panel.notice.cget("text")
    press("reset")
    assert panel.state["bad"] == 1 and not panel.state["wip"]
    press("start")
    advance(20)
    assert panel.state["mode"] == "Complete" and panel.state["good"] == 5
    panel.filter.set("Rejected")
    panel.inspections()
    assert len(panel.table.get_children()) == 1
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "order.json"
        with patch("hmi.filedialog.asksaveasfilename", return_value=str(path)):
            panel.save.invoke()
        assert len(json.loads(path.read_text(encoding="utf-8"))["history"]) == 6
    panel.target.set("10")
    press("new")
    assert panel.state["target"] == 10 and panel.state["last_reject"] is None
    print("Desktop controls, recovery, filter, export and new order passed")


if __name__ == "__main__":
    window = tk.Tk()
    try:
        check(window)
    finally:
        window.destroy()
