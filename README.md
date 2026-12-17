# Inkline | Four-station marker simulation

One marker visits the barrel, reservoir, felt tip and cap stations. Each completed part is counted once. All dimensions, limits, temperatures and failure probabilities are simulation assumptions.

## Run on Windows

Extract the entire ZIP into a writable folder. Start Docker Desktop in Linux container mode. Double-click Start.cmd. Allow the initial image downloads. The browser opens the controls at http://localhost:8000 and Grafana at http://localhost:3000. No Python packages, VS Code extensions, cloud keys or manual dashboard imports are required. Stop.cmd shuts down the stack and keeps the InfluxDB volume.

On macOS/Linux, or in a terminal in this folder, use:

    docker compose up --build -d
    docker compose ps
    docker compose logs --tail 50
    docker compose down

Open the same two URLs. If ports 8000 or 3000 are occupied, close the conflicting local service. A fresh database can take several seconds to connect. Grafana refreshes every five seconds. The panels display the latest session counts over the selected time window. A process restart resets the in-memory counters. InfluxDB history survives normal shutdown. Missing samples during outages are not replayed.

## Two-minute demonstration

1. Start the line. In normal operation a marker completes every four ticks. Check the log and observe station changes on Grafana.
2. Select Inject defect while running. The next measurement exceeds the upper bound. After assembly inspect its reason and the rejected count. Production continues.
3. Press Stop. Check that the part stays in place. Start resumes that part.
4. Simulate jam. The fault latches and Start is blocked. Reset discards only the unfinished part and clears the jam. Start again.
5. Check temperature, accepted and rejected totals, machine state and station in Grafana. A brief fault may pass between refreshes.

## Alternative runs

Open docs/index.html directly for the browser-only version. It runs its own JavaScript simulation. The two illustrations are captures of the actual local services. The hosted version includes a source archive. For a Python-only run use python server.py with Python 3.10+ and visit http://localhost:8000. Without InfluxDB the HMI says Offline and keeps running. Use Compose for the graded database and dashboard.

## Verification

    python -m unittest discover -s tests -v
    docker compose config -q
    python tests/integration.py

The last command requires a fresh running stack and changes its state. It injects a defect, stops the line and reads the count through Grafana. The workflow in .github/workflows/test.yml repeats these checks on push and pull request. CI requires GitHub Actions to be enabled.

## Private GitHub setup

Only the full project ZIP includes Git history. The website download contains a complete working source snapshot without Git history. With Git and GitHub CLI installed, run Private-GitHub.cmd once from that extracted copy. Authenticate in your browser with the intended account. It checks the account and creates a new private repository. It will not replace an existing remote. If the repository already exists, inspect its contents before connecting it. Never commit your report, credentials or student ID. GitHub Pages can serve the docs/ folder of the main branch. Only source and demo assets belong in the repository. GitHub Pages runs the browser demo; run the local stack for Python, InfluxDB and Grafana.

## Architecture and limits

line.py holds the state machine. server.py serializes edits under a lock, serves only web/ and writes to the InfluxDB v1 API. monitoring/ provisions Grafana. Keep the ports on loopback. This is a local classroom demonstration using a legacy database API, without production authentication, redundancy or safety controls. Do not connect it to hardware. The real HMI and the standalone demo are separate sessions.

AI assistance was used to generate and test this project. The private report contains the disclosure and selected outputs.
