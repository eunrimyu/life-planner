# SFSU Academic Calendar & Life Planner

ENGR 221 final project combining SFSU academic calendar events with personal tasks and long-term goals using structured data operations (`insert`, `delete`, `search`, `traverse`).

## System Architecture

```text
finalproject/
├── app.py                     # Standard-library HTTP server, REST API & microsecond (µs) timer
├── engine/
│   ├── models.py              # Task / Goal dataclass & serialization
│   ├── hash_table.py          # CustomHashTable (Separate Chaining) for O(1) ID lookup
│   ├── bst.py                 # DeadlineBST (Binary Search Tree) for chronological sorting
│   ├── goal_tree.py           # LifeGoalTree (N-ary General Tree) for Goal → Sub-task hierarchy
│   └── planner_engine.py      # Multi-structure synchronization, auto-ID generator & 3-CSV persistence
├── data/
│   ├── sfsu_calendar.csv      # Read-only official SFSU Fall 2026 academic calendar (locked)
│   ├── my_planner.csv         # Active user goals & tasks (auto-assigned Gxx / Txx IDs)
│   └── completed_tasks.csv    # Persistent archive log for completed/removed items
├── templates/
│   └── index.html             # Single-page dashboard layout
└── static/
    ├── style.css              # Fixed-grid monthly calendar & responsive card styling
    └── app.js                 # Frontend state management, calendar rendering & API integration