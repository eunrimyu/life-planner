from dataclasses import dataclass, asdict

@dataclass
class Task:
    task_id: str
    title: str
    category: str
    due_date: str      # YYYY-MM-DD
    parent_goal: str   # 상위 목표 ID (최상위는 'ROOT')
    status: str = "Todo"
    is_locked: bool = False  # True면 SFSU 공식 일정 (삭제 불가)

    def to_dict(self) -> dict:
        return asdict(self)
