from typing import Dict, List
from engine.models import Task
from engine.hash_table import CustomHashTable

class LifeGoalTree:
    """상위 목표(parent_goal)와 하위 과제 간 계층 트리 및 전위 순회(Pre-order DFS)"""
    def __init__(self):
        self.children_map: Dict[str, List[str]] = {"ROOT": []}

    def insert_node(self, task: Task) -> None:
        parent = task.parent_goal if task.parent_goal else "ROOT"
        self.children_map.setdefault(parent, []).append(task.task_id)
        self.children_map.setdefault(task.task_id, [])

    def delete_node(self, task: Task) -> None:
        parent = task.parent_goal if task.parent_goal else "ROOT"
        if parent in self.children_map and task.task_id in self.children_map[parent]:
            self.children_map[parent].remove(task.task_id)
        # 삭제된 노드에 하위 항목이 있었다면 ROOT로 승격해 고아 노드 방지
        orphans = self.children_map.pop(task.task_id, [])
        for child_id in orphans:
            self.children_map["ROOT"].append(child_id)

    def preorder_traverse(self, hash_table: CustomHashTable, root_id: str = "ROOT", depth: int = 0) -> List[dict]:
        output: List[dict] = []
        for child_id in self.children_map.get(root_id, []):
            task = hash_table.search(child_id)
            if task is not None:
                item = task.to_dict()
                item["depth"] = depth
                output.append(item)
                output.extend(self.preorder_traverse(hash_table, child_id, depth + 1))
        return output