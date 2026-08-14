# Programming Workspace – Operating Manual

## Purpose of This Folder

This **Programming** folder is not tied to semesters, subjects, or tools.
It exists to support **how I actually work**:
- exploration
- learning
- trial-and-error
- creation
- refinement

This is my **identity workspace**, not a submission workspace.

---

## Top-Level Structure

```
Programming/
├── collage_practical/   ← college practicals, by subject
├── Projects/            ← real projects that are meant to survive
└── _envs/               ← Python environments (machine state, not work)
```

Each folder has a **single, strict role**.

---

## 1. collage_practical — "college work, my way"

This is where college practicals live — but organized by **subject**, not by
semester.

```
collage_practical/
├── AgenticAI/   ← P1, P2, P3, P4
├── CD/          ← Compiler Design (token.l, reports, PDFs)
└── PDF/         ← reference PDFs
```

Rules:
- one folder per **subject** (AgenticAI, CD, …)
- inside each subject, practical files + reports + PDFs live together
- names stay simple: no dates, no semesters, no versions in folder names

---

## 2. Projects — "this is meant to survive"

Intentional creation with a defined purpose. Each project:
- is clean and self-contained
- has its own README and `.gitignore`
- may go on GitHub
- represents my capability

**Projects do not contain raw learning chaos.**
Secrets (`.env`, keys, tokens) never get committed.

---

## 3. _envs — "machine state, not work"

Python environments (py-base, py-ml). Never installed to, never committed,
never opened like a project.

---

## Critical Rules (Non-Negotiable)

### Rule 1: Start first, classify later
Never block work because you don't know where it belongs.
➡️ Default to the subject/project folder — decide the details later.

### Rule 2: One subject = one folder
New practical → `collage_practical/<Subject>/`. Don't scatter.

### Rule 3: Secrets never enter git
`.env`, tokens, keys, certs, databases, model weights, and downloads
stay out of the repository — always.

### Rule 4: Metadata beats naming
No dates, semesters, or versions in folder names.
Git history and README context matter more.

---

## When I Feel Lost

1. Create the folder / put it in the closest subject
2. Keep working
3. Organize later

Clarity emerges **after action**, not before.

---

## Final Note

This system is not about being tidy.
It is about **reducing cognitive friction**.

If someday this structure feels restrictive:
- archive it
- evolve it
- but do not abandon the philosophy.

The goal is **flow first, structure second, memory last**.
