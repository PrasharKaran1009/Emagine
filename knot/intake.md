# KNOT Intake Protocol (`KNOT: init`)

When the user runs `KNOT: init`, follow this exact sequence to generate `blueprints/`.

---

## Step 1: Detect Mode & Interview

### Mode A: Existing Codebase (Mid-Flight Project)
1. **Repository Inspection**:
   - For **small repositories**: Inspect all relevant project-owned source code, tests, build configurations, and documentation. Strictly exclude generated directories, package caches, binary artifacts, and external dependencies (e.g. `node_modules/`, `venv/`, `dist/`, `.git/`, `target/`).
   - For **larger repositories**: Inspect systematically starting from package manifests, entry points, and directory structures; explicitly disclose any inspection limits in `blueprints/status.md`.
2. **Clarifying Interview**:
   - Ask the user at most **3 to 5 focused questions** about:
     - The overarching **Goal / Ambition** of the project.
     - The current **Target Scale** (e.g. Local CLI, MVP web app with <100 users, high-concurrency API).
     - Known limitations, non-goals, or pain points.
3. State any remaining assumptions in writing.
4. **Log Initial Gaps**: If gaps, security risks, or inefficiencies are observed in the existing code, document them in `blueprints/scan_report.md` using the exact 4-column format: `Observed (file:line) | Inferred Risk | Impact at Current Scale | What Would Confirm It`.

### Mode B: Brand New Project (Empty Repo)
1. Ask the user at most **3 to 5 focused questions** about:
   - Overarching **Goal / Ambition**.
   - Immediate **Target Scale** vs. future ambition.
   - Core functional requirements and constraints.
   - Preferred tech stack / language constraints.
2. State non-goals and constraints clearly.

---

## Step 2: Establish the Stage Triggers

Convert the project ambition into concrete, numerical stage triggers in `blueprints/roadmap.md`:
- **Stage 1 (Baseline)**: Minimal viable implementation, simplest architecture meeting the initial scale target.
- **Stage 2+ (Scaling)**: Complexity added **only** when an explicit observable trigger is reached (e.g., *"When concurrent users > 50"* or *"When dataset size > 1 GB"*).

---

## Step 3: Populate `blueprints/` from Templates

Using the markdown templates in `knot/templates.md`, create:
1. `blueprints/status.md` (Populate with Project Type, Goal/Ambition, Stage 1 scale targets, initial tasks, and initial session log entry).
2. `blueprints/system_design.md` (Initial component boundaries, data flow, tech stack rationale).
3. `blueprints/roadmap.md` (Stage checklist with explicit upgrade triggers).
4. `blueprints/scan_report.md` (Initial baseline status; report `STATUS: INITIALIZED` or initial audit findings).

---

## Step 4: Stop and Confirm

Present the generated blueprint summary to the user. Do not begin implementation until the user reviews and confirms the initial blueprint.
