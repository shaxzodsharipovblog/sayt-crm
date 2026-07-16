"""Tizim bo'ylab yagona holat/rol qiymatlari va o'zbekcha nomlari."""
from __future__ import annotations

import enum


class Role(str, enum.Enum):
    CLIENT = "client"        # Mijoz
    DEVELOPER = "developer"  # Dasturchi
    OPERATOR = "operator"    # Operator
    PM = "pm"                # Proyekt Menejer

    @property
    def label(self) -> str:
        return {
            "client": "Mijoz",
            "developer": "Dasturchi",
            "operator": "Operator",
            "pm": "Proyekt Menejer",
        }[self.value]


class TaskCategory(str, enum.Enum):
    BUG = "bug"          # Xatolik
    DESIGN = "design"    # Dizayn o'zgarishi
    TEXT = "text"        # Matn tahriri
    FEATURE = "feature"  # Yangi funksiya

    @property
    def label(self) -> str:
        return {
            "bug": "🐞 Xatolik (Bug)",
            "design": "🎨 Dizayn o'zgarishi",
            "text": "✍️ Matn tahriri",
            "feature": "✨ Yangi funksiya",
        }[self.value]


class TaskStatus(str, enum.Enum):
    NEW = "new"                  # Yangi
    IN_PROGRESS = "in_progress"  # Jarayonda
    DONE = "done"                # Tugatildi

    @property
    def label(self) -> str:
        return {"new": "🆕 Yangi", "in_progress": "⏳ Jarayonda", "done": "✅ Tugatildi"}[self.value]


class LeadStatus(str, enum.Enum):
    NEW = "new"              # Yangi
    INTERESTED = "interested"  # Qiziqdi
    THINKING = "thinking"    # O'ylayapti
    NO_ANSWER = "no_answer"  # Ko'tarmadi
    REJECTED = "rejected"    # Rad etdi

    @property
    def label(self) -> str:
        return {
            "new": "🆕 Yangi",
            "interested": "🔥 Qiziqdi",
            "thinking": "🤔 O'ylayapti",
            "no_answer": "📵 Ko'tarmadi",
            "rejected": "❌ Rad etdi",
        }[self.value]
