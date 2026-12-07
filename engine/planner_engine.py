import csv
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from engine.models import Task
from engine.hash_table import CustomHashTable
from engine.bst import DeadlineBST
from engine.goal_tree import LifeGoalTree

FIELDNAMES = ["task_id", "title", "category", "due_date", "parent_goal", "status"]
ARCHIVE_FIELDNAMES = ["task_id", "title", "category", "due_date", "parent_goal", "status", "archived_at"]

DEFAULT_SFSU_ROWS = [
    ["SFSU01", "SFSU Fall 2026 Instruction Begins", "SFSU Academic", "2026-08-24", "ROOT", "Done"],
    ["SFSU02", "SFSU Labor Day Holiday (Campus Closed)", "SFSU Academic", "2026-09-07", "ROOT", "Done"],
    ["SFSU03", "SFSU Drop Deadline Without W", "SFSU Academic", "2026-09-14", "ROOT", "Done"],
    ["SFSU04", "SFSU Veterans Day Holiday (Campus Closed)", "SFSU Academic", "2026-11-11", "ROOT", "Done"],
    ["SFSU05", "SFSU Fall Recess / Thanksgiving Break", "SFSU Academic", "2026-11-23", "ROOT", "Done"],
    ["SFSU06", "SFSU Last Day of Fall Instruction", "SFSU Academic", "2026-12-11", "ROOT", "In Progress"],
    ["SFSU07", "SFSU Final Examinations Period Begins", "SFSU Academic", "2026-12-12", "ROOT", "Todo"],
    ["SFSU08", "SFSU Final Examinations Period Ends", "SFSU Academic", "2026-12-18", "ROOT", "Todo"],
    ["SFSU09", "SFSU Fall 2026 Final Grades Due", "SFSU Academic", "2027-01-04", "ROOT", "Todo"],
]

DEFAULT_PLANNER_ROWS = [
    ["G01", "Complete Fall 2026 Semester", "Academic", "2026-12-18", "ROOT", "In Progress"],
    ["G02", "Prepare US Tech Internship", "Career", "2027-02-01", "ROOT", "In Progress"],
    ["T01", "ENGR 221 Final Presentation & Demo", "Academic", "2026-12-07", "G01", "In Progress"],
    ["T02", "CSC 665 Gender Shades Presentation", "Academic", "2026-12-08", "G01", "Done"],
    ["T03", "ENGR 213 C File I/O Review", "Academic", "2026-12-10", "G01", "Todo"],
    ["T04", "ENGR 221 Final Report (4+ Pages)", "Academic", "2026-12-16", "G01", "Todo"],
    ["T05", "Update English CS Resume", "Career", "2026-12-20", "G02", "In Progress"],
]

class PlannerEngine:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.sfsu_csv = data_dir / "sfsu_calendar.csv"
        self.planner_csv = data_dir / "my_planner.csv"
        self.completed_csv = data_dir / "completed_tasks.csv"

        self.hash_table = CustomHashTable()
        self.deadline_bst = DeadlineBST()
        self.goal_tree = LifeGoalTree()
        self._init_files()
        self._load_all()

    def _init_files(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if not self.sfsu_csv.exists():
            with self.sfsu_csv.open("w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(FIELDNAMES)
                writer.writerows(DEFAULT_SFSU_ROWS)

        if not self.planner_csv.exists():
            with self.planner_csv.open("w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(FIELDNAMES)
                writer.writerows(DEFAULT_PLANNER_ROWS)

        if not self.completed_csv.exists():
            with self.completed_csv.open("w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(ARCHIVE_FIELDNAMES)

    def _load_csv(self, csv_path: Path, is_locked: bool) -> None:
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                task = Task(
                    task_id=row["task_id"].strip(),
                    title=row["title"].strip(),
                    category=row["category"].strip(),
                    due_date=row["due_date"].strip(),
                    parent_goal=row["parent_goal"].strip() or "ROOT",
                    status=row["status"].strip() or "Todo",
                    is_locked=is_locked,
                )
                self._insert_memory_only(task)

    def _load_all(self) -> None:
        self._load_csv(self.sfsu_csv, is_locked=True)
        self._load_csv(self.planner_csv, is_locked=False)

    def _insert_memory_only(self, task: Task) -> bool:
        if not self.hash_table.insert(task):
            return False
        self.deadline_bst.insert(task)
        self.goal_tree.insert_node(task)
        return True

    def save_my_planner_csv(self) -> None:
        with self.planner_csv.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()
            for task in self.deadline_bst.inorder_traverse():
                if not task.is_locked:
                    writer.writerow({k: getattr(task, k) for k in FIELDNAMES})

    def _append_to_completed_csv(self, task: Task) -> None:
        with self.completed_csv.open("a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=ARCHIVE_FIELDNAMES)
            row = {k: getattr(task, k) for k in FIELDNAMES}
            row["status"] = "Done (Archived)"
            row["archived_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            writer.writerow(row)

    def generate_next_id(self, is_goal: bool) -> str:
        prefix = "G" if is_goal else "T"
        max_num = 0
        all_ids = [t.task_id for t in self.hash_table.values()] + [
            row.get("task_id", "") for row in self.get_completed_archive()
        ]
        for tid in all_ids:
            if tid.startswith(prefix) and tid[1:].isdigit():
                max_num = max(max_num, int(tid[1:]))
        return f"{prefix}{max_num + 1:02d}"

    def insert_item(self, task: Task) -> bool:
        task.is_locked = False
        if not task.task_id:
            is_goal = (task.parent_goal == "ROOT")
            task.task_id = self.generate_next_id(is_goal)
        if not self._insert_memory_only(task):
            return False
        self.save_my_planner_csv()
        return True

    def delete_item(self, task_id: str) -> tuple[bool, str]:
        target = self.hash_table.search(task_id)
        if target is None:
            return False, "Task not found."
        if target.is_locked:
            return False, "SFSU Academic Calendar events are read-only and cannot be deleted."

        removed = self.hash_table.delete(task_id)
        self.deadline_bst.delete(removed.due_date, removed.task_id)
        self.goal_tree.delete_node(removed)
        for t in self.hash_table.values():
            if t.parent_goal == task_id:
                t.parent_goal = "ROOT"

        self.save_my_planner_csv()
        self._append_to_completed_csv(removed)
        return True, f"Moved [{task_id}] to completed_tasks.csv"

    def search_by_id(self, task_id: str) -> Optional[Task]:
        return self.hash_table.search(task_id)

    def search_by_keyword(self, keyword: str) -> List[Task]:
        kw = keyword.lower().strip()
        return [
            t for t in self.hash_table.values()
            if kw in t.task_id.lower() or kw in t.title.lower() or kw in t.category.lower()
        ]

    def traverse_deadline(self) -> List[dict]:
        return [t.to_dict() for t in self.deadline_bst.inorder_traverse()]

    def traverse_hierarchy(self) -> List[dict]:
        return self.goal_tree.preorder_traverse(self.hash_table, "ROOT", 0)

    def get_completed_archive(self) -> List[dict]:
        if not self.completed_csv.exists():
            return []
        with self.completed_csv.open("r", encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def toggle_status(self, task_id: str) -> tuple[Optional[Task], str]:
        task = self.hash_table.search(task_id)
        if task is None:
            return None, "Task not found."
        if task.is_locked:
            return None, "SFSU Academic Calendar status is read-only."
        order = ["Todo", "In Progress", "Done"]
        next_idx = (order.index(task.status) + 1) % len(order) if task.status in order else 0
        task.status = order[next_idx]
        self.save_my_planner_csv()
        return task, "Updated"
