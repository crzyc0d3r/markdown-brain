"""A 100% local, Markdown-based knowledge graph for work context."""

from .graph import KnowledgeGraph
from .models import Message
from .query import GraphQuery

__all__ = ["KnowledgeGraph", "Message", "GraphQuery"]
