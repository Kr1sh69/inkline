# DiscLine | Operator tests

These captures follow one interactive ten-disc order. The seeded five-disc experiment in the main README is a separate run.

| Step | What to check |
| --- | --- |
| [1. Running](01-running.png) | Two accepted discs, two rejects and three in progress. The two CNC queue places are occupied. |
| [2. Stopped](02-rejection.png) | The rejected filter shows D001 and D005. Both blanks measured 7.3 kg against a 7.2 kg upper limit. |
| [3. Transfer jam](03-fault.png) | The fault blocks Start. The banner explains how to recover. |
| [4. Reset](04-reset.png) | The queue is empty. The discarded count rises from three to six. Both accepted discs and both rejected discs remain recorded. |
| [5. Failed database write](05-offline.png) | The isolated test client temporarily lost access to its write credential. The footer shows one failed write after 24 confirmed batches. |
| [6. Recovery](06-recovered.png) | The next successful write raises the confirmed count to 25. The previous failure remains visible. |

The [browser panel](../docs/operator.png) and [Grafana dashboard](../docs/dashboard.png) show an earlier monitored order. The dashboard reads machine state, counts, yield, spindle temperature, the queue, OEE and four inspection readings from InfluxDB.

## Repeat the checks

1. Run `python simulation.py --monitor`, select ten good discs and press **Start**.
2. Inject a defect. Wait for a rejection and select its row to inspect the reason.
3. Press **Stop** and check that work stays in place. Resume, trigger a **Transfer jam**, then press **Reset**. Compare the completed totals and the discarded count.
4. To test connectivity on a disposable local stack, stop only InfluxDB with `docker compose stop influxdb`. After the offline indicator appears, use `docker compose start influxdb`. Confirm that successful batches resume and the failure count stays visible.
5. Export the order and stop the stack with `python simulation.py --down`.

Interactive readings and counts vary with timing. A failed write does not replay automatically.
