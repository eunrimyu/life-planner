from typing import List, Optional, Tuple
from engine.models import Task

class CustomHashTable:
    """Separate Chaining 기반 해시 테이블: 평균 O(1) insert, search, delete"""
    def __init__(self, capacity: int = 31):
        self.capacity = capacity
        self.buckets: List[List[Tuple[str, Task]]] = [[] for _ in range(capacity)]
        self.size = 0

    def _hash(self, key: str) -> int:
        h = 0
        for ch in key:
            h = (h * 31 + ord(ch)) % self.capacity
        return h

    def insert(self, task: Task) -> bool:
        idx = self._hash(task.task_id)
        bucket = self.buckets[idx]
        for i, (k, _) in enumerate(bucket):
            if k == task.task_id:
                return False  # 중복 ID 방지
        bucket.append((task.task_id, task))
        self.size += 1
        return True

    def search(self, task_id: str) -> Optional[Task]:
        idx = self._hash(task_id)
        for k, task in self.buckets[idx]:
            if k == task_id:
                return task
        return None

    def delete(self, task_id: str) -> Optional[Task]:
        idx = self._hash(task_id)
        bucket = self.buckets[idx]
        for i, (k, task) in enumerate(bucket):
            if k == task_id:
                bucket.pop(i)
                self.size -= 1
                return task
        return None

    def values(self) -> List[Task]:
        result: List[Task] = []
        for bucket in self.buckets:
            for _, task in bucket:
                result.append(task)
        return result