# Toggle Wars: AI Autocomplete vs. Slash-Command UI

> **Track 01:** Test Something Real · Flagsmith Experimentation Hackathon  
> **Product Question:** Should AI assistance appear automatically, or should developers ask for it?

Toggle Wars is a focused, end-to-end A/B experiment conducted on a mock Python code editor playground. It tests how software developers first discover AI assistance: presented proactively as **automatic ghost text** or on-demand via an explicit **`/ai` slash-command menu**.

Flagsmith assigns the variant via a multivariate feature flag, records exposure at assignment time, tracks the primary conversion metric, and provides the mechanism to roll out the winning variant to 100% of users with zero code redeployment.

---

## 1. Experiment Hypothesis

> **Hypothesis:** Ghost text will increase first-time AI acceptance compared with a `/ai` slash menu, because it removes the friction and cognitive step of having to explicitly invoke the feature.

**Core Design Principle:** *One experiment done well.* Experiment correctness, rigorous metric tracking, and identity deduplication take precedence over speculative feature sprawl.

---

## 2. Editor Variants & Capability Parity

To keep the experiment focused strictly on the **interaction model** rather than the underlying AI model, both variants offer strict capability parity across the same deterministic programming tasks (`calculate_discount`, `calculate_total`, `filter_even_numbers`, `find_max`, `greet_user`).

| Aspect | Variant A: Automatic Ghost Text (Control) | Variant B: Slash-Command Menu (Treatment) |
| :--- | :--- | :--- |
| **Trigger Mechanism** | Proactive / Automatic on typing supported code stubs | Explicit invocation by typing `/ai` |
| **Visual Presentation** | Low-opacity inline ghost text at cursor position | Floating command palette popup |
| **Options Available** | Contextual inline completion for active task | 3 commands: **Complete / Refactor**, **Explain Code**, **Add Tests** |
| **Acceptance Action** | Press `Tab` or click **Accept Suggestion** | Navigate (`↑`/`↓`), press `Enter` or click command |
| **Dismissal Action** | Press `Esc` or continue typing | Press `Esc` or delete the `/ai` trigger |
| **Conversion Event?** | **Yes** (only on explicit acceptance) | **Yes** (only on executing a command) |
| **Dismissal Conversion?** | **No** (dismissal emits zero events) | **No** (closing palette emits zero events) |

---

## 3. Architecture & Tech Stack

```mermaid
flowchart LR
    Client["Browser Frontend\n(Vanilla JS, HTML5, CSS)"] -->|1. GET /api/variant?uid=...| Backend["Flask Application\n(app.py)"]
    Client -->|3. POST /api/event\n{uid, first_ai_used}| Backend
    Backend -->|Flagsmith Python SDK v6.7.0\nget_experiment_flag()| Flagsmith["Flagsmith Edge API\n(ai_ui_variant flag)"]
    Backend -->|track_event('first_ai_used')| Flagsmith
```

- **Backend:** Python 3.11 + Flask
- **Feature Flagging & Experimentation:** Flagsmith Server-side Python SDK (`flagsmith` v6.7.0 pinned)
- **Frontend:** Single-page mock code editor in Vanilla JavaScript, HTML5, and CSS (dark developer-tool UI, syntax highlighting, gutter line numbers)
- **Testing Suite:** `pytest` (API tests, simulation tests) + `playwright` (Chromium E2E browser automation)

---

## 4. Experiment Specification & Flagsmith Configuration

| Item | Value in Flagsmith | Description |
| :--- | :--- | :--- |
| **Feature Flag** | `ai_ui_variant` | Multivariate feature flag controlling assignment |
| **Control Variant** | `ghost_text` | Proactive inline ghost autocomplete |
| **Treatment Variant** | `slash_menu` | On-demand `/ai` command menu |
| **Traffic Allocation** | `50% / 50%` | Split evenly between control and treatment |
| **Enrollment** | `100% of users` | Segment rule targeting 100% of identities (`PERCENTAGE_SPLIT = 100.0`) |
| **Primary Metric** | `first_ai_used` | First successful AI assistance acceptance rate |
| **Identity Model** | Anonymous UUID | Generated via `crypto.randomUUID()`, stored in `localStorage` |

### Exposure Tracking
- Exposure is recorded through the Flagsmith Python SDK's `get_experiment_flag(feature_name="ai_ui_variant", identifier=uid)`.
- The Flagsmith SDK deduplicates exposures per identity and variant within its internal flush window.
- *Known Limitation:* Exposure is recorded at variant fetch time rather than post-confirmed render.

---

## 5. Primary Metric: `first_ai_used`

The experiment measures the **First Successful AI Acceptance Rate**:

- **Allowed Event:** Only the exact, case-sensitive event name `first_ai_used` is forwarded to Flagsmith.
- **Trigger Conditions:**
  - Pressing `Tab` or clicking **Accept Suggestion** in Variant A (`ghost_text`).
  - Selecting and running a command from the `/ai` palette in Variant B (`slash_menu`).
- **Non-Conversion Actions:**
  - Simply loading the editor or seeing ghost text.
  - Typing ordinary code without accepting a suggestion.
  - Pressing `Esc` or clicking **Dismiss**.
  - Opening the `/ai` menu and closing it with `Esc` or backspace.
- **Strict Deduplication:**
  - **Client-Side:** `localStorage.getItem("ai_converted")` prevents duplicate frontend event dispatches.
  - **Server-Side:** Thread-safe in-memory `converted_uids` set rejects duplicate POST calls for the same identity (returning HTTP `204 No Content` without forwarding duplicate events).

---

## 6. Synthetic Simulation (`simulate.py`)

> **[SYNTHETIC DATA DISCLAIMER]**  
> *"Simulated rates are illustrative; the real-user cohort is the evidence."*  
> Simulated data is never presented as human behaviour.

`simulate.py` validates the end-to-end experiment pipeline, verifies event delivery, and models experiment outcomes under reproducible conditions.

### Simulation Assumptions (from PRD)
- **Cohort Size:** 800 synthetic users (`DEFAULT_USER_COUNT = 800`)
- **Random Seed:** Fixed seed `42` for exact reproducibility
- **Assumed Control Rate (`ghost_text`):** `38.0%`
- **Assumed Treatment Rate (`slash_menu`):** `24.0%`
- **Identity Pattern:** `synthetic-user-{index:04d}-{token}` (clearly labeled, isolated from real human IDs)

### Safety Guard: Dry-Run by Default
To prevent accidental pollution of the live Flagsmith experiment analytics during testing, `simulate.py` **runs in dry-run mode by default**.

1. **Dry-Run Mode (Default):**
   ```powershell
   .venv\Scripts\python.exe simulate.py
   ```
   - Flagsmith client initializes with `enable_events=False`.
   - Resolves flag variants via `get_identity_flags(identifier)` without emitting exposure events.
   - Conversion events and SDK flushes are suppressed.

2. **Live Event Delivery Opt-In:**
   ```powershell
   .venv\Scripts\python.exe simulate.py --send-to-flagsmith
   ```
   - Requires explicit `--send-to-flagsmith` argument.
   - Prints a prominent warning to stderr before proceeding.
   - Dispatches live exposures and `first_ai_used` conversion events to Flagsmith and flushes the SDK buffer.

### Expected Synthetic Output (Seed 42, 800 Users)

```text
================================================================================
           TOGGLE WARS — SYNTHETIC EXPERIMENT SIMULATION REPORT
================================================================================
[SYNTHETIC DATA DISCLAIMER]
Simulated rates are illustrative; the real-user cohort is the evidence.
Simulated data is never presented as human behaviour.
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

---

## 7. Real-User Cohort (Separate Evidence)

Per the PRD, simulated rates serve solely to test instrumentation and Bayesian decision rules. Real-user evidence must be collected and reported strictly separately:

- **Status:** **Pending cloud deployment.** Real-user evidence has not yet been collected or claimed.
- **Participant Target:** Targeted at 30–50 organic participants via deployed prototype (PRD stretch goal).
- **Identity Separation:** Real users carry standard UUIDs (`crypto.randomUUID()`), completely distinct from `synthetic-user-*` tokens.
- **Reporting Separation:** Real-user conversion results will be reported in an isolated table and never blended with synthetic simulation runs.

---

## 8. Decision Rule & Rollout Demo

### Pre-Registered Decision Rule (PRD Section 7)
Before viewing live experiment results, the rollout decision is governed by two fixed criteria specified in the PRD:
1. Flagsmith reports at least **95% probability of beating control**.
2. Observed conversion lift is **positive**.

*If these criteria are not met, the experiment is reported as inconclusive.* Assumed rates are never altered to manufacture a winner. A high win probability is reported strictly as Bayesian probability, not as statistical significance.

### Current Configuration vs. Rollout Plan
- **Current Active Configuration:** Verified in Flagsmith as an active 50/50 multivariate experiment (`ai_ui_variant` with 50% `ghost_text` and 50% `slash_menu` enrollment).
- **Rollout Action (Planned):** Once decision criteria are satisfied:
  1. In the Flagsmith dashboard, update the `ai_ui_variant` feature value distribution to serve the winning variant to **100% of users**.
  2. **Zero Code Changes:** No backend restart or application redeployment is required.
  3. **Verification:** In the web UI, clicking **New User** generates a fresh UUID, fetches the updated 100% flag allocation, and immediately proves the winner is served to all new users.

---

## 9. Local Setup & Run Guide (Windows)

### Prerequisites
- Windows 10/11
- Python 3.11+
- Flagsmith account with Server-Side Environment Key

### Installation

1. **Clone and enter repository:**
   ```powershell
   git clone <repo-url>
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

4. **Configure Environment Variables:**
   Copy `.env.example` to `.env` and provide your Flagsmith server-side key:
   ```env
   FLAGSMITH_SERVER_KEY=ser.your_flagsmith_server_key_here
   ```
   *(Note: The server key is never exposed to the frontend browser.)*

5. **Start Flask Server:**
   ```powershell
   python app.py
   ```
   Open `http://127.0.0.1:5000/` in your browser.

---

## 10. Automated Testing Suite

Toggle Wars maintains 33 passing automated tests across API, simulation math, safety guards, and browser workflows:

```powershell
# Run API and Simulation unit tests
.venv\Scripts\python.exe -m pytest tests/test_api.py tests/test_simulation.py -v

# Run Playwright End-to-End browser tests (requires Flask running on 127.0.0.1:5000)
.venv\Scripts\python.exe -m pytest tests/e2e/test_toggle_wars.py -v

# Run entire test suite
.venv\Scripts\python.exe -m pytest -v
```

### Coverage Highlights:
- **API Unit Tests (`tests/test_api.py`):** Flag resolution, 50/50 parsing, invalid UUID rejection, unknown event rejection, in-memory deduplication, 502 fallback handling.
- **Simulation Tests (`tests/test_simulation.py`):** Seed reproducibility, identity format, conversion math, default dry-run event suppression, live `--send-to-flagsmith` forwarding.
- **Playwright E2E Tests (`tests/e2e/test_toggle_wars.py`):** Visual editor typing, ghost-text Tab acceptance, Esc dismissal, slash-menu `/ai` popup lifecycle, task mismatch notices, unsupported task honesty, New User state reset.

---

## 11. Known Limitations

As required by the PRD, the following known trade-offs are documented:
1. **In-Memory Conversion Deduplication:** The backend's `converted_uids` registry is held in process memory and resets on application restart. (Mitigated on the client side via persistent `localStorage` deduplication).
2. **Fetch-Time Exposure Logging:** Exposure is recorded when the frontend calls `/api/variant`, not after verified visual DOM painting.
3. **Illustrative Simulation Rates:** Synthetic rates (38% vs 24%) model assumed developer behavior for pipeline validation and hackathon demonstrations; they do not constitute human evidence.

---

## 12. Next Steps (Post-Hackathon)

- [ ] Deploy prototype to cloud hosting (e.g., Render) for organic multi-user trial.
- [ ] Implement client-side render beaconing (`navigator.sendBeacon`) for post-render exposure tracking.
- [ ] Connect Redis or PostgreSQL for durable distributed conversion deduplication.
- [ ] Add secondary metrics: time-to-first-acceptance and suggestion retention rate.
