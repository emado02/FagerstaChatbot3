import time
import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import threading

class ChatMemory:
    """نظام ذاكرة للمحادثات"""
    
    def __init__(self, session_lifetime_days: int = 7):
        self.sessions: Dict[str, Dict] = {}
        self.session_lifetime_seconds = session_lifetime_days * 24 * 3600
        self.lock = threading.Lock()
        self._cleanup_interval = 3600  # تنظيف كل ساعة
        self._start_cleanup_thread()
        
    def _start_cleanup_thread(self):
        """بدء خيط للتنظيف التلقائي"""
        def cleanup_old_sessions():
            while True:
                time.sleep(self._cleanup_interval)
                self.cleanup_old_sessions()
        
        thread = threading.Thread(target=cleanup_old_sessions, daemon=True)
        thread.start()
    
    def get_or_create_session(self, session_id: str) -> Dict:
        """الحصول على جلسة أو إنشاء جديدة"""
        with self.lock:
            if session_id not in self.sessions:
                self.sessions[session_id] = {
                    "conversation": [],
                    "created_at": time.time(),
                    "last_activity": time.time(),
                    "metadata": {
                        "user_agent": "",
                        "ip_address": "",
                        "topics": []
                    }
                }
            else:
                self.sessions[session_id]["last_activity"] = time.time()
            
            return self.sessions[session_id]
    
    def add_message(self, session_id: str, role: str, content: str, metadata: Optional[Dict] = None) -> bool:
        """إضافة رسالة إلى الجلسة"""
        try:
            session = self.get_or_create_session(session_id)
            
            message = {
                "role": role,
                "content": content,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "timestamp_unix": time.time(),
                "metadata": metadata or {}
            }
            
            with self.lock:
                session["conversation"].append(message)
                
                # تحديث المواضيع إذا كانت من المستخدم
                if role == "user" and metadata and metadata.get("search_keywords"):
                    keywords = metadata["search_keywords"]
                    for keyword in keywords:
                        if keyword not in session["metadata"]["topics"]:
                            session["metadata"]["topics"].append(keyword)
                
                session["last_activity"] = time.time()
            
            return True
            
        except Exception as e:
            print(f"❌ خطأ في إضافة رسالة: {e}")
            return False
    
    def get_conversation_history(self, session_id: str, max_messages: int = 10) -> List[Dict]:
        """الحصول على تاريخ المحادثة"""
        try:
            session = self.get_or_create_session(session_id)
            
            # الحصول على آخر max_messages رسالة
            conversation = session["conversation"][-max_messages:] if session["conversation"] else []
            
            # تحويل إلى تنسيق OpenAI
            openai_format = []
            for msg in conversation:
                openai_format.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            return openai_format
            
        except Exception as e:
            print(f"❌ خطأ في الحصول على التاريخ: {e}")
            return []
    
    def get_conversation_summary(self, session_id: str) -> Dict[str, Any]:
        """الحصول على ملخص المحادثة"""
        try:
            session = self.get_or_create_session(session_id)
            
            conversation = session["conversation"]
            total_messages = len(conversation)
            
            if total_messages == 0:
                return {
                    "total_messages": 0,
                    "last_message": None,
                    "duration_minutes": 0,
                    "topics": []
                }
            
            # حساب المدة
            first_msg_time = conversation[0]["timestamp_unix"] if conversation else time.time()
            last_msg_time = conversation[-1]["timestamp_unix"] if conversation else time.time()
            duration_minutes = round((last_msg_time - first_msg_time) / 60, 1)
            
            # تحليل المواضيع
            topics = session["metadata"]["topics"][:5]
            
            # تحليل الأدوار
            user_messages = [msg for msg in conversation if msg["role"] == "user"]
            assistant_messages = [msg for msg in conversation if msg["role"] == "assistant"]
            
            return {
                "total_messages": total_messages,
                "user_messages": len(user_messages),
                "assistant_messages": len(assistant_messages),
                "last_message": conversation[-1]["timestamp"] if conversation else None,
                "duration_minutes": duration_minutes,
                "topics": topics,
                "created_at": datetime.fromtimestamp(session["created_at"]).strftime("%Y-%m-%d %H:%M:%S"),
                "last_activity": datetime.fromtimestamp(session["last_activity"]).strftime("%Y-%m-%d %H:%M:%S")
            }
            
        except Exception as e:
            print(f"❌ خطأ في الحصول على الملخص: {e}")
            return {}
    
    def clear_conversation(self, session_id: str) -> bool:
        """مسح محادثة محددة"""
        try:
            with self.lock:
                if session_id in self.sessions:
                    self.sessions[session_id]["conversation"] = []
                    return True
                return False
        except Exception as e:
            print(f"❌ خطأ في مسح المحادثة: {e}")
            return False
    
    def delete_session(self, session_id: str) -> bool:
        """حذف جلسة كاملة"""
        try:
            with self.lock:
                if session_id in self.sessions:
                    del self.sessions[session_id]
                    return True
                return False
        except Exception as e:
            print(f"❌ خطأ في حذف الجلسة: {e}")
            return False
    
    def cleanup_old_sessions(self):
        """تنظيف الجلسات القديمة"""
        try:
            current_time = time.time()
            old_sessions = []
            
            with self.lock:
                for session_id, session_data in list(self.sessions.items()):
                    last_activity = session_data.get("last_activity", 0)
                    if current_time - last_activity > self.session_lifetime_seconds:
                        old_sessions.append(session_id)
                
                # حذف الجلسات القديمة
                for session_id in old_sessions:
                    del self.sessions[session_id]
                
                if old_sessions:
                    print(f"🧹 تم تنظيف {len(old_sessions)} جلسة قديمة")
                    
        except Exception as e:
            print(f"❌ خطأ في تنظيف الجلسات: {e}")
    
    def save_to_file(self, filepath: str = "chat_memory.json"):
        """حفظ الذاكرة إلى ملف"""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.sessions, f, ensure_ascii=False, indent=2)
            print(f"💾 تم حفظ الذاكرة إلى {filepath}")
            return True
        except Exception as e:
            print(f"❌ خطأ في حفظ الذاكرة: {e}")
            return False
    
    def load_from_file(self, filepath: str = "chat_memory.json"):
        """تحميل الذاكرة من ملف"""
        try:
            if os.path.exists(filepath):
                with open(filepath, 'r', encoding='utf-8') as f:
                    self.sessions = json.load(f)
                print(f"📂 تم تحميل الذاكرة من {filepath}")
                return True
            return False
        except Exception as e:
            print(f"❌ خطأ في تحميل الذاكرة: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """الحصول على إحصائيات الذاكرة"""
        try:
            total_sessions = len(self.sessions)
            total_messages = sum(len(sess["conversation"]) for sess in self.sessions.values())
            
            # جلسات نشطة مؤخراً (آخر ساعة)
            recent_sessions = 0
            current_time = time.time()
            for session_data in self.sessions.values():
                last_activity = session_data.get("last_activity", 0)
                if current_time - last_activity < 3600:
                    recent_sessions += 1
            
            return {
                "total_sessions": total_sessions,
                "total_messages": total_messages,
                "recent_sessions": recent_sessions,
                "average_messages_per_session": round(total_messages / max(total_sessions, 1), 2),
                "oldest_session": min(self.sessions.keys(), key=lambda k: self.sessions[k].get("created_at", 0)) if self.sessions else None,
                "newest_session": max(self.sessions.keys(), key=lambda k: self.sessions[k].get("created_at", 0)) if self.sessions else None
            }
        except Exception as e:
            print(f"❌ خطأ في الحصول على الإحصائيات: {e}")
            return {}


# إنشاء كائن ذاكرة عالمي
chat_memory = ChatMemory()