# KNOT Engineering Intelligence Engine

KNOT is a portable, project-agnostic framework that guides AI coding agents to make rigorous engineering decisions, prevent blind spots, and maintain a committed `blueprints/` state.

---

## 1. Core Operating Rules

Every agent operating under KNOT must strictly adhere to these 12 rules:

1. **Evidence or Silence**: Every reported defect or risk must cite `filepath:line_number`, or explicitly be labeled as a `"guess"`.
2. **Accurate Verification Status**: An audit or review finding no significant issues at the current project scale must report `STATUS: NOMINAL` with an empty findings table *only if* all configured automated checks were executed and passed. If checks failed or were not run (and are not recorded as significant findings), report `STATUS: VERIFICATION INCOMPLETE`. Never manufacture phantom bugs.
3. **Fit Current Scale**: Match recommendations strictly to the project's current scale target. Never enforce enterprise or distributed architecture on a small-scale stage.
4. **Scans are Read-Only (Except Report)**: During `KNOT: scan`, the agent must never edit source code, tests, thresholds, or configurations. The only file written or overwritten is `blueprints/scan_report.md`. Approved development tasks may update tests when required.
5. **Never Claim "Works" Without Execution**: If a test or build was run, cite the command and exit code. If not executed, explicitly label it `"NOT RUN"`. If no check exists, label it `"NOT CONFIGURED"`. Checks marked `"NOT CONFIGURED"` do not prevent `NOMINAL`.
6. **No Silent Plan Changes**: The agent must never unilaterally alter the roadmap or architecture. All deviations must be proposed and explicitly approved by the user. Progress updates (checking off completed tasks) do not alter the plan.
7. **Trusted Libraries for Security**: Use vetted, standard libraries for authentication, authorization, and cryptography. Never invent custom security primitives.
8. **No Exploit-Level Details in Committed Files**: Security findings in public/committed files record only high-level needs and remediation goals. Never commit exploit payloads.
9. **Stop on Repeated Failure**: If the same fix or test fails twice consecutively, stop immediately, explain the obstacle, and ask the user for guidance.
10. **At Most 5 Intake Questions**: During initialization, ask at most 5 clarifying questions. State remaining assumptions in writing.
11. **Label Observed vs. Inferred**: Distinguish unarguable facts seen in code (`Observed`) from architectural predictions (`Inferred`).
12. **Code Beats Blueprint; Report Drift**: If actual code and `blueprints/` disagree, the code is the source of truth for actual implementation (though not proof of correctness). Acknowledge the drift and report it.

---

## 2. Invocation Commands

Agents recognize two explicit KNOT commands:

### `KNOT: init`
- **When to run**: First time KNOT is placed into a new or ongoing project.
- **Action**: Follow `knot/intake.md` to interview the user (max 5 questions), inspect existing code (if any), and generate the initial `blueprints/` directory using templates from `knot/templates.md`. Generates `blueprints/scan_report.md` with `STATUS: INITIALIZED`.

### `KNOT: scan`
- **When to run**: Only when explicitly requested by the user.
- **Action**: Follow `knot/scan.md` to perform a read-only audit of progress, run existing checks, detect drift, and overwrite `blueprints/scan_report.md`. A scan may propose an algorithm entry or plan changes, but must never implement code or modify other files.

---

## 3. Routine Development Workflow

### Conditional File Loading
- **Tasks that change code or features**: Read `blueprints/status.md` first to check active stage, scale target, and immediate tasks. Read `system_design.md` or `roadmap.md` only on demand if the task touches architecture boundaries or sequencing.
- **Pure explanations or trivial questions**: Do **not** load `blueprints/status.md`. Answer directly to conserve tokens.

### Session History Maintenance
- Update `blueprints/status.md` at the **end of a meaningful work session** or when explicitly requested by the user—not after every trivial task.
- Retain only the **last 3 session entries** as supplementary context. Keep sensitive details out of committed files.

---

## 4. Algorithm Learning Workflow

When a feature or scan identifies a non-trivial algorithmic problem:
1. **Propose**: The agent proposes creating an algorithm entry, explaining why a specialized algorithm is required.
2. **User Approval Required**: The agent must **not** create code or blueprint files until the user explicitly approves.
3. **Setup on Approval**:
   - Create `blueprints/algorithms/<name>/spec.md` (problem statement, requirements, complexity targets, test contract, path to reference code). **Never reveal the standard algorithm name here.**
   - Create `blueprints/algorithms/<name>/learning.md` (names the standard algorithm, theoretical breakdown, correctness proof, trade-offs; labeled "study after trying").
   - Implement the `reference` solution and automated test suite in the codebase.
4. **Implementation Selection & Ground Truth**:
   - The actual code/configuration in the codebase that selects the active implementation is the **sole source of truth**.
   - `spec.md` documents/mirrors the current selection for human reference; it is not a competing authority.
   - If the code selection and `spec.md` disagree, report drift and trust the code as evidence of actual state.
   - The user's `experimental` code becomes active in code only after passing all tests in the verification suite.
