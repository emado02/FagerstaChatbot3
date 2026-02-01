from flask import Flask, render_template, request, jsonify, session
from datetime import timedelta
import os
import sys
import time
from dotenv import load_dotenv

# إضافة مسار المشروع إلى sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

# تحميل متغيرات البيئة
load_dotenv()

# إضافة استيراد الذاكرة
from app.chat_memory import chat_memory

def create_app():
    app = Flask(__name__)
    
    # تكوين التطبيق
    app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)
    
    # التحقق من وجود مفتاح OpenAI
    if not os.getenv('OPENAI_API_KEY'):
        print("⚠️  WARNING: OPENAI_API_KEY not found in .env file!")
    
    # المسار الرئيسي
    @app.route('/')
    def home():
        return render_template('chat.html')
    
    # مسار API الأساسي (للنسخة الاحتياطية)
    @app.route('/api/chat', methods=['POST'])
    def chat():
        data = request.json
        user_message = data.get('message', '')
        
        response = {
            "reply": f"تم استلام رسالتك: '{user_message}'. (ميزة الرد الذكي قيد التطوير)",
            "session_id": session.get('session_id', 'new_session')
        }
        
        return jsonify(response)
    
    # مسار البحث في الوقت الفعلي
    @app.route('/api/realtime-search', methods=['POST'])
    def realtime_search():
        try:
            # الطريقة الآمنة للاستيراد
            import importlib.util
            
            # تحديد المسار المطلق للملف
            module_path = os.path.join(current_dir, 'realtime_crawler.py')
            
            if not os.path.exists(module_path):
                return jsonify({
                    "error": "وحدة realtime_crawler غير موجودة",
                    "question": request.json.get('question', 'unknown') if request.is_json else 'unknown',
                    "answer": "النظام قيد الصيانة الفنية. يرجى المحاولة لاحقًا."
                }), 500
            
            # تحميل الوحدة يدوياً
            spec = importlib.util.spec_from_file_location("realtime_crawler", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            data = request.json
            question = data.get('question', '') if data else ''
            
            if not question or len(question.strip()) < 3:
                return jsonify({
                    "error": "يرجى تقديم سؤال ذي معنى (3 أحرف على الأقل)",
                    "question": question,
                    "answer": "السؤال قصير جدًا. يرجى كتابة سؤال مفصل أكثر."
                }), 400
            
            crawler = module.RealTimeFagerstaCrawler()
            search_result = crawler.search_for_answer(question, max_pages=10)
            
            # تنسيق الإجابة
            best_answer = "لم أتمكن من العثور على إجابة محددة في موقع البلدية. حاول صياغة السؤال بشكل مختلف أو تصفح الموقع مباشرة: https://fagersta.se"
            
            if search_result.get('best_answer_candidates'):
                best_candidate = search_result['best_answer_candidates'][0]
                if best_candidate.get('confidence', 0) > 0.4:
                    best_answer = best_candidate['text']
                else:
                    best_answer = f"وفقًا لموقع البلدية: {best_candidate['text'][:300]}..."
            
            return jsonify({
                "question": question,
                "answer": best_answer,
                "confidence": search_result['best_answer_candidates'][0].get('confidence', 0.0) 
                            if search_result.get('best_answer_candidates') else 0.0,
                "search_details": {
                    "pages_searched": search_result.get('pages_searched', 0),
                    "search_time": search_result.get('search_time_seconds', 0),
                    "keywords_used": search_result.get('keywords', [])
                },
                "source": "realtime_crawl",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            })
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            
            # للحصول على السؤال من الطلب
            try:
                req_data = request.json if request.is_json else {}
                question = req_data.get('question', 'unknown')
            except:
                question = 'unknown'
            
            # طباعة الخطأ في سيرفر للت debugging
            print(f"❌ خطأ في realtime_search: {str(e)}")
            print(f"📋 تفاصيل الخطأ:\n{error_details}")
            
            return jsonify({
                "error": f"حدث خطأ تقني: {str(e)[:100]}",
                "question": question,
                "answer": "عذرًا، واجهت مشكلة تقنية في البحث في موقع البلدية. جرب سؤالاً أبسط أو حاول لاحقًا.",
                "fallback_used": True
            }), 500
    
    # مسار RAG المتكامل مع الذاكرة
    @app.route('/api/rag-chat', methods=['POST'])
    def rag_chat():
        try:
            # استيراد الوحدات
            import importlib.util
            
            # استيراد realtime_crawler
            crawler_path = os.path.join(current_dir, 'realtime_crawler.py')
            spec_crawler = importlib.util.spec_from_file_location("realtime_crawler", crawler_path)
            module_crawler = importlib.util.module_from_spec(spec_crawler)
            spec_crawler.loader.exec_module(module_crawler)
            
            # استيراد rag_system
            rag_path = os.path.join(current_dir, 'rag_system.py')
            spec_rag = importlib.util.spec_from_file_location("rag_system", rag_path)
            module_rag = importlib.util.module_from_spec(spec_rag)
            spec_rag.loader.exec_module(module_rag)
            
            data = request.json
            question = data.get('question', '') if data else ''
            
            if not question or len(question.strip()) < 3:
                return jsonify({
                    "error": "يرجى تقديم سؤال ذي معنى (3 أحرف على الأقل)",
                    "question": question,
                    "answer": "السؤال قصير جداً. يرجى كتابة سؤال مفصل أكثر."
                }), 400
            
            # التعديل: إضافة دعم الذاكرة
            # الحصول على session_id من الطلب أو إنشاء جديد
            session_id = request.json.get('session_id') if request.is_json else None
            if not session_id:
                session_id = f"session_{int(time.time())}_{os.urandom(4).hex()}"
            
            print(f"🤖 معالجة سؤال RAG لـ {session_id}: {question[:50]}...")
            
            # 1. البحث في الموقع
            crawler = module_crawler.RealTimeFagerstaCrawler()
            search_results = crawler.search_for_answer(question, max_pages=15)
            
            # 2. الحصول على تاريخ المحادثة
            conversation_history = chat_memory.get_conversation_history(session_id, max_messages=6)
            
            # 3. معالجة بـ RAG مع التاريخ
            rag = module_rag.FagerstaRAGSystem()
            final_result = rag.process_question(question, search_results, conversation_history)
            
            # 4. حفظ في الذاكرة
            chat_memory.add_message(session_id, "user", question, {
                "search_keywords": search_results.get("keywords", []),
                "pages_searched": search_results.get("pages_searched", 0),
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            })
            
            chat_memory.add_message(session_id, "assistant", final_result["answer"], {
                "confidence": final_result["confidence"],
                "sources": final_result["sources"],
                "ai_model": final_result.get("ai_details", {}).get("model", "unknown"),
                "quality_score": final_result.get("quality_score", "unknown"),
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            })
            
            # 5. إعداد الرد
            response_data = {
                "question": final_result["question"],
                "answer": final_result["answer"],
                "confidence": final_result["confidence"],
                "sources": final_result["sources"],
                "session_id": session_id,
                "search_details": final_result["search_details"],
                "ai_details": final_result["ai_details"],
                "quality_score": final_result.get("quality_score", "unknown"),
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "system": "FagerstaRAG",
                "conversation_length": len(chat_memory.get_conversation_history(session_id)),
                "has_memory": True,
                "memory_summary": chat_memory.get_conversation_summary(session_id)
            }
            
            return jsonify(response_data)
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"❌ خطأ في rag_chat: {str(e)}")
            
            return jsonify({
                "error": f"حدث خطأ تقني: {str(e)[:100]}",
                "question": question if 'question' in locals() else 'unknown',
                "answer": "عذراً، واجهت مشكلة في النظام. جرب سؤالاً أبسط.",
                "fallback_used": True,
                "has_memory": False
            }), 500
    
    # مسار جديد: الحصول على تاريخ محادثة
    @app.route('/api/conversation/<session_id>', methods=['GET'])
    def get_conversation(session_id):
        """الحصول على تاريخ محادثة محددة"""
        try:
            history = chat_memory.get_conversation_history(session_id, max_messages=20)
            summary = chat_memory.get_conversation_summary(session_id)
            
            return jsonify({
                "session_id": session_id,
                "conversation_history": history,
                "summary": summary,
                "total_messages": len(history),
                "status": "success"
            })
        except Exception as e:
            return jsonify({
                "error": str(e),
                "status": "error"
            }), 404
    
    # مسار جديد: مسح محادثة
    @app.route('/api/conversation/<session_id>', methods=['DELETE'])
    def delete_conversation(session_id):
        """مسح محادثة محددة"""
        try:
            success = chat_memory.clear_conversation(session_id)
            return jsonify({
                "session_id": session_id,
                "cleared": success,
                "message": "تم مسح المحادثة بنجاح" if success else "لم يتم العثور على المحادثة",
                "status": "success" if success else "not_found"
            })
        except Exception as e:
            return jsonify({
                "error": str(e),
                "status": "error"
            }), 500
    
    # ⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️
    # ⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️⬇️
    # مسار جديد: فحص إحصائيات الذاكرة
    @app.route('/api/memory-stats')
    def memory_stats():
        """الحصول على إحصائيات الذاكرة"""
        sessions = chat_memory.sessions
        total_sessions = len(sessions)
        total_messages = sum(len(sess["conversation"]) for sess in sessions.values())
        
        # حساب الجلسات النشطة مؤخراً (آخر ساعة)
        recent_sessions = 0
        now = time.time()
        for session_data in sessions.values():
            last_activity = session_data.get("last_activity", 0)
            if now - last_activity < 3600:  # آخر ساعة
                recent_sessions += 1
        
        # أقدم وأحدث جلسة
        if sessions:
            oldest_session = min(sessions.keys(), key=lambda k: sessions[k].get("created_at", 0))
            newest_session = max(sessions.keys(), key=lambda k: sessions[k].get("created_at", 0))
        else:
            oldest_session = newest_session = None
        
        return jsonify({
            "total_sessions": total_sessions,
            "total_messages": total_messages,
            "recent_sessions": recent_sessions,
            "oldest_session": oldest_session,
            "newest_session": newest_session,
            "sessions_sample": list(sessions.keys())[:5] if sessions else [],
            "average_messages_per_session": round(total_messages / max(total_sessions, 1), 2),
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "memory_implementation": chat_memory.__class__.__name__
        })
    # ⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️
    # ⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️⬆️
    
    # مسار لاختبار الزحف
    @app.route('/test-scraper')
    def test_scraper_route():
        try:
            # استيراد وحدة scraper
            import importlib.util
            module_path = os.path.join(current_dir, 'scraper.py')
            
            if not os.path.exists(module_path):
                return jsonify({
                    "status": "error",
                    "message": "وحدة scraper غير موجودة"
                }), 500
            
            spec = importlib.util.spec_from_file_location("scraper", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            data = module.test_scraper()
            return jsonify({
                "status": "success",
                "pages_collected": len(data),
                "sample_data": data[:2]
            })
        except Exception as e:
            import traceback
            return jsonify({
                "status": "error",
                "message": str(e),
                "traceback": traceback.format_exc()
            }), 500
    
    # مسار لفحص الحالة
    @app.route('/health')
    def health_check():
        return jsonify({
            "status": "healthy",
            "project": "FagerstaChatbot3",
            "version": "1.0",
            "features": ["Flask", "Realtime RAG Crawler", "موقع Fagersta.se", "Chat Memory"],
            "api_endpoints": [
                "/", 
                "/api/chat", 
                "/api/realtime-search", 
                "/api/rag-chat",
                "/api/conversation/<session_id>",
                "/api/memory-stats",  # ⬅️ أضيف هذا المسار
                "/test-scraper", 
                "/health",
                "/about"
            ],
            "memory_enabled": True,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        })
    
    # مسار لعرض معلومات المشروع
    @app.route('/about')
    def about():
        return jsonify({
            "project_name": "FagerstaChatbot3",
            "description": "شات بوت ذكي لبلدية Fagersta - مشروع تخرج Data Scientist",
            "student": "طالب في EC Utbildning",
            "course": "https://ecutbildning.se/utbildningar/data-scientist/",
            "features": [
                "بحث في الوقت الفعلي في موقع fagersta.se",
                "زحف ذكي للصفحات الداخلية",
                "استخراج إجابات ذات صلة",
                "تقييم ثقة الإجابات",
                "ذاكرة محادثة متقدمة",
                "واجهة ويب تفاعلية بالعربية"
            ],
            "technologies": ["Python", "Flask", "BeautifulSoup4", "Requests", "RAG", "OpenAI", "Session Memory"]
        })
    
    return app

if __name__ == '__main__':
    app = create_app()
    
    # عرض معلومات بدء التشغيل
    print("=" * 60)
    print("🚀 بدء تشغيل FagerstaChatbot3 (مع الذاكرة المتقدمة)")
    print("=" * 60)
    print(f"📁 المجلد الحالي: {current_dir}")
    print(f"📁 المجلد الرئيسي: {parent_dir}")
    print(f"🔗 المسارات في sys.path: {sys.path[:3]}")
    
    # التحقق من وجود الملفات المهمة
    important_files = ['realtime_crawler.py', 'scraper.py', 'templates/chat.html', 'rag_system.py', 'chat_memory.py']
    for file in important_files:
        file_path = os.path.join(current_dir, file)
        if file == 'chat_memory.py':
            # البحث في مجلد app
            file_path = os.path.join(current_dir, 'app', 'chat_memory.py')
        status = "✅ موجود" if os.path.exists(file_path) else "❌ مفقود"
        print(f"{status} {file}")
    
    print("=" * 60)
    print("🌐 الخادم يعمل على: http://localhost:5000")
    print("📋 المسارات المتاحة:")
    print("   • /              - واجهة الشات بوت")
    print("   • /api/chat      - API محادثة أساسي")
    print("   • /api/realtime-search - بحث في الوقت الفعلي")
    print("   • /api/rag-chat  - نظام RAG المتكامل (مع الذاكرة)")
    print("   • /api/conversation/<session_id> - الحصول/مسح محادثة (GET/DELETE)")
    print("   • /api/memory-stats - إحصائيات الذاكرة")  # ⬅️ أضيف هذا السطر
    print("   • /test-scraper  - اختبار الزحف")
    print("   • /health        - فحص الحالة")
    print("   • /about         - معلومات المشروع")
    print("\n💾 **ذاكرة المحادثة مفعلة** - سيتذكر النظام المحادثات لمدة 7 أيام")
    print("📊 استخدم /api/memory-stats لعرض إحصائيات الذاكرة")  # ⬅️ أضيف هذا السطر
    print("=" * 60)
    
    app.run(debug=True, port=5000, use_reloader=True)

    ## python app/main.py