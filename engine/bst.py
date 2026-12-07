from typing import List, Optional
from engine.models import Task

class BSTNode:
    def __init__(self, task: Task):
        self.task = task
        self.left: Optional["BSTNode"] = None
        self.right: Optional["BSTNode"] = None

class DeadlineBST:
    """마감일(due_date) 기준 정렬 저장 및 중위 순회(In-order Traversal) 지원"""
    def __init__(self):
        self.root: Optional[BSTNode] = None

    def insert(self, task: Task) -> None:
        self.root = self._insert(self.root, task)

    def _insert(self, node: Optional[BSTNode], task: Task) -> BSTNode:
        if node is None:
            return BSTNode(task)
        if (task.due_date, task.task_id) < (node.task.due_date, node.task.task_id):
            node.left = self._insert(node.left, task)
        else:
            node.right = self._insert(node.right, task)
        return node

    def delete(self, due_date: str, task_id: str) -> None:
        self.root = self._delete(self.root, due_date, task_id)

    def _delete(self, node: Optional[BSTNode], due_date: str, task_id: str) -> Optional[BSTNode]:
        if node is None:
            return None
        target = (due_date, task_id)
        current = (node.task.due_date, node.task.task_id)

        if target < current:
            node.left = self._delete(node.left, due_date, task_id)
        elif target > current:
            node.right = self._delete(node.right, due_date, task_id)
        else:
            if node.left is None:
                return node.right
            if node.right is None:
                return node.left
            successor = self._min_node(node.right)
            node.task = successor.task
            node.right = self._delete(node.right, successor.task.due_date, successor.task.task_id)
        return node

    def _min_node(self, node: BSTNode) -> BSTNode:
        while node.left is not None:
            node = node.left
        return node

    def inorder_traverse(self) -> List[Task]:
        result: List[Task] = []
        self._inorder(self.root, result)
        return result

    def _inorder(self, node: Optional[BSTNode], result: List[Task]) -> None:
        if node is not None:
            self._inorder(node.left, result)
            result.append(node.task)
            self._inorder(node.right, result)