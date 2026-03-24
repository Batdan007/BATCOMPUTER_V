"""
Brain Bridge - Connects to ALFRED's existing Brain database

Reads from ALFRED's 11-table SQLite brain directly.
No need to rebuild what already has 16,937 conversations and 1,695 knowledge items.

Author: Daniel J Rita (BATDAN)
Copyright: GxEum Technologies / CAMDAN Enterprizes
"""

import sqlite3
import os
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path


class BrainBridge:
    """
    Read/write bridge to ALFRED's Brain database.

    Default location: C:/Drive/data/alfred_brain.db
    Tables: conversations, knowledge, preferences, patterns, skills,
            mistakes, topics, context_windows, web_cache, security_scans, market_data
    """

    DEFAULT_DB_PATH = os.path.expanduser("C:/Drive/data/alfred_brain.db")

    def __init__(self, db_path: Optional[str] = None):
        self.logger = logging.getLogger(__name__)
        self.db_path = db_path or self.DEFAULT_DB_PATH

        if not os.path.exists(self.db_path):
            self.logger.warning(f"Brain database not found at {self.db_path}")
            self.available = False
        else:
            self.available = True
            self.logger.info(f"Brain Bridge connected: {self.db_path}")

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_stats(self) -> Dict[str, int]:
        """Get brain statistics."""
        if not self.available:
            return {}
        try:
            conn = self._connect()
            stats = {}
            for table in ['conversations', 'knowledge', 'preferences', 'patterns',
                          'skills', 'mistakes', 'topics']:
                try:
                    cursor = conn.execute(f"SELECT COUNT(*) FROM {table}")
                    stats[table] = cursor.fetchone()[0]
                except sqlite3.OperationalError:
                    stats[table] = 0
            conn.close()
            return stats
        except Exception as e:
            self.logger.error(f"Brain stats failed: {e}")
            return {}

    def recall_knowledge(self, query: str, limit: int = 5) -> List[Dict]:
        """Search knowledge base for relevant entries."""
        if not self.available:
            return []
        try:
            conn = self._connect()
            cursor = conn.execute(
                "SELECT category, key, value, timestamp FROM knowledge "
                "WHERE key LIKE ? OR value LIKE ? ORDER BY timestamp DESC LIMIT ?",
                (f"%{query}%", f"%{query}%", limit)
            )
            results = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return results
        except Exception as e:
            self.logger.error(f"Knowledge recall failed: {e}")
            return []

    def get_recent_conversations(self, limit: int = 10) -> List[Dict]:
        """Get recent conversation history."""
        if not self.available:
            return []
        try:
            conn = self._connect()
            cursor = conn.execute(
                "SELECT user_message, ai_response, timestamp FROM conversations "
                "ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            )
            results = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return results
        except Exception as e:
            self.logger.error(f"Conversation recall failed: {e}")
            return []

    def store_knowledge(self, category: str, key: str, value: str) -> bool:
        """Store knowledge in the brain."""
        if not self.available:
            return False
        try:
            conn = self._connect()
            conn.execute(
                "INSERT INTO knowledge (category, key, value, timestamp) "
                "VALUES (?, ?, ?, datetime('now'))",
                (category, key, value)
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            self.logger.error(f"Knowledge store failed: {e}")
            return False

    def get_learned_patterns(self) -> List[Dict]:
        """Get all learned behavioral patterns."""
        if not self.available:
            return []
        try:
            conn = self._connect()
            cursor = conn.execute("SELECT * FROM patterns ORDER BY confidence DESC")
            results = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return results
        except Exception as e:
            self.logger.error(f"Pattern recall failed: {e}")
            return []

    def get_skills(self) -> List[Dict]:
        """Get all learned skills."""
        if not self.available:
            return []
        try:
            conn = self._connect()
            cursor = conn.execute("SELECT * FROM skills ORDER BY proficiency DESC")
            results = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return results
        except Exception as e:
            self.logger.error(f"Skills recall failed: {e}")
            return []
