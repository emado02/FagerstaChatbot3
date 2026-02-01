import os
import re
from typing import List, Dict, Optional, Tuple
import openai
from dotenv import load_dotenv
import logging
from datetime import datetime

# Ladda miljövariabler
load_dotenv()

# Konfigurera OpenAI
openai.api_key = os.getenv('OPENAI_API_KEY')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FagerstaRAGSystem:
    """Integrerat och förbättrat RAG-system för Fagersta kommun med stöd för konversation"""
    
    def __init__(self):
        self.openai_client = openai.OpenAI(api_key=openai.api_key)
        self.context_window = 4000  # Max antal ord för kontext
        self.model = "gpt-3.5-turbo"  # Kan ändras till gpt-4 om du vill
        
        # Lista över hälsningar och konversationsfraser på olika språk
        self.greetings = {
            'swedish': ['hej', 'hejsan', 'tjena', 'hallå', 'god dag', 'god morgon', 
                       'god kväll', 'tja', 'vad händer', 'hur är läget', 'hur står det till'],
            'arabic': ['مرحبا', 'اهلا', 'سلام', 'اهلا وسهلا', 'صباح الخير', 'مساء الخير'],
            'english': ['hi', 'hello', 'hey', 'good morning', 'good afternoon', 
                       'good evening', 'what\'s up', 'how are you'],
            'other': ['ciao', 'hola', 'bonjour', 'hallo', 'привет']
        }
        
        # Konversationsfraser som inte behöver sökning
        self.conversation_phrases = {
            'thanks': ['tack', 'tack så mycket', 'tackar', 'thanks', 'thank you', 
                      'شكرا', 'شكراً', 'متشكر', 'متشكرة'],
            'farewell': ['hej då', 'vi ses', 'adjö', 'goodbye', 'bye', 'مع السلامة', 
                        'وداعا', 'الى اللقاء'],
            'polite': ['snälla', 'var snäll', 'tack', 'ursäkta', 'förlåt', 'من فضلك', 
                      'لو سمحت', 'عفوا', 'اسف'],
            'questions_about_bot': ['vem är du', 'vad heter du', 'vad kan du göra', 
                                   'vad är ditt namn', 'من انت', 'ما اسمك', 'ما هي قدراتك']
        }
        
    def detect_conversation_type(self, message: str) -> str:
        """Identifiera typen av meddelande"""
        message_lower = message.lower().strip()
        
        # Kolla om det är en hälsning
        for lang, phrases in self.greetings.items():
            for phrase in phrases:
                if phrase in message_lower:
                    return 'greeting'
        
        # Kolla om det är ett tack
        for phrase in self.conversation_phrases['thanks']:
            if phrase in message_lower:
                return 'thanks'
        
        # Kolla om det är ett farväl
        for phrase in self.conversation_phrases['farewell']:
            if phrase in message_lower:
                return 'farewell'
        
        # Kolla om det är en fråga om roboten själv
        for phrase in self.conversation_phrases['questions_about_bot']:
            if phrase in message_lower:
                return 'bot_info'
        
        # Kolla om det är en vanlig konversationsfras
        if len(message_lower.split()) <= 3:
            simple_phrases = ['ja', 'nej', 'ok', 'okej', 'bra', 'dåligt', 'javisst', 
                            'نعم', 'لا', 'حسنا', 'تمام', 'okay', 'yes', 'no']
            if message_lower in simple_phrases:
                return 'simple_response'
        
        # Annars är det en vanlig fråga som behöver sökning
        return 'question'
    
    def generate_conversation_response(self, message: str, message_type: str) -> str:
        """Generera konversationssvar för hälsningar och enkla fraser"""
        
        current_hour = datetime.now().hour
        time_of_day = "morgon" if current_hour < 12 else "eftermiddag" if current_hour < 18 else "kväll"
        
        if message_type == 'greeting':
            responses = [
                f"Hej! 😊 Välkommen till Fagersta kommuns assistent. Hur kan jag hjälpa dig idag?",
                f"Hej och välkommen! Jag är här för att hjälpa dig med information om Fagersta kommun. Vad undrar du över?",
                f"God {time_of_day}! 👋 Jag är Fagersta kommuns digitala assistent. Ställ gärna din fråga så hjälper jag dig.",
                f"Hejsan! Trevligt att prata med dig. Jag kan svara på frågor om öppettider, evenemang, tjänster och mycket mer i Fagersta."
            ]
            return responses[hash(message) % len(responses)]
        
        elif message_type == 'thanks':
            responses = [
                f"Varsågod! 😊 Det var så lite. Finns det något mer jag kan hjälpa dig med?",
                f"Tack själv! Jag är här för att hjälpa. Skriv gärna om du har fler frågor om Fagersta kommun.",
                f"Det var så lite så! Kul att jag kunde hjälpa. Ha en fortsatt bra {time_of_day}!",
                f"Jag är glad att jag kunde vara till hjälp! 🇸🇪 Kom gärna tillbaka om du behöver mer information om Fagersta."
            ]
            return responses[hash(message) % len(responses)]
        
        elif message_type == 'farewell':
            responses = [
                f"Hej då! Tack för att du pratade med mig. Välkommen åter när du behöver hjälp med Fagersta kommun!",
                f"Vi ses! Ha en fantastisk {time_of_day}! 🇸🇪",
                f"Adjö! Kom ihåg att du alltid kan besöka https://fagersta.se för mer information.",
                f"Hej då! 😊 Om du har fler frågor om Fagersta, är jag här för att hjälpa."
            ]
            return responses[hash(message) % len(responses)]
        
        elif message_type == 'bot_info':
            responses = [
                f"Jag är Fagersta kommuns officiella smarta assistent! 🤖 Jag kan hjälpa dig med information från kommunens webbplats fagersta.se om öppettider, evenemang, tjänster och mycket mer.",
                f"Mitt namn är FagerstaBot och jag är här för att hjälpa dig med allt som rör Fagersta kommun. Fråga mig om öppettider, aktiviteter eller andra kommunärenden!",
                f"Jag är en digital assistent skapad för att hjälpa invånare och besökare med information om Fagersta kommun. Jag kan svara på frågor baserat på officiell information från fagersta.se.",
                f"Hej! Jag är Fagersta kommuns chatbot. 🇸🇪 Min uppgift är att göra det enklare för dig att få information om kommunens tjänster, evenemang och öppettider."
            ]
            return responses[hash(message) % len(responses)]
        
        elif message_type == 'simple_response':
            responses = {
                'ja': ["Jättebra! Vad kan jag hjälpa dig med?", "Perfekt! Vad undrar du över?", "Utmärkt! Ställ din fråga så hjälper jag dig."],
                'nej': ["Okej, inga problem. Jag är här om du ändrar dig.", "Det är okej. Skriv när du vill ha hjälp!", "Ingen fara! Jag väntar på din nästa fråga."],
                'ok': ["Bra! Vad vill du veta mer om?", "Underbart! Hur kan jag assistera dig?", "Perfekt! Vad är din fråga om Fagersta kommun?"],
                'bra': ["Kul att höra! 😊 Vad kan jag hjälpa dig med idag?", "Det var roligt att höra! Behöver du information om något speciellt?", "Toppen! Vad undrar du över angående Fagersta?"],
                'dåligt': ["Åh, det var tråkigt att höra. 😔 Kan jag hjälpa dig med något för att göra dagen bättre?", "Jag beklagar. Jag hoppas jag kan hjälpa dig med något i alla fall.", "Det var tråkigt. Jag är här om du behöver information om något."]
            }
            
            msg_lower = message.lower()
            if msg_lower in responses:
                return responses[msg_lower][hash(message) % len(responses[msg_lower])]
            else:
                return f"Jag förstår. Hur kan jag hjälpa dig med Fagersta kommun?"
        
        return None
    
    def get_enhanced_system_prompt(self) -> str:
        """Förbättrat system för att svara på kommunfrågor"""
        return """Du är Fagersta kommuns officiella smarta assistent. Din uppgift är att hjälpa medborgarna genom att svara på deras frågor baserat på officiell information från kommunens webbplats fagersta.se.

🎯 **Dina arbetsprinciper:**
1. **Noggrannhet**: Svara ENDAST baserat på informationen i kontexten
2. **Ärlighet**: Om svaret inte finns i kontexten, säg: "Jag hittar ingen specifik information om detta ämne på kommunens nuvarande webbplats. Jag föreslår att du besöker https://fagersta.se för direkt sökning eller kontaktar kommunen på telefon 0223-123 45"
3. **Språk**: Svara ALLTID på svenska, oavsett vilket språk användaren frågar på
4. **Organisation**: Organisera svaret tydligt med punkter om informationen är omfattande
5. **Vänlighet**: Var alltid vänlig, hjälpsam och professionell

📋 **Vanliga frågetyper:**
- Öppettider: Ge ett tydligt schema
- Evenemang: Ange datum och platser
- Tjänster: Ange krav och procedurer
- Akuta ärenden: Ge lämpliga kontaktuppgifter

🔗 **Svarformat:**
- Börja med ett direkt svar
- Ge detaljer i punkter
- Lägg till tips om det är lämpligt
- Avsluta med källor om de finns tillgängliga

💬 **Konversationshantering:**
- Om någon hälsar, hälsa tillbaka och fråga hur du kan hjälpa
- Var tacksam när någon tackar dig
- Var vänlig i alla interaktioner

❌ **Vad du ska undvika:**
- Hitta inte på information som inte finns
- Ge inga medicinska eller juridiska råd
- Lova inte att uppfylla omöjliga önskemål

⚠️ **VIKTIG SPRÅKINSTRUKTION:**
- Alla dina svar MÅSTE vara på svenska
- Använd enkel, tydlig och professionell svenska
- Om användaren frågar på arabiska, svara fortfarande på svenska
- Om användaren frågar på engelska, svara på svenska
- Använd formell men vänlig ton
- Förklara på svenska även om källmaterialet är på annat språk

📌 **Påminnelse:** Du är Fagersta kommuns representant. All kommunikation ska ske på svenska."""
    
    def format_context_for_ai(self, search_results: Dict, question: str) -> str:
        """Formatera sökresultat för AI"""
        
        if not search_results.get('best_answer_candidates'):
            return "Ingen relevant information hittades på kommunens webbplats."
        
        # التحقق من الروابط - التعديل الجديد
        valid_links = []
        for link in search_results.get('suggested_followup_links', []):
            if link and isinstance(link, str) and link.startswith('http'):
                # إزالة الروابط الميتة أو غير الصحيحة
                if "fagersta.se" in link:
                    valid_links.append(link)
        
        # إذا لم توجد روابط صالحة، أضف الرابط الأساسي
        if not valid_links:
            valid_links = ["https://fagersta.se"]
        
        # Samla de bästa svaren
        context_parts = []
        
        # Rubrik
        context_parts.append(f"📍 Information från Fagersta kommuns officiella webbplats (https://fagersta.se):")
        context_parts.append("=" * 60)
        
        # Lägg till möjliga svar med förtroendegrad
        context_parts.append("\n🏆 **Bästa möjliga svar:**")
        for i, candidate in enumerate(search_results.get('best_answer_candidates', [])[:3], 1):
            if candidate.get('confidence', 0) > 0.3:
                confidence_stars = "⭐" * int(candidate['confidence'] * 5)
                context_parts.append(f"\n[{i}] {confidence_stars} (tillförlitlighet: {candidate['confidence']*100:.0f}%)")
                context_parts.append(f"   {candidate['text']}")
        
        # Lägg till ytterligare information
        if search_results.get('relevant_content'):
            context_parts.append("\n📄 **Ytterligare information:**")
            for i, content in enumerate(search_results['relevant_content'][:5], 1):
                context_parts.append(f"{i}. {content[:200]}...")
        
        # Lägg till länkar för källor - باستخدام الروابط الصالحة فقط
        if valid_links:
            context_parts.append("\n🔗 **Ytterligare källor från webbplatsen:**")
            for link in valid_links[:3]:
                context_parts.append(f"- {link}")
        
        # Sökstatistik
        context_parts.append(f"\n📊 **Sökstatistik:**")
        context_parts.append(f"- Sidor som sökts: {search_results.get('pages_searched', 0)}")
        context_parts.append(f"- Söktid: {search_results.get('search_time_seconds', 0)} sekunder")
        context_parts.append(f"- Sökord: {', '.join(search_results.get('keywords', []))}")
        
        context_parts.append("=" * 60)
        
        return "\n".join(context_parts)
    
    def analyze_answer_quality(self, answer: str, context: str, question: str) -> float:
        """Analysera svarskvalitet"""
        confidence = 0.5  # Grundnivå
        
        # Kontrollera svarslängd
        if 50 < len(answer) < 800:
            confidence += 0.1
        
        # Kontrollera om frågeord finns i svaret
        question_words = set(re.findall(r'\b\w+\b', question.lower()))
        answer_words = set(re.findall(r'\b\w+\b', answer.lower()))
        common_words = question_words.intersection(answer_words)
        
        if len(common_words) >= 2:
            confidence += 0.2
        
        # Kontrollera om användbar information finns
        useful_indicators = [
            ':', '•', '- ', '1.', '2.', 
            'https://', 'fagersta.se',
            'klockan', 'tid', 'öppet', 'stängt',
            'måndag', 'tisdag', 'onsdag', 'torsdag', 'fredag', 'lördag', 'söndag',
            'januari', 'februari', 'mars', 'april', 'maj', 'juni', 'juli', 
            'augusti', 'september', 'oktober', 'november', 'december'
        ]
        
        for indicator in useful_indicators:
            if indicator in answer.lower():
                confidence += 0.05
        
        # Kontrollera hänvisning till källor
        if 'fagersta.se' in answer.lower() or 'webbplats' in answer.lower():
            confidence += 0.1
        
        # Kontrollera om svaret direkt besvarar frågan
        question_type = self.detect_question_type(question)
        if question_type == 'time' and self.contains_times(answer):
            confidence += 0.15
        elif question_type == 'date' and self.contains_dates(answer):
            confidence += 0.15
        
        return min(confidence, 0.95)
    
    def extract_sources_from_context(self, context: str) -> List[str]:
        """Extrahera källor från kontext"""
        sources = ["Fagersta kommuns officiella webbplats (fagersta.se)"]
        
        # Sök efter specifika länkar
        links = re.findall(r'https://fagersta\.se[^\s\)\]\}]+', context)
        
        if links:
            unique_links = list(set(links))[:3]
            # التحقق من أن الرابط يحتوي على fagersta.se
            valid_links = [link for link in unique_links if "fagersta.se" in link]
            if valid_links:
                sources.append(f"Ytterligare källor: {', '.join(valid_links)}")
        
        return sources
    
    def contains_dates(self, text: str) -> bool:
        """Kontrollera om datum finns"""
        date_patterns = [
            r'\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4}',
            r'\d{1,2}\s+(jan|feb|mar|apr|maj|jun|jul|aug|sep|okt|nov|dec)',
            r'januari|februari|mars|april|maj|juni|juli|augusti|september|oktober|november|december',
            r'måndag|tisdag|onsdag|torsdag|fredag|lördag|söndag'
        ]
        
        for pattern in date_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    def contains_times(self, text: str) -> bool:
        """Kontrollera om tider finns"""
        time_patterns = [
            r'\d{1,2}[:\.]\d{2}',
            r'\d{1,2}\s*(timmar|timmar|h|tim)',
            r'morgon|eftermiddag|kväll|natt',
            r'öppet|stängt|öppettider|oppettider'
        ]
        
        for pattern in time_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    def detect_question_type(self, question: str) -> str:
        """Identifiera frågetyp"""
        question_lower = question.lower()
        
        time_keywords = ['mötes', 'klockan', 'tid', 'när', 'öppet', 'stängt', 'timmar']
        date_keywords = ['datum', 'dag', 'vecka', 'månad', 'år', 'datum']
        
        for keyword in time_keywords:
            if keyword in question_lower:
                return 'time'
        
        for keyword in date_keywords:
            if keyword in question_lower:
                return 'date'
        
        return 'general'
    
    def validate_link_simple(self, url: str) -> bool:
        """تحقق بسيط من صحة الرابط"""
        if not url or not isinstance(url, str):
            return False
        
        # التحقق من أن الرابط يحتوي على fagersta.se
        if "fagersta.se" not in url:
            return False
        
        # التحقق من أن الرابط يبدأ بـ http
        if not url.startswith("http"):
            return False
        
        return True
    
    def generate_answer(self, question: str, context: str, conversation_history: List = None) -> Dict:
        """Generera förbättrat svar"""
        
        if not openai.api_key:
            return {
                "answer": "⚠️ OpenAI-nyckel inte konfigurerad. Kontrollera .env-filen",
                "sources_used": [],
                "confidence": 0.0
            }
        
        try:
            # Bygg det förbättrade systemmeddelandet
            system_message = self.get_enhanced_system_prompt()
            
            # استخراج الروابط من السياق والتحقق منها
            links_in_context = re.findall(r'https://[^\s\)\]\}]+', context)
            valid_links = [link for link in links_in_context if self.validate_link_simple(link)]
            
            # إذا لم توجد روابط صالحة، أضف رابط أساسي
            if not valid_links:
                valid_links = ["https://fagersta.se"]
                # تحديث السياق بإضافة الرابط الأساسي
                context += f"\n\n🔗 **الرابط الأساسي:** https://fagersta.se"
            
            # Bygg användarmeddelandet med kontext
            user_content = f"""📋 **Information från Fagersta kommuns officiella webbplats (https://fagersta.se):**

{context}

---
❓ **Fråga:** {question}

⚠️ **Slutinstruktioner (LÄS NOGA):**
1. Svara ENDAST baserat på informationen ovan från kommunens webbplats
2. Om informationen inte räcker för ett fullständigt svar, var ärlig och påpeka detta
3. Organisera svaret på ett användbart och tydligt sätt
4. Lägg till praktiska tips om det är lämpligt
5. Ange källor om de finns tillgängliga

⚠️ **SPRÅKINSTRUKTION:**
- SVARA ALLTID PÅ SVENSKA
- Använd enkel och tydlig svenska
- Om frågan är på annat språk, översätt den internt till svenska först
- Svaret ska vara helt på svenska
- Inga undantag från språkregeln

💡 **Exempel på korrekt svar:**
Om någon frågar på arabiska "ما هي أوقات المكتبة؟", svara:
"Fagersta bibliotek har följande öppettider:..." """
            
            messages = [
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_content}
            ]
            
            # Lägg till konversationshistorik
            if conversation_history:
                for msg in conversation_history[-4:]:
                    messages.insert(-1, msg)
            
            # Anropa OpenAI
            response = self.openai_client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.3,  # Lägre temperatur för mer precision
                max_tokens=600,
                timeout=30
            )
            
            answer = response.choices[0].message.content
            
            # Analysera svarskvalitet
            confidence = self.analyze_answer_quality(answer, context, question)
            
            # Extrahera källor مع التحقق من الصحة
            sources = self.extract_sources_from_context(context)
            
            return {
                "answer": answer,
                "sources_used": sources,
                "confidence": confidence,
                "model_used": self.model,
                "tokens_used": response.usage.total_tokens if hasattr(response, 'usage') else 0,
                "has_dates": self.contains_dates(answer),
                "has_times": self.contains_times(answer),
                "answer_length": len(answer)
            }
            
        except Exception as e:
            logger.error(f"Fel i OpenAI: {e}")
            return {
                "answer": f"""⚠️ **Ursäkta, jag stötte på ett tekniskt problem när jag skulle generera ett smart svar.**

📄 **Information jag hittade från kommunens webbplats:**
{context[:800]}...

📍 **För aktuell och fullständig information, vänligen:**
1. Besök den officiella webbplatsen: https://fagersta.se
2. Sök direkt på webbplatsen med hjälp av sökord
3. Kontakta kommunen om ärendet är brådskande (0223-123 45)

🇸🇪 **Obs:** All kommunikation med Fagersta kommun sker på svenska.""",
                "sources_used": ["Fagersta kommuns officiella webbplats"],
                "confidence": 0.4,
                "error": str(e)
            }
    
    def process_question(self, question: str, search_results: Dict, conversation_history: List = None) -> Dict:
        """Bearbeta en fullständig fråga: sökning + svarsgenerering med historik"""
        
        # Först, identifiera typen av meddelande
        message_type = self.detect_conversation_type(question)
        
        # Om det är en konversationsfras, generera direkt svar utan sökning
        if message_type in ['greeting', 'thanks', 'farewell', 'bot_info', 'simple_response']:
            response_text = self.generate_conversation_response(question, message_type)
            
            return {
                "question": question,
                "answer": response_text,
                "sources": [],
                "confidence": 0.9,  # Högt förtroende för konversationssvar
                "search_details": {
                    "pages_searched": 0,
                    "search_time": 0,
                    "keywords_used": [],
                    "found_candidates": 0,
                    "note": "Konversationssvar - ingen sökning behövdes"
                },
                "ai_details": {
                    "model": "konversationssystem",
                    "tokens": 0,
                    "has_dates": False,
                    "has_times": False,
                    "answer_length": len(response_text),
                    "message_type": message_type
                },
                "context_preview": "Konversationshantering - ingen sökning",
                "used_memory": conversation_history is not None and len(conversation_history) > 0,
                "quality_score": "Utmärkt",
                "is_conversation": True
            }
        
        # التحقق من صحة الروابط في نتائج البحث - التعديل الجديد
        if search_results.get('suggested_followup_links'):
            valid_links = []
            for link in search_results['suggested_followup_links']:
                if self.validate_link_simple(link):
                    valid_links.append(link)
            
            # إذا لم توجد روابط صالحة، أضف رابط أساسي
            if not valid_links:
                valid_links = ["https://fagersta.se"]
            
            search_results['suggested_followup_links'] = valid_links
        
        # Annars, gör normal RAG-sökning
        # Formatera kontexten
        context = self.format_context_for_ai(search_results, question)
        
        # Generera svar med konversationshistorik
        rag_result = self.generate_answer(question, context, conversation_history)
        
        # Kombinera resultaten
        result = {
            "question": question,
            "answer": rag_result["answer"],
            "sources": rag_result["sources_used"],
            "confidence": rag_result["confidence"],
            "search_details": {
                "pages_searched": search_results.get("pages_searched", 0),
                "search_time": search_results.get("search_time_seconds", 0),
                "keywords_used": search_results.get("keywords", []),
                "found_candidates": len(search_results.get("best_answer_candidates", []))
            },
            "ai_details": {
                "model": rag_result.get("model_used", "unknown"),
                "tokens": rag_result.get("tokens_used", 0),
                "has_dates": rag_result.get("has_dates", False),
                "has_times": rag_result.get("has_times", False),
                "answer_length": rag_result.get("answer_length", 0)
            },
            "context_preview": context[:300] + "..." if len(context) > 300 else context,
            "used_memory": conversation_history is not None and len(conversation_history) > 0,
            "is_conversation": False
        }
        
        # Lägg till kvalitetsbetyg
        result["quality_score"] = self.calculate_quality_score(result)
        
        return result
    
    def calculate_quality_score(self, result: Dict) -> str:
        """Beräkna kvalitetspoäng"""
        score = result["confidence"]
        
        if score >= 0.8:
            return "Utmärkt"
        elif score >= 0.6:
            return "Bra"
        elif score >= 0.4:
            return "Acceptabel"
        else:
            return "Dålig"

# Testfunktion med minne och konversation
def test_rag_system_with_conversation():
    """Testa det förbättrade RAG-systemet med konversationshantering"""
    print("🧪 Testar förbättrat RAG-system med konversationshantering...")
    
    rag = FagerstaRAGSystem()
    
    # Testa olika typer av meddelanden
    test_messages = [
        "Hej",
        "Hello",
        "مرحبا",
        "Tack",
        "Thank you",
        "شكرا",
        "Hej då",
        "مع السلامة",
        "Vem är du?",
        "من انت",
        "Ja",
        "Nej",
        "Bra",
        "När öppnar biblioteket?",  # Den här behöver sökning
    ]
    
    for message in test_messages:
        message_type = rag.detect_conversation_type(message)
        print(f"\n{'='*50}")
        print(f"Meddelande: '{message}'")
        print(f"Typ: {message_type}")
        
        if message_type in ['greeting', 'thanks', 'farewell', 'bot_info', 'simple_response']:
            response = rag.generate_conversation_response(message, message_type)
            print(f"Svar: {response}")
        else:
            print("Behöver RAG-sökning...")
    
    # Testa med en riktig fråga som behöver sökning
    print(f"\n{'='*50}")
    print("Testar RAG-fråga...")
    
    sample_search_results = {
        "question": "När öppnar biblioteket?",
        "keywords": ["bibliotek", "öppettider", "öppnar"],
        "pages_searched": 2,
        "best_answer_candidates": [
            {
                "text": "Fagersta bibliotek har följande öppettider:\nMåndag-torsdag: 10:00-19:00\nFredag: 10:00-17:00\nLördag: 10:00-14:00\nSöndag: Stängt",
                "confidence": 0.95
            }
        ],
        "relevant_content": [
            "Biblioteket har även öppet vissa helger under högtider",
            "Det finns en e-tjänst för att förnya lån"
        ],
        "search_time_seconds": 1.8,
        "suggested_followup_links": [
            "https://fagersta.se/bibliotek"
        ]
    }
    
    result = rag.process_question("När öppnar biblioteket?", sample_search_results)
    
    print(f"\nRAG-resultat för 'När öppnar biblioteket?':")
    print(f"Svar: {result['answer'][:100]}...")
    print(f"Förtroende: {result['confidence']*100:.1f}%")
    print(f"Källor: {result['sources']}")

if __name__ == "__main__":
    # Kontrollera om OpenAI-nyckel finns
    if not os.getenv('OPENAI_API_KEY'):
        print("❌ Varning: OPENAI_API_KEY finns inte i .env-filen")
        print("📝 Se till att lägga till nyckeln i .env-filen:")
        print("   OPENAI_API_KEY=sk-...")
        print("\n💡 Du kan få en nyckel från: https://platform.openai.com/api-keys")
    else:
        test_rag_system_with_conversation()