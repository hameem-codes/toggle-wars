# Toggle Wars: AI Autocomplete vs. Slash-Command UI

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/framework-Flask-lightgrey.svg)](https://flask.palletsprojects.com/)
[![Flagsmith](https://img.shields.io/badge/feature_flags-Flagsmith-green.svg)](https://flagsmith.com/)
[![Tests](https://img.shields.io/badge/tests-33%20passed-brightgreen.svg)](tests/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

> **Track 01:** Test Something Real · Flagsmith Experimentation Hackathon  
> **Core Question:** Should AI assistance appear proactively, or should developers explicitly invoke it?

Toggle Wars is a Flagsmith-powered feature experiment that compares two ways developers interact with AI code assistance: automatic Ghost Text versus an explicitly invoked Slash Menu.

Built around a focused Python code editor playground, the project isolates the **interaction model** (how AI suggestions are presented and accepted) from the underlying LLM capability. Variant assignment, exposure tracking, and conversion metrics are driven end-to-end by Flagsmith's server-side SDK.

![Toggle Wars — Editor Workspace with AI Inline Suggestion](screenshots/redesign/01_ghost_text_suggestion.png)

---

## Quick Navigation

- [How We Use Flagsmith](#how-we-use-flagsmith)
- [Event Lifecycle & Primary Metric](#event-lifecycle--primary-metric)
- [Experiment Variants](#experiment-variants)
- [Interactive Demo](#interactive-demo)
- [Live Experiment Evidence](#live-experiment-evidence)
- [Synthetic Simulation vs. Real Evidence](#synthetic-simulation-vs-real-evidence)
- [Architecture & Tech Stack](#architecture--tech-stack)
- [Local Setup & Windows Instructions](#local-setup--windows-instructions)
- [Automated Testing Suite](#automated-testing-suite)
- [Decision Rule & Rollout Plan](#decision-rule--rollout-plan)
- [Known Limitations](#known-limitations)

---

## How We Use Flagsmith

Flagsmith is the central technical engine of Toggle Wars. The experiment does not use client-side mock flags or hardcoded toggle variables; every session assignment, exposure event, and conversion metric is resolved remotely through the Flagsmith Edge API.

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
| **Integration Layer** | Flagsmith Python SDK `v6.7.0` | Server-side resolution in Flask (`app.py`) |

### Why This Is a Real Flagsmith Experiment

1. **Remote Decisioning:** Variant assignments are determined by Flagsmith's hashing engine using the user's persistent identifier (`uid`), ensuring reproducible identity assignment across reloads.
2. **Server-Side Security:** The Flagsmith Server Environment Key is stored exclusively in backend environment variables (`.env`) and is never leaked to the browser.
3. **Decoupled 100% Rollout:** When an experiment concludes, the winning variant can be rolled out to 100% of users in the Flagsmith dashboard instantly with **zero code modifications and zero application redeployment**.
4. **Native Telemetry:** Both exposure events and conversion events (`first_ai_used`) flow directly into Flagsmith's experiment analytics pipeline.

---

## Event Lifecycle & Primary Metric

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

### Strict Event Boundary

To maintain experiment integrity, non-committal user activity is explicitly filtered out:

* **What DOES NOT count as conversion:**
  - Simply opening the page or viewing the editor.
  - Viewing ghost text without accepting it.
  - Typing ordinary code.
  - Dismissing ghost text (<kbd>Esc</kbd> or clicking Dismiss).
  - Opening the `/ai` slash menu and closing it (<kbd>Esc</kbd> or Backspace).
* **What DOES count as conversion:**
  - Explicitly accepting ghost text via <kbd>Tab</kbd> or clicking **Accept Suggestion**.
  - Executing a code completion command from the `/ai` palette via <kbd>Enter</kbd> or click.

### Deduplication Implementation

- **Client-Side:** The browser marks `localStorage.setItem("ai_converted", "true")` upon the first acceptance and suppresses subsequent conversion dispatches.
- **Server-Side:** Flask maintains a thread-safe in-memory `converted_uids` registry. Duplicate POST requests for an existing UUID return HTTP `204 No Content` immediately without forwarding duplicate events to Flagsmith.

---

## Experiment Variants

Both variants provide capability parity across identical deterministic programming tasks (`calculate_discount`, `calculate_total`, `filter_even_numbers`, `find_max`, `greet_user`).

| Attribute | Variant A: Ghost Text (Control) | Variant B: Slash Menu (Treatment) |
| :--- | :--- | :--- |
| **Interaction Model** | Proactive / Automatic | Explicit / On-Demand |
| **Trigger Action** | Typing supported function signature | Explicitly typing `/ai` |
| **Visual Presentation** | Inline low-opacity ghost completion | Dark floating command palette |
| **Acceptance Key** | <kbd>Tab</kbd> or click **Accept** | <kbd>Enter</kbd> or click command |
| **Dismissal Key** | <kbd>Esc</kbd> or continue typing | <kbd>Esc</kbd> or delete `/ai` |
| **Conversion Event** | Dispatches `first_ai_used` on acceptance | Dispatches `first_ai_used` on execution |

---

## Interactive Demo

### Hackathon Video Walkthrough

A complete 2.5-minute technical demonstration walk-through is included directly in the repository:

* **File Location:** [`screenshots/demo/toggle_wars_hackathon_demo.webm`](screenshots/demo/toggle_wars_hackathon_demo.webm)
* **Format:** WebM video (playable directly in Chrome, Firefox, Edge, or VLC).
* **What Judges Will Observe:**
  1. Experiment introduction and research hypothesis.
  2. Variant A walkthrough: proactive suggestion generation, keyboard dismissal, and <kbd>Tab</kbd> acceptance.
  3. Variant B walkthrough: `/ai` command palette lifecycle, arrow-key navigation, and command insertion.
  4. Conversion toast confirming `first_ai_used` dispatch to Flagsmith.
  5. Flagsmith experiment configuration and synthetic verification walkthrough.

### Application Visual Evidence

| Variant A: Ghost Text Suggestion | Variant B: Slash Menu Command Palette |
| :---: | :---: |
| ![Variant A Ghost Text](screenshots/redesign/01_ghost_text_suggestion.png) | ![Variant B Slash Menu](screenshots/redesign/03_slash_menu_open.png) |
| *Proactive inline suggestion awaiting <kbd>Tab</kbd>* | *On-demand `/ai` palette positioned below cursor* |

| Variant A: Accepted Suggestion | Variant B: Executed Completion |
| :---: | :---: |
| ![Ghost Text Accepted](screenshots/redesign/02_ghost_text_accepted.png) | ![Slash Menu Completed](screenshots/redesign/04_slash_menu_completed.png) |
| *Accepted code inserted with conversion toast* | *Generated code inserted with conversion toast* |

---

## Live Experiment Evidence

Authentic experiment telemetry captured directly from the running Flagsmith dashboard for Experiment `Toggle Wars — AI Discovery` (ID: 1494). The experiment currently has **117 users enrolled**, partitioned evenly across the 50/50 allocation into **57 Control (49%)** and **60 slash_menu (51%)**.

> **Data Collection Status:**  
> The experiment is **actively collecting data**. Occurrence rates currently stand at **1.8% for Control** and **1.7% for slash_menu**. Because the cohort is still gathering traffic, **no statistically established winner exists**, and neither variant is claimed to have achieved statistical significance or superiority.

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

## Synthetic Simulation vs. Real Evidence

To preserve strict scientific and engineering integrity, simulated data is kept separate from genuine enrolled identities.

### 1. Synthetic Pipeline Validation (`simulate.py`)

`simulate.py` tests the end-to-end telemetry pipeline, validates mathematical formulas, and verifies Flagsmith SDK event delivery under reproducible conditions.

* **Cohort:** 800 synthetic identities (`synthetic-user-0001-...`).
* **Random Seed:** Fixed seed `42` for exact mathematical reproducibility.
* **Assumed Model:** Control rate = 38.0%, Treatment rate = 24.0% (based on PRD literature modeling).
* **Execution Safety:** **Dry-run by default.** The script suppresses live network events unless explicitly passed `--send-to-flagsmith`.

```powershell
# Safe Dry-Run (Default: Evaluates flags and calculations without emitting events)
.venv\Scripts\python.exe simulate.py
```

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

### 2. Live Enrolled Identity Cohort

* **Current Enrollment:** **117 active identities** enrolled via Flagsmith: **57 Control (49%)** and **60 slash_menu (51%)**.
* **Observed Occurrence Rates:** 1.8% for Control and 1.7% for slash_menu.
* **Analysis Status:** **Data collection in progress.** Flagsmith's Bayesian analysis engine indicates that the experiment is still actively gathering data. Neither variant has established a statistically significant win, and no claims of superiority or statistical significance are made.
* **Identity Separation:** Live enrolled identities carry standard UUIDs (`crypto.randomUUID()`), completely distinct from `synthetic-user-*` tokens.
* **Reporting Boundary:** Live Flagsmith telemetry is reported from genuine dashboard captures and never combined with synthetic simulation runs.

---

## Architecture & Tech Stack

```mermaid
flowchart TD
    subgraph ClientLayer["Frontend Client (Single Page App)"]
        UI["Monochromatic Dark Editor<br/>(Inter + JetBrains Mono)"]
        Storage["localStorage<br/>(Identity UUID + Conversion State)"]
    end

    subgraph ServerLayer["Application Backend"]
        Flask["Flask Server (Python 3.11)<br/>app.py"]
        Dedup["In-Memory Registry<br/>(converted_uids set)"]
        SDK["Flagsmith Python SDK v6.7.0<br/>(flagsmith_client)"]
    end

    subgraph FlagsmithLayer["Flagsmith Cloud / Edge API"]
        FlagConfig["Feature Flag: ai_ui_variant<br/>(50% ghost_text / 50% slash_menu)"]
        Telemetry["Event Telemetry & Analytics<br/>(first_ai_used)"]
    end

    UI <-->|"GET /api/variant?uid=..."| Flask
    UI <-->|"POST /api/event {uid, first_ai_used}"| Flask
    Flask <--> Dedup
    Flask <--> SDK
    SDK <-->|"get_experiment_flag()"| FlagConfig
    SDK <-->|"track_event()"| Telemetry
```

- **Backend:** Python 3.11 + Flask
- **Feature Flagging & Experimentation:** Flagsmith Server-side Python SDK (`flagsmith==6.7.0`)
- **Frontend:** Vanilla JavaScript, HTML5, CSS (monochromatic dark editorial UI, zero external runtime framework dependencies)
- **Local Font Package:** Locally served `Inter` (UI) and `JetBrains Mono` (Code) with zero CDN dependency
- **Testing Suite:** `pytest` (API tests, simulation tests) + `playwright` (Chromium E2E testing)

---

## Local Setup & Windows Instructions

### Prerequisites
- Windows 10/11 (or macOS / Linux)
- Python 3.11+
- Flagsmith account with Server Environment Key

### Step-by-Step Installation

1. **Clone the repository:**
   ```powershell
   git clone https://github.com/mateen-b/toggle-wars.git
   cd "Toggle Wars"
   ```

2. **Create and activate virtual environment:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   playwright install chromium
   ```

4. **Configure environment variables:**
   Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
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

## Automated Testing Suite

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

### Test Coverage Highlights
- **`tests/test_api.py` (11 tests):** Flag evaluation, deterministic assignment across repeated queries, 50/50 allocation parsing, invalid UUID rejection, unknown event rejection, server deduplication.
- **`tests/test_simulation.py` (7 tests):** Random seed reproducibility, synthetic identity labeling, conversion math, default dry-run isolation, opt-in `--send-to-flagsmith` guard.
- **`tests/e2e/test_toggle_wars.py` (15 tests):** Textarea typing, ghost text Tab acceptance, Esc dismissal, slash menu `/ai` popup lifecycle, arrow-key navigation, task selector switching, New User reset.

---

## Decision Rule & Rollout Plan

### Pre-Registered Decision Rule (PRD Section 7)

Before evaluating real-user cohort results, the rollout decision is governed by two pre-registered criteria:
1. Flagsmith reports at least **95% Bayesian probability of beating control**.
2. The observed conversion lift is **positive** (`lift > 0`).

*If these conditions are not met, the experiment is concluded as inconclusive.*

### Executing 100% Rollout via Flagsmith

When a variant satisfies the decision criteria:
1. **Zero Code Changes:** Navigate to Flagsmith Dashboard → `ai_ui_variant`.
2. **Update Variant Distribution:** Set the winning variant value allocation to **100%**.
3. **Instant Verification:** In the running application, clicking **New User** fetches a fresh UUID, queries Flagsmith, and receives the winning variant immediately without restarting the backend or redeploying code.

---

## Known Limitations

1. **In-Memory Deduplication Lifetime:** The backend's `converted_uids` registry is held in memory and resets if the Flask process restarts. (Mitigated client-side via persistent `localStorage`).
2. **Fetch-Time Exposure Logging:** Exposure is logged when the frontend requests `/api/variant`, rather than via an intersection observer confirming visual pixel paint.
3. **Illustrative Simulation Rates:** The 38% vs 24% rates in `simulate.py` are synthetic assumptions used to validate math and event delivery; they are not human participant findings.
4. **Cloud Deployment:** Live deployment for external organic user recruitment is currently pending.

---

## Project Team & Hackathon Details

- **Hackathon:** Flagsmith Experimentation Hackathon (Track 01: Test Something Real)
- **Repository:** [https://github.com/mateen-b/toggle-wars](https://github.com/mateen-b/toggle-wars)
- **Primary Feature Flag:** `ai_ui_variant`
- **Primary Metric:** `first_ai_used`
- **License:** MIT
