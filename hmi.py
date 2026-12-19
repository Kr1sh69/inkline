"""Desktop operator panel. Run independently or control the local Docker line."""
import argparse
import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from src.config import API
from src.line import Line

INK, GREEN, RED, PAPER = "#142c3d", "#006e60", "#ac301d", "#eef3f6"
ACTIONS = {"start": "Start", "stop": "Stop", "reject": "Inject defect",
           "jam": "Transfer jam", "reset": "Reset", "new": "New order"}


def api(action="state", target=None):
    """The server owns the clock in connected mode."""
    data = None if action in ("state", "order") else json.dumps({"target": target}).encode()
    request = Request(API + action, data=data,
                      headers={"Content-Type": "application/json", "X-DiscLine": "control"})
    try:
        with urlopen(request, timeout=1) as response:
            return json.load(response)
    except HTTPError as error:
        if error.code == 409:
            return json.load(error)
        raise


class Desktop:
    def __init__(self, root, connected=False):
        self.root = root
        self.line = None if connected else Line()
        self.state = {}
        root.title("DiscLine | Brake disc production")
        root.minsize(1000, 685)
        root.configure(background=PAPER)
        root.option_add("*Font", "TkDefaultFont 10")
        theme = ttk.Style(root)
        theme.theme_use("clam")
        theme.configure("TButton", font=("Helvetica", 10, "bold"), padding=(9, 7),
                        width=0, background="#ffffff", foreground=INK, borderwidth=1)
        theme.map("TButton", foreground=[("disabled", "#81929c")],
                  background=[("disabled", "#e7edf1"), ("active", "#c5e8e3")])
        theme.configure("Treeview", rowheight=23, background="white", fieldbackground="white",
                        foreground=INK, borderwidth=0)
        theme.configure("Treeview.Heading", foreground=INK, background="#dce6ec",
                        font=("Helvetica", 10, "bold"), padding=5, relief="flat")
        theme.map("Treeview", background=[("selected", "#d9eff0")],
                  foreground=[("selected", INK)])
        self.header = tk.Label(root, bg=INK, fg="white", anchor="w", padx=20, pady=14,
                               font=("Helvetica", 15, "bold"), text="DiscLine")
        self.header.pack(fill="x")
        self.banner = tk.Label(root, anchor="w", padx=20, pady=7,
                               font=("Helvetica", 11, "bold"), fg="white")
        self.banner.pack(fill="x")
        body = tk.Frame(root, bg=PAPER)
        body.pack(fill="both", expand=True, padx=18, pady=12)
        controls = tk.Frame(body, bg=PAPER)
        controls.pack(fill="x")
        tk.Label(controls, text="Target", bg=PAPER, fg=INK).pack(side="left")
        self.target = ttk.Combobox(controls, values=(5, 10, 25), width=5, state="readonly")
        self.target.set("5")
        self.target.pack(side="left", padx=(6, 14))
        self.buttons = {}
        for key, label in ACTIONS.items():
            button = ttk.Button(controls, text=label, command=lambda k=key: self.refresh(k))
            button.pack(side="left", padx=3)
            self.buttons[key] = button
        self.save = ttk.Button(controls, text="Export JSON", command=self.export)
        self.save.pack(side="right")
        self.notice = tk.Label(body, anchor="w", bg=PAPER, fg=INK, pady=9, wraplength=950)
        self.notice.pack(fill="x")
        grid = tk.Frame(body, bg=PAPER)
        grid.pack(fill="x")
        self.cards = []
        for i in range(4):
            grid.columnconfigure(i, weight=1, uniform="station")
            card = tk.Label(grid, anchor="w", justify="left", bg="white", fg=INK,
                            font=("Helvetica", 11), padx=11, pady=12)
            card.grid(row=0, column=i, sticky="ew", padx=(0, 5))
            self.cards.append(card)
        self.totals = tk.Label(body, anchor="w", font=("Helvetica", 12, "bold"),
                               bg=PAPER, fg=INK, pady=10)
        self.totals.pack(fill="x")
        row = tk.Frame(body, bg=PAPER)
        row.pack(fill="x", pady=(1, 6))
        tk.Label(row, text="Last 10 inspections   /   Select a disc for details",
                 bg=PAPER, fg=INK).pack(side="left")
        self.filter = ttk.Combobox(row, state="readonly", width=11,
                                   values=("All", "Accepted", "Rejected"))
        self.filter.current(0)
        self.filter.bind("<<ComboboxSelected>>", lambda _: self.inspections())
        self.filter.pack(side="right")
        columns = ["Disc", "Mass (kg)", "Diameter (mm)", "Thickness (mm)", "Runout (mm)", "Result"]
        self.table = ttk.Treeview(body, columns=columns, show="headings", height=10,
                                  selectmode="browse")
        for column in columns:
            self.table.heading(column, text=column)
            self.table.column(column, width=128, anchor="center")
        self.table.tag_configure("Rejected", foreground=RED)
        self.table.tag_configure("Accepted", foreground=GREEN)
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", lambda _: self.show_detail())
        self.detail = tk.Label(body, bg=PAPER, anchor="w", justify="left",
                               height=3, wraplength=910, fg=INK)
        self.detail.pack(fill="x")
        self.database = tk.Label(root, anchor="w", bg=INK, fg="white", padx=20, pady=9)
        self.database.pack(side="bottom", fill="x")
        self.refresh()
        self.root.after(1000, self.clock)

    def clock(self):
        if self.line:
            self.line.tick()
        self.refresh()
        self.root.after(1000, self.clock)

    def refresh(self, action="state"):
        try:
            target = int(self.target.get()) if action in ("start", "new") else None
            if self.line:
                if action != "state":
                    self.line.command(action, target)
                state = self.line.snapshot()
            else:
                state = api(action, target)
        except (OSError, ValueError) as error:
            self.banner.config(text="Server unavailable   /   Last known readings", bg=RED)
            self.database.config(text="Telemetry unavailable")
            self.notice.config(fg=RED, text=f"Check the local Docker services. Retrying.  {error}")
            for button in [*self.buttons.values(), self.save]:
                button.config(state="disabled")
            return
        previous = self.state
        self.state = state
        mode = state["mode"]
        running, done = mode == "Running", mode == "Complete"
        enabled = {"start": mode == "Stopped", "stop": running, "jam": running,
                   "reject": running and not state["force"], "reset": not done, "new": done}
        for key, button in self.buttons.items():
            button.config(state="normal" if enabled[key] else "disabled")
        self.save.config(state="normal")
        editable = not state["started"] or done
        self.target.config(state="readonly" if editable else "disabled")
        if not editable or previous.get("order") != state["order"]:
            self.target.set(str(state["target"]))
        self.header.config(text=f"DiscLine     /     Brake disc production       •       Order {state['order']:03}")
        color = {"Running": GREEN, "Stopped": "#785314", "Complete": GREEN, "Fault": RED}
        self.banner.config(bg=color[mode], text=f"{mode.upper()}      /      {state['e10']}")
        if self.line:
            self.database.config(text="Standalone Python simulation     /     No database writes", bg=INK)
        else:
            db = state["db"]
            self.database.config(
                text=f"InfluxDB   {db}      |      Confirmed batches   {state['writes']}"
                     f"      |      Failed writes   {state['failed_writes']}"
                     f"      |      Discarded on reset   {len(state['cancelled'])}",
                bg=RED if db == "Offline" else INK)
        alerts = [state.get("error"), state["fault"]]
        if done:
            alerts.append("Target reached. Export this order before starting the next one.")
        if state["alarm"]:
            alerts.append("Quality warning. At least three recent rejects.")
        if state["force"]:
            alerts.append("Next measurement will fail.")
        queue = "   ".join(f"D{i:03}" for i in state["queue"]) or "empty"
        info = (f"CNC queue   {queue}      |      In process   {state['wip']}      |      "
                f"Spindle   {state['temp']:.1f} °C      |      Jam time   {state['downtime']} s")
        message = "   ".join(filter(None, alerts))
        warning = state.get("error") or state["fault"] or state["alarm"]
        self.notice.config(text=message or info, fg=RED if warning else INK)
        for i, card in enumerate(self.cards):
            station, part = state["stations"][i], state["activity"][i]
            reading = "—"
            if part:
                value = part["value"]
                result = "turning" if value is None else f"{value:.3f} {station['unit']}"
                reading = f"D{part['id']:03}    {result}"
            card.config(fg=RED if part and part["failed"] else INK,
                        text=f"{i+1:02}   {station['station']}\n{reading}\n"
                             f"{station['low']:g}–{station['high']:g} {station['unit']}\n"
                             f"{station['processed']} checks    {station['failures']} failed")
        self.totals.config(text=f"Accepted   {state['good']} / {state['target']}       "
                           f"Rejected   {state['bad']}       Yield   {state['quality']:.1f}%       "
                           f"OEE   {state['oee']:.1f}%       Time   {state['elapsed']} s")
        if previous.get("history") != state["history"]:
            self.inspections()

    def inspections(self):
        self.table.delete(*self.table.get_children())
        for part in self.state.get("history", []):
            result = part["result"]
            if self.filter.get() in ("All", result):
                values = [f"D{part['id']:03}", *(f"{v:.3f}" for v in part["values"]), result]
                self.table.insert("", "end", iid=str(part["id"]), values=values, tags=(result,))
        rows = self.table.get_children()
        if rows:
            self.table.selection_set(rows[0])
        self.show_detail()

    def show_detail(self):
        selected = self.table.selection()
        for part in self.state.get("history", []):
            if str(part["id"]) in selected:
                reason = part["reason"] or "All four measurements within limits."
                last = self.state.get("last_reject")
                if not part["reason"] and last:
                    reason += f"\nLast rejection    D{last['id']:03}    {last['reason']}"
                self.detail.config(text=f"D{part['id']:03}   {reason}", fg=RED if part["reason"] else INK)
                return
        self.detail.config(text="No matching inspections.", fg=INK)

    def export(self):
        name = filedialog.asksaveasfilename(defaultextension=".json", initialfile="discline.json",
                                            filetypes=[("JSON", "*.json")])
        if name:
            try:
                data = dict(self.line.snapshot(), history=self.line.history) if self.line else api("order")
                Path(name).write_text(json.dumps(data, indent=2), encoding="utf-8")
            except (OSError, ValueError) as error:
                self.detail.config(text=f"Export failed. {error}", fg=RED)


def launch(connected=False):
    window = tk.Tk()
    Desktop(window, connected)
    window.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--connect", action="store_true", help="use the service on localhost:8000")
    args = parser.parse_args()
    launch(connected=args.connect)
