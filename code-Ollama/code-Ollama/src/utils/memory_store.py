import json
import os
import threading
from typing import List, Dict, Optional, Any
from datetime import datetime
from ..utils.exceptions import StorageError


class MemoryStore:
    """对话记忆存储 - 管理多轮对话历史、用户偏好和会话状态"""

    def __init__(self, storage_dir: str = "./.memory", max_history: int = 50):
        self.storage_dir = storage_dir
        self.max_history = max_history
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._user_profiles: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()
        self._ensure_dir()

    def _ensure_dir(self):
        try:
            os.makedirs(self.storage_dir, exist_ok=True)
        except Exception as e:
            raise StorageError(f"创建存储目录失败: {e}")

    def _session_path(self, session_id: str) -> str:
        return os.path.join(self.storage_dir, f"session_{session_id}.json")

    def _profile_path(self, user_id: str) -> str:
        return os.path.join(self.storage_dir, f"profile_{user_id}.json")

    def create_session(self, session_id: str, user_id: Optional[str] = None) -> Dict:
        with self._lock:
            self._sessions[session_id] = {
                "session_id": session_id,
                "user_id": user_id or "anonymous",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "history": [],
                "context": {},
            }
            self._save_session(session_id)
            return self._sessions[session_id]

    def get_session(self, session_id: str) -> Optional[Dict]:
        with self._lock:
            if session_id in self._sessions:
                return self._sessions[session_id]
            path = self._session_path(session_id)
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    self._sessions[session_id] = data
                    return data
                except Exception as e:
                    raise StorageError(f"加载会话 {session_id} 失败: {e}")
            return None

    def add_message(self, session_id: str, role: str, content: str,
                    metadata: Optional[Dict] = None) -> Dict:
        with self._lock:
            session = self.get_session(session_id)
            if session is None:
                session = self.create_session(session_id)
            message = {
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat(),
                "metadata": metadata or {},
            }
            session["history"].append(message)
            if len(session["history"]) > self.max_history:
                session["history"] = session["history"][-self.max_history:]
            session["updated_at"] = datetime.now().isoformat()
            self._sessions[session_id] = session
            self._save_session(session_id)
            return message

    def _save_session(self, session_id: str):
        try:
            path = self._session_path(session_id)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self._sessions[session_id], f,
                          ensure_ascii=False, indent=2)
        except Exception as e:
            raise StorageError(f"保存会话 {session_id} 失败: {e}")

    def get_history(self, session_id: str, limit: Optional[int] = None) -> List[Dict]:
        session = self.get_session(session_id)
        if not session:
            return []
        history = session["history"]
        if limit:
            return history[-limit:]
        return history

    def get_recent_messages(self, session_id: str, n: int = 10) -> List[Dict]:
        return self.get_history(session_id, limit=n)

    def set_context(self, session_id: str, key: str, value: Any):
        with self._lock:
            session = self.get_session(session_id)
            if session is None:
                session = self.create_session(session_id)
            session["context"][key] = value
            session["updated_at"] = datetime.now().isoformat()
            self._sessions[session_id] = session
            self._save_session(session_id)

    def get_context(self, session_id: str, key: str) -> Optional[Any]:
        session = self.get_session(session_id)
        if not session:
            return None
        return session["context"].get(key)

    def clear_session(self, session_id: str):
        with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]
            path = self._session_path(session_id)
            if os.path.exists(path):
                try:
                    os.remove(path)
                except Exception as e:
                    raise StorageError(f"删除会话文件失败: {e}")

    def list_sessions(self, user_id: Optional[str] = None) -> List[Dict]:
        sessions = []
        for fname in os.listdir(self.storage_dir):
            if fname.startswith("session_") and fname.endswith(".json"):
                try:
                    with open(os.path.join(self.storage_dir, fname),
                              "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if user_id is None or data.get("user_id") == user_id:
                        sessions.append({
                            "session_id": data["session_id"],
                            "user_id": data.get("user_id"),
                            "created_at": data.get("created_at"),
                            "updated_at": data.get("updated_at"),
                            "message_count": len(data.get("history", [])),
                        })
                except Exception:
                    continue
        sessions.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        return sessions

    def save_user_profile(self, user_id: str, profile: Dict):
        with self._lock:
            self._user_profiles[user_id] = profile
            try:
                with open(self._profile_path(user_id), "w",
                          encoding="utf-8") as f:
                    json.dump(profile, f, ensure_ascii=False, indent=2)
            except Exception as e:
                raise StorageError(f"保存用户档案失败: {e}")

    def get_user_profile(self, user_id: str) -> Optional[Dict]:
        with self._lock:
            if user_id in self._user_profiles:
                return self._user_profiles[user_id]
            path = self._profile_path(user_id)
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    self._user_profiles[user_id] = data
                    return data
                except Exception:
                    return None
            return None

    def append_user_preference(self, user_id: str, category: str, value: Any):
        profile = self.get_user_profile(user_id) or {"user_id": user_id,
                                                      "preferences": {}}
        prefs = profile.setdefault("preferences", {})
        cat_list = prefs.setdefault(category, [])
        if value not in cat_list:
            cat_list.append(value)
        self.save_user_profile(user_id, profile)

    def get_user_preferences(self, user_id: str) -> Dict:
        profile = self.get_user_profile(user_id)
        return profile.get("preferences", {}) if profile else {}

    def cleanup_old_sessions(self, max_age_days: int = 30):
        now = datetime.now()
        removed = 0
        for sess_info in self.list_sessions():
            try:
                updated = datetime.fromisoformat(sess_info["updated_at"])
                if (now - updated).days > max_age_days:
                    self.clear_session(sess_info["session_id"])
                    removed += 1
            except Exception:
                continue
        return removed