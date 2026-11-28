# Toggle Wars: AI Autocomplete vs. Slash-Command UI

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/framework-Flask-lightgrey.svg)](https://flask.palletsprojects.com/)
[![Flagsmith](https://img.shields.io/badge/feature_flags-Flagsmith-green.svg)](https://flagsmith.com/)
[![Tests: 33 Passed](https://img.shields.io/badge/tests-33%20passed-brightgreen.svg)](tests/)

> An experiment comparing automatic Ghost Text suggestions with an explicitly invoked AI Slash Menu to understand which interaction leads to higher first successful AI acceptance.

---

## Demo Video

[![Watch the Toggle Wars Demo Video](https://img.youtube.com/vi/0Ps4kcz-_Rw/maxresdefault.jpg)](https://youtu.be/0Ps4kcz-_Rw)

> 📺 **Watch the Technical Walkthrough on YouTube:** [https://youtu.be/0Ps4kcz-_Rw](https://youtu.be/0Ps4kcz-_Rw)  
> *A 3-minute technical demonstration showcasing Variant A (proactive Ghost Text) and Variant B (on-demand `/ai` Slash Menu), dynamic Flagsmith multivariate assignment with identity generation, live conversion tracking (`first_ai_used`), and authentic cloud dashboard telemetry.*

---

## At a Glance

![Toggle Wars — Editor Workspace with AI Inline Suggestion](screenshots/redesign/01_ghost_text_suggestion.png)

| Item | Value |
|---|---|
| **Hypothesis** | Ghost Text increases first successful AI use |
| **Feature flag** | `ai_ui_variant` |
| **Variants** | `ghost_text` vs `slash_menu` |
| **Traffic allocation** | 50/50 |
| **Enrolled identities** | 117 at the latest captured snapshot *(28 Nov 2026, 12:34 UTC)* |
| **Primary metric** | `first_ai_used` |
| **Status** | Running — collecting data |
| **Winner** | No winner was established |

> **Snapshot Notice:** Enrolled identities (117) and occurrence rates (1.8% Control / 1.7% slash_menu) reflect a point-in-time capture recorded directly from the live Flagsmith dashboard on 28 Nov 2026 at 12:34 UTC. These are historical snapshot values and will evolve as data collection continues.

---

## Table of Contents

- [Demo Video](#demo-video)
- [Quick Start](#quick-start)
- [What This Project Demonstrates](#what-this-project-demonstrates)
- [At a Glance](#at-a-glance)
- [Experiment Design and Variants](#experiment-design-and-variants)
- [How We Use Flagsmith](#how-we-use-flagsmith)
- [Live Experiment Evidence](#live-experiment-evidence)
- [100% Rollout Mechanism Verification](#100-rollout-mechanism-verification)
- [Interactive Demo](#interactive-demo)
- [Reproduce the Simulation](#reproduce-the-simulation)
- [Automated Testing](#automated-testing)
- [Detailed Local Setup](#detailed-local-setup)
- [Repository Structure](#repository-structure)
- [Known Limitations](#known-limitations)
- [Next Steps](#next-steps)

---

## Quick Start

Launch Toggle Wars locally in under 2 minutes:

```powershell
# 1. Clone repository & enter workspace
git clone https://github.com/hameem-codes/toggle-wars.git
cd toggle-wars

# 2. Create and activate a Python 3.11+ virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1    # macOS/Linux: source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure Flagsmith server-side environment key
Copy-Item .env.example .env    # macOS/Linux: cp .env.example .env
# Edit .env and paste your Server-side Key:
# FLAGSMITH_SERVER_KEY=ser.your_flagsmith_server_key_here

# 5. Start the local server
python app.py
```

Open **`http://127.0.0.1:5000/`** in your browser.

> For Playwright E2E browser test setup and detailed Windows environment configuration, see the [Detailed Local Setup](#detailed-local-setup) section.

---

## What This Project Demonstrates

Toggle Wars was engineered for the **Flagsmith Experimentation Hackathon (Track 01: Test Something Real)** to demonstrate production-grade feature experimentation practices:

1. **Feature-Flag-Driven Experimentation:** Remote multivariate flag decisioning via Flagsmith's server-side SDK (`flagsmith==6.7.0`) with zero hardcoded client-side mocks or local toggle flags.
2. **A/B Experiment Design:** Proactive Ghost Text (Control) versus an on-demand `/ai` Slash Menu (Treatment) tested under identical, deterministic programming challenges.
3. **Exposure and Conversion Event Instrumentation:** Real session exposure logging at variant assignment and strict first-acceptance conversion tracking (`first_ai_used`) with client and server-side deduplication.
4. **Reproducible Synthetic Simulation:** A mathematically validated synthetic simulation engine ([`simulate.py`](simulate.py)) that models variance and proves telemetry pipeline integrity with fixed random seeds.
5. **Automated API and Browser Testing:** A robust 33-test suite ([`tests/`](tests/)) spanning Flask API endpoints, simulation math, and headless Playwright Chromium user workflows.
6. **Honest Separation of Synthetic and Live Evidence:** Strict boundaries ensuring synthetic simulation data is never mixed with authentic live enrolled identities.

---

## Experiment Design and Variants

Both variants provide capability parity across identical deterministic programming tasks (`calculate_discount`, `calculate_total`, `filter_even_numbers`, `find_max`, `greet_user`).

| Attribute | Variant A: Ghost Text (Control) | Variant B: Slash Menu (Treatment) |
| :--- | :--- | :--- |
| **Interaction Model** | Proactive / Automatic | Explicit / On-Demand |
| **Trigger Action** | Typing supported function signature | Explicitly typing `/ai` |
| **Visual Presentation** | Inline low-opacity ghost completion | Dark floating command palette |
| **Acceptance Key** | <kbd>Tab</kbd> or click **Accept Suggestion** | <kbd>Enter</kbd> or click command |
| **Dismissal Key** | <kbd>Esc</kbd> or continue typing | <kbd>Esc</kbd> or delete `/ai` |
| **Conversion Event** | Dispatches `first_ai_used` on acceptance | Dispatches `first_ai_used` on execution |

### Event Lifecycle & Primary Metric

The primary conversion metric is **`first_ai_used`** (First Successful AI Acceptance Rate).

```
[User Session Created]
         │
         ▼
[GET /api/variant?uid=...] ─────────► [Flagsmith: Variant Assigned & Exposure Logged]
         │
         ▼
[Editor Renders Assigned Variant]
         │
   ┌─────┴───────────────────────────────────┐
   │                                         │
[Variant A: Ghost Text]            [Variant B: Slash Menu]
   │                                         │
   ├─ Typing / Viewing: 0 events             ├─ Typing / Viewing: 0 events
   ├─ Dismissing (Esc): 0 events             ├─ Opening / Closing Menu: 0 events
   └─ Pressing Tab: [Accepts]                └─ Pressing Enter: [Accepts]
         │                                         │
         └─────────────────┬───────────────────────┘
                           │
                           ▼
                 [POST /api/event]
              {uid, "first_ai_used"}
                           │
                           ▼
               [Server Deduplication]
             (Checks in-memory set)
                           │
                           ▼
          [Flagsmith: track_event('first_ai_used')]
```

- **Strict Event Boundary:** Non-committal activity (typing code, viewing suggestions, opening/closing the `/ai` palette, pressing <kbd>Esc</kbd>) is strictly filtered out. Only explicit acceptance emits `first_ai_used`.
- **Deduplication:** The browser guards conversion dispatches via `localStorage`, and the Flask backend enforces thread-safe in-memory deduplication before forwarding to Flagsmith.

<details>
<summary><strong>Full Experiment Specification (PRD Details)</strong></summary>

### Research Question & Hypothesis
- **Core Question:** Should code-assistance AI be proactive (auto-suggesting inline code) or on-demand (summoned explicitly via a command palette)?
- **Hypothesis:** Developers using automatic ghost text will exhibit a higher first successful AI acceptance rate than developers using an explicit `/ai` slash menu, because automatic suggestions minimize discovery friction.

### Supported Deterministic Tasks
1. `calculate_discount(price, discount_tier)`: Multi-tier conditional discount calculation.
2. `calculate_total(items, tax_rate)`: Sum calculation with tax multiplier.
3. `filter_even_numbers(numbers)`: List comprehension filtering.
4. `find_max(numbers)`: Peak value discovery.
5. `greet_user(name, title)`: Formatted string greeting.

### Pre-Registered Decision Rule
Before adopting a permanent variant, two conditions must be satisfied in Flagsmith:
1. Flagsmith reports at least **95% Bayesian probability of beating control**.
2. The observed conversion lift is **positive** (`lift > 0`).

*If these conditions are not met, the experiment is concluded as inconclusive.*

### Executing 100% Rollout via Flagsmith
When a variant meets the decision criteria:
1. Navigate to Flagsmith Dashboard → `ai_ui_variant`.
2. Update the distribution to allocate **100%** to the winning variant.
3. The running application immediately delivers the winner to fresh sessions with **zero code modifications and zero redeployment**.
</details>

---

## How We Use Flagsmith

Flagsmith is the central decision and telemetry engine of Toggle Wars. Every session assignment, exposure event, and conversion metric is resolved through Flagsmith's Edge API.

```mermaid
flowchart LR
    Client["Browser Frontend<br/>(Anonymous UUID)"] -->|"1. GET /api/variant?uid=..."| Flask["Flask Backend<br/>(app.py)"]
    Flask -->|"2. get_experiment_flag()<br/>Resolve variant & record exposure"| Flagsmith["Flagsmith Server SDK<br/>(ai_ui_variant flag)"]
    Client -->|"3. POST /api/event<br/>{uid, first_ai_used}"| Flask
    Flask -->|"4. track_event('first_ai_used')<br/>Forward conversion"| Flagsmith
```

### Experiment Configuration Summary

| Property | Value in Flagsmith | Role in Experiment |
| :--- | :--- | :--- |
| **Feature Flag** | `ai_ui_variant` | Controls variant delivery and assignment |
| **Control Variant** | `ghost_text` | Serves Variant A: proactive inline suggestion |
| **Treatment Variant** | `slash_menu` | Serves Variant B: explicit `/ai` command palette |
| **Traffic Allocation** | `50% / 50%` | Configured split between control and treatment |
| **Experiment Name** | `Toggle Wars — AI Discovery` | Multivariate experiment container |
| **Experiment ID** | `1494` | Identifier in Flagsmith dashboard |
| **Targeting Rule** | `PERCENTAGE_SPLIT = 100.0` | 100% of incoming identities enrolled |
| **Primary Metric** | `first_ai_used` | Counts first genuine AI completion acceptance |
| **Integration Layer** | Flagsmith Python SDK `v6.7.0` | Server-side resolution in Flask ([`app.py`](app.py)) |

### Why This Is a Real Flagsmith Experiment

- **Remote Decisioning:** Variant assignments are determined remotely by Flagsmith using the user's persistent identifier (`uid`), ensuring reproducible identity assignment across browser reloads.
- **Server-Side Key Isolation:** The Flagsmith Server Environment Key is stored exclusively in backend environment variables (`.env`) and is never leaked to the client.
- **Decoupled 100% Rollout:** When an experiment concludes, the winning variant can be rolled out to 100% of users in the Flagsmith dashboard instantly with **zero code modifications and zero redeployment**.
- **Native Telemetry:** Both exposure events and conversion events (`first_ai_used`) flow directly into Flagsmith's experiment analytics pipeline.

---

## Live Experiment Evidence

Authentic experiment telemetry captured directly from the running Flagsmith dashboard for Experiment `Toggle Wars — AI Discovery` (ID: 1494). The experiment currently has **117 users enrolled**, partitioned evenly across the 50/50 allocation into **57 Control (49%)** and **60 slash_menu (51%)**.

> **Data Collection Status:**  
> The experiment is **actively collecting data**. Occurrence rates currently stand at **1.8% for Control** and **1.7% for slash_menu**. Because the cohort is still gathering traffic, **no winner was established**, and neither variant is claimed to have achieved statistical significance or superiority.

### 1. Experiment Overview
![Flagsmith Experiment Overview](screenshots/flagsmith/01_experiment_overview.png)
*Flagsmith dashboard showing the active `Toggle Wars — AI Discovery` experiment configured with feature flag `ai_ui_variant`, primary metric `First Successful AI Acceptance` (`first_ai_used`), and a 50/50 rollout allocation across Control and `slash_menu`.*

### 2. Results Summary
![Flagsmith Results Summary](screenshots/flagsmith/02_results_summary.png)
*Experiment results summary card confirming **117 users enrolled**. The banner indicates data collection is in progress (`The experiment is still gathering data. Results will appear once there is enough traffic for statistically meaningful analysis`), with winning variation and lift metrics appropriately withheld pending statistical power.*

### 3. Variant Analysis
![Flagsmith Variant Analysis](screenshots/flagsmith/03_variant_analysis.png)
*Detailed primary metric breakdown: **57 enrolled users / exposures (1.8% occurrence rate)** recorded for Control, and **60 enrolled users / exposures (1.7% occurrence rate)** recorded for `slash_menu`. (Note: 57 and 60 represent total enrolled users / exposures, not conversion counts.) Both variants are actively accumulating exposures while Delta and Credible Intervals continue to evaluate live.*

### 4. Conversions Over Time
![Flagsmith Conversions Over Time](screenshots/flagsmith/04_conversions_over_time.png)
*Time-series telemetry tracking first successful AI acceptance events for both Control and `slash_menu` cohorts across the experiment timeline.*

### 5. Enrollment Over Time
![Flagsmith Enrollment Over Time](screenshots/flagsmith/05_enrollment_over_time.png)
*Cumulative enrollment curve tracking identity onboarding across both variants over time. The observed enrollment of **57 Control (49%)** and **60 slash_menu (51%)** is close to the configured 50/50 allocation.*

---

## 100% Rollout Mechanism Verification

> [!IMPORTANT]
> **Production Experiment Protection Notice:**  
> The live Flagsmith experiment (`Toggle Wars — AI Discovery`, ID: 1494) is **inconclusive and actively gathering data**. To maintain experimental integrity:
> - **The live experiment remains at 50/50 because the result is inconclusive.**
> - **No winner was established.**
> - **The 100% rollout mechanism was demonstrated in an isolated test configuration.**
> - **The demonstration is not a production rollout and does not establish a winner.**
> - **In dry-run mode, simulate.py does not dispatch synthetic events to Flagsmith.**

To safely prove the architectural capability of instant 100% rollout without altering live production data, the rollout mechanism was demonstrated and verified in an **isolated test environment**.

### Verification Workflow

1. **Test Configuration (100% Allocation):**  
   The test environment configured the multivariate flag to return a 100% allocation for a single variant (tested across both `ghost_text` and `slash_menu`).
2. **Deterministic Delivery:**  
   The application immediately served the 100% assigned variant upon session creation.
3. **Identity Reset & Re-Verification (`New User`):**  
   Clicking the **New User** button generated a fresh client UUID (`localStorage`), cleared conversion states, and requested a new variant assignment from the backend. The fresh identity received the configured 100% variant immediately, confirming seamless rollout without code modification or application redeployment.

### Isolated Test Evidence Files
- **Initial 100% Rollout Assignment:** [`screenshots/rollout_test/01_100_percent_rollout_initial.png`](screenshots/rollout_test/01_100_percent_rollout_initial.png)
- **New User Fresh Identity 100% Assignment:** [`screenshots/rollout_test/02_100_percent_rollout_new_user.png`](screenshots/rollout_test/02_100_percent_rollout_new_user.png)
- **Alternative 100% Slash Menu Rollout:** [`screenshots/rollout_test/03_100_percent_slash_menu_rollout.png`](screenshots/rollout_test/03_100_percent_slash_menu_rollout.png)

### Test Environment Visual Evidence

| 1. Initial Identity (100% Rollout) | 2. New Identity via "New User" Button |
| :---: | :---: |
| [![100% Rollout Initial](screenshots/rollout_test/01_100_percent_rollout_initial.png)](screenshots/rollout_test/01_100_percent_rollout_initial.png) | [![100% Rollout New User](screenshots/rollout_test/02_100_percent_rollout_new_user.png)](screenshots/rollout_test/02_100_percent_rollout_new_user.png) |
| *Isolated test environment: Initial identity (`0ea516c3...`) receives 100% allocated `ghost_text` variant.* | *Clicking "New User" generates fresh UUID (`4f55b969...`) and receives the identical 100% variant immediately.* |

| 3. Alternative Variant 100% Rollout Test (`slash_menu`) |
| :---: |
| [![100% Slash Menu Rollout](screenshots/rollout_test/03_100_percent_slash_menu_rollout.png)](screenshots/rollout_test/03_100_percent_slash_menu_rollout.png) |
| *Test environment configured for 100% `slash_menu`: Immediate assignment without backend restart.* |

*Explore all test rollout evidence in [`screenshots/rollout_test/`](screenshots/rollout_test/).*



## Interactive Demo

### Hackathon Video Walkthrough

A complete 3-minute technical demonstration walk-through is available on YouTube and included directly in the repository:

- **YouTube Video:** [https://youtu.be/0Ps4kcz-_Rw](https://youtu.be/0Ps4kcz-_Rw)
- **Local File Location:** [`screenshots/demo/toggle_wars_hackathon_demo.webm`](screenshots/demo/toggle_wars_hackathon_demo.webm)
- **Format:** HD Video (YouTube) / WebM (local repository backup)
- **Key Walkthrough Stages:**
  1. Experiment introduction and research hypothesis.
  2. Variant A walkthrough: proactive suggestion generation, keyboard dismissal, and <kbd>Tab</kbd> acceptance.
  3. Variant B walkthrough: `/ai` command palette lifecycle, arrow-key navigation, and command insertion.
  4. Conversion toast confirming `first_ai_used` dispatch to Flagsmith.
  5. Flagsmith experiment configuration and live dashboard telemetry.

### Application Visual Evidence

| Variant A: Ghost Text Suggestion | Variant B: Slash Menu Command Palette |
| :---: | :---: |
| ![Variant A Ghost Text](screenshots/redesign/01_ghost_text_suggestion.png) | ![Variant B Slash Menu](screenshots/redesign/03_slash_menu_open.png) |
| *Proactive inline suggestion awaiting <kbd>Tab</kbd>* | *On-demand `/ai` palette positioned below cursor* |

| Variant A: Accepted Suggestion | Variant B: Executed Completion |
| :---: | :---: |
| ![Ghost Text Accepted](screenshots/redesign/02_ghost_text_accepted.png) | ![Slash Menu Completed](screenshots/redesign/04_slash_menu_completed.png) |
| *Accepted code inserted with conversion toast* | *Generated code inserted with conversion toast* |

*Explore all UI captures across desktop and mobile viewports in the [`screenshots/redesign/`](screenshots/redesign/) directory.*

---

## Reproduce the Simulation

### Reconciling the 800-User Simulation and the 117-Identity Live Experiment

To preserve strict scientific and engineering integrity, synthetic simulation data is strictly segregated from live experiment findings:

| Property | Synthetic Simulation ([`simulate.py`](simulate.py)) | Live Flagsmith Experiment (Dashboard Telemetry) |
| :--- | :--- | :--- |
| **Cohort Size** | 800 synthetic identities (`synthetic-user-0001-...`) | 117 enrolled identities (verified point-in-time snapshot) |
| **Execution Mode** | Local mathematical execution (**Dry-Run by default**) | Live server-side SDK resolution in Flask ([`app.py`](app.py)) |
| **Event Dispatch** | **Suppressed in Dry-Run** (`send_to_flagsmith=False` default) | Live event tracking via Flask server-side SDK |
| **Recorded Metric** | 248 simulated conversions calculated locally (dry-run) | 1 verified conversion recorded live at snapshot time |
| **Target Environment** | Staging / Local Dry-Run | Production Flagsmith Experiment (ID: 1494) |
| **Purpose** | Validate telemetry math, seed reproducibility & SDK buffers | Measure genuine developer interaction behavior |

> [!NOTE]
> **Simulator Execution Mode & Live Dashboard Distinctions:**  
> - **Default Dry-Run Mode:** `simulate.py` defaults strictly to dry-run mode (`send_to_flagsmith=False`), where flag variants are resolved locally via `get_identity_flags()` without dispatching exposure or conversion events to Flagsmith. The documented 800-user simulation output reflects a local dry-run execution.
> - **Point-in-Time Dashboard Snapshot:** The authentic Flagsmith dashboard screenshots (see [Live Experiment Evidence](#live-experiment-evidence)) capture a point-in-time snapshot showing **117 enrolled identities** (57 Control, 60 slash_menu) and **1 conversion event**.
> - **Evidence Boundary:** The 800 synthetic identities are generated locally and deterministically, completely distinct from the live enrolled identities. Historical event absence cannot be inferred solely from dashboard enrollment counts; rather, dry-run mode code paths prevent network dispatch.
> - **PRD §6 Alignment:** While PRD §6 specifies SDK event verification, live SDK event submission must be tested exclusively in a dedicated test environment or staging project to avoid sending synthetic events to the live production experiment.

The simulation engine ([`simulate.py`](simulate.py)) allows judges to test the entire telemetry pipeline, mathematical formulation, and Flagsmith SDK event delivery under reproducible conditions.

> [!WARNING]
> **Synthetic Data Disclaimer:** Simulated rates are illustrative; the real-user cohort is the evidence. Simulated data is never presented as real user behaviour. Never send synthetic events to the live Flagsmith experiment!

### Supported Execution Modes

1. **Safe Dry-Run Mode (Default):**
   Evaluates identities, applies variance formulas, and displays the report locally **without** sending network requests to Flagsmith:
   ```powershell
   .venv\Scripts\python.exe simulate.py
   ```

2. **Custom Cohort Size & Seed:**
   Test simulation robustness with custom parameters:
   ```powershell
   .venv\Scripts\python.exe simulate.py --users 500 --seed 123
   ```

3. **Custom Conversion Rates:**
   Evaluate alternative synthetic model hypotheses:
   ```powershell
   .venv\Scripts\python.exe simulate.py --ghost-rate 0.40 --slash-rate 0.20
   ```

4. **Live Flagsmith Dispatch (Opt-In Guard):**
   *Only for dedicated staging/test environments.* Explicitly dispatches events to Flagsmith:
   ```powershell
   .venv\Scripts\python.exe simulate.py --send-to-flagsmith
   ```

### Expected Simulation Output

```text
================================================================================
           TOGGLE WARS — SYNTHETIC EXPERIMENT SIMULATION REPORT
================================================================================
[SYNTHETIC DATA DISCLAIMER]
Simulated rates are illustrative; the real-user cohort is the evidence.
Simulated data is never presented as real user behaviour.
--------------------------------------------------------------------------------
Simulation Parameters:
  Execution Mode:          DRY RUN (No live events sent)
  Total Synthetic Users:   800
  Random Seed:             42
  Assumed ghost_text Rate: 38.0%
  Assumed slash_menu Rate: 24.0%
  Target Feature Flag:     ai_ui_variant
  Primary Metric Event:    first_ai_used
--------------------------------------------------------------------------------
Results (SYNTHETIC):
Variant          | Assigned Users | Conversions | Conversion Rate
-----------------+----------------+-------------+----------------
ghost_text       |            401 |         153 |         38.15%
slash_menu       |            399 |          95 |         23.81%
-----------------+----------------+-------------+----------------
Total (Synthetic)|            800 |         248 |         31.00%
--------------------------------------------------------------------------------
Observed Effect:
  Absolute Difference (ghost_text - slash_menu): +14.35 percentage points
  Relative Lift over slash_menu:               +60.25%
================================================================================
```

<details>
<summary><strong>Detailed Simulation Assumptions & CLI Options</strong></summary>

### CLI Arguments Reference
| Argument | Type | Default | Description |
|---|---|---|---|
| `--users` | int | `800` | Number of synthetic identities to simulate |
| `--seed` | int | `42` | Random seed for exact mathematical reproducibility |
| `--ghost-rate` | float | `0.38` | Baseline conversion probability for `ghost_text` |
| `--slash-rate` | float | `0.24` | Baseline conversion probability for `slash_menu` |
| `--flush-timeout`| float | `10.0` | Timeout in seconds for Flagsmith event queue flush |
| `--send-to-flagsmith` | flag | `False` | Opt-in flag to enable live network delivery |

### Synthetic vs. Live Data Isolation
- **Identity Prefix:** Synthetic users are generated as `synthetic-user-XXXX-...` and isolated from genuine UUIDs.
- **Reporting Boundary:** Synthetic metrics are printed to stdout and never conflated with live dashboard analytics.
</details>

---

## Automated Testing

Toggle Wars maintains **33 passing automated tests** across API routes, simulation math, safety guards, and browser workflows:

```powershell
# Run API and Simulation unit tests
.venv\Scripts\python.exe -m pytest tests/test_api.py tests/test_simulation.py -v

# Run Playwright End-to-End browser tests (requires local server running)
.venv\Scripts\python.exe -m pytest tests/e2e/test_toggle_wars.py -v

# Run the complete test suite
.venv\Scripts\python.exe -m pytest -v
```

```text
============================= test session starts =============================
platform win32 -- Python 3.11.9, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\matee\OneDrive\Desktop\Toggle Wars
configfile: pytest.ini
plugins: playwright-0.10.0
collected 33 items

tests/test_api.py ...........                                            [ 33%]
tests/test_simulation.py .......                                         [ 54%]
tests/e2e/test_toggle_wars.py ................                           [100%]

============================= 33 passed in 30.92s =============================
```

<details>
<summary><strong>Extended Test Coverage Details (33 Tests)</strong></summary>

### 1. API Route & Flag Tests ([`tests/test_api.py`](tests/test_api.py) — 11 Tests)
- `test_get_variant_returns_valid_variant`: Verifies assigned variant is within `{'ghost_text', 'slash_menu'}`.
- `test_get_variant_is_deterministic`: Confirms identical UID receives identical variant across multiple queries.
- `test_get_variant_generates_uid_if_missing`: Ensures backend auto-generates a valid UUID if none is provided.
- `test_get_variant_rejects_invalid_uid`: Validates input validation for malformed identity strings.
- `test_get_variant_respects_flagsmith_offline_fallback`: Verifies graceful fallback to offline hashing when network is down.
- `test_post_event_tracks_primary_metric`: Confirms `first_ai_used` event triggers `track_event()` in Flagsmith.
- `test_post_event_deduplication`: Verifies subsequent conversions for same UID return HTTP 204 without re-triggering.
- `test_post_event_rejects_unknown_event`: Ensures only `first_ai_used` is accepted.
- `test_post_event_requires_uid`: Confirms validation fails if UID is omitted.
- `test_index_serves_html`: Verifies root route serves editor frontend.
- `test_50_50_split_distribution`: Verifies assignment distribution matches Flagsmith configuration.

### 2. Simulation Tests ([`tests/test_simulation.py`](tests/test_simulation.py) — 7 Tests)
- `test_simulation_dry_run_does_not_send_events`: Confirms default execution dispatches zero network events.
- `test_simulation_seed_reproducibility`: Confirms identical seed produces identical assignment and conversion counts.
- `test_simulation_synthetic_user_prefix`: Ensures all simulated identities carry the `synthetic-user-` prefix.
- `test_simulation_variant_rates`: Verifies simulated outcomes match configured probability distributions.
- `test_simulation_cli_args`: Validates CLI argument parsing and overrides.
- `test_simulation_send_to_flagsmith_guard`: Tests safeguard mechanism requiring explicit flag.
- `test_simulation_flush_timeout`: Verifies SDK event queue flushing handling.

### 3. End-to-End Browser Tests ([`tests/e2e/test_toggle_wars.py`](tests/e2e/test_toggle_wars.py) — 15 Tests)
- Complete headless Chromium tests covering typing, ghost text appearance, <kbd>Tab</kbd> acceptance, <kbd>Esc</kbd> dismissal, `/ai` slash command menu lifecycle, arrow-key selection, task switching, and **New User** state reset.
</details>

---

## Detailed Local Setup

### Prerequisites
- Windows 10/11, macOS, or Linux
- Python 3.11+
- Flagsmith account with a Server-side Environment Key

### Step-by-Step Installation

1. **Clone the repository:**
   ```powershell
   git clone https://github.com/hameem-codes/toggle-wars.git
   cd toggle-wars
   ```

2. **Create and activate virtual environment:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1    # macOS/Linux: source .venv/bin/activate
   ```

3. **Install dependencies & browser binaries:**
   ```powershell
   pip install -r requirements.txt
   playwright install chromium
   ```

4. **Configure environment variables:**
   ```powershell
   Copy-Item .env.example .env    # macOS/Linux: cp .env.example .env
   ```
   Add your Flagsmith server-side key inside `.env`:
   ```env
   FLAGSMITH_SERVER_KEY=ser.your_flagsmith_server_key_here
   ```
   *(Note: The server key is kept strictly private and is never sent to browser clients).*

5. **Start the local server:**
   ```powershell
   python app.py
   ```
   Open `http://127.0.0.1:5000/` in your browser.

---

## Repository Structure

```text
toggle-wars/
├── app.py                     # Flask application & Flagsmith SDK server integration
├── simulate.py                # Reproducible synthetic experiment simulation runner
├── requirements.txt           # Python dependencies (Flask, flagsmith, pytest, python-dotenv)
├── pytest.ini                 # Pytest configuration & test root settings
├── .env.example               # Template for Flagsmith server environment key
├── README.md                  # Comprehensive experiment documentation
├── static/
│   ├── index.html             # Monochromatic dark editor frontend
│   └── fonts/                 # Locally served Inter & JetBrains Mono font assets
├── screenshots/
│   ├── flagsmith/             # Authentic Flagsmith dashboard experiment captures
│   ├── rollout_test/          # Safe test-environment 100% rollout verification captures
│   ├── redesign/              # Production UI captures across variants & viewports
│   └── demo/                  # Video walkthrough (toggle_wars_hackathon_demo.webm)
└── tests/
    ├── test_api.py            # Backend Flask route & Flagsmith integration tests
    ├── test_simulation.py     # Simulation math, seed & safety guard tests
    └── e2e/
        └── test_toggle_wars.py# Playwright Chromium browser interaction tests
```

### Key Relative Links
- **Application Core:** [`app.py`](app.py)
- **Synthetic Simulator:** [`simulate.py`](simulate.py)
- **Test Suite:** [`tests/`](tests/)
- **UI Screenshots:** [`screenshots/redesign/`](screenshots/redesign/)
- **Flagsmith Telemetry Captures:** [`screenshots/flagsmith/`](screenshots/flagsmith/)
- **100% Rollout Test Captures:** [`screenshots/rollout_test/`](screenshots/rollout_test/)

---

## Known Limitations

1. **In-Memory Deduplication Lifetime:** The backend's `converted_uids` registry is stored in memory and resets if the Flask process restarts. (Mitigated client-side via persistent `localStorage`).
2. **Fetch-Time Exposure Logging:** Exposure is recorded when the frontend retrieves `/api/variant`, rather than via an intersection observer confirming visual pixel paint.
3. **Illustrative Simulation Rates:** The 38% vs 24% rates in `simulate.py` are synthetic assumptions used to validate math and event delivery; they are not human participant findings.
4. **Cloud Deployment:** Live deployment for external organic user recruitment is currently pending.

---

## Next Steps

Toggle Wars provides a verified foundation for experimentation with real-time feature flags. To transition from the hackathon prototype to a long-term production system, the planned engineering roadmap includes:

1. **Expanding Real-User Cohort Data:**  
   Continue gathering authentic developer traffic beyond the current 117 enrolled identities to narrow Bayesian credible intervals and increase statistical power.
2. **Evaluating Experiment Results Upon Sufficient Evidence:**  
   Once the target exposure threshold is reached, evaluate the primary metric (`first_ai_used`) against the pre-registered decision boundary (at least 95% Bayesian probability of beating control and positive conversion lift).
3. **Instrumenting Secondary Metrics:**  
   Expand telemetry to capture richer behavioural insights:
   - *Time-to-First-Acceptance:* Tracking seconds elapsed between session start and first code acceptance.
   - *Suggestion Dismissal Rate:* Measuring frequency of <kbd>Esc</kbd> keypresses or dismiss actions per task.
   - *Multi-Task Retention:* Measuring whether users who accept an initial suggestion continue to utilize completions across subsequent tasks.
4. **Deploying and Maintaining a Stable Cloud Demo:**  
   Deploy the containerized application to a scalable cloud platform (e.g., Fly.io, AWS, or GCP) with persistent telemetry and live health monitoring.
5. **Executing Decoupled 100% Rollout Only After Criteria Met:**  
   Because no winner was established during initial data collection, the live experiment remains at 50/50. If and only if future evidence satisfies the pre-registered decision criteria (≥95% probability of beating control and positive lift), adjust the live Flagsmith dashboard allocation to 100% for the winning variant to serve all incoming sessions with zero application downtime and zero code deployment.

---

## Project Team & Hackathon Details

- **Hackathon:** Flagsmith Experimentation Hackathon (Track 01: Test Something Real)
- **Repository:** [https://github.com/hameem-codes/toggle-wars](https://github.com/hameem-codes/toggle-wars)
- **Primary Feature Flag:** `ai_ui_variant`
- **Primary Metric:** `first_ai_used`
- **License:** MIT
