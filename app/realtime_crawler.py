import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re
import time
from typing import List, Dict, Tuple
import logging
from collections import deque

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ✅ إذا True: يشتغل quick_test بدون زحف حقيقي
use_quick_test = False


class RealTimeFagerstaCrawler:
    """زاحف يعمل في الوقت الفعلي للبحث في الموقع عند الطلب"""

    def __init__(self):
        self.base_url = "https://fagersta.se"

        # ============ روابط مباشرة للمواضيع الشائعة ============
        # ✅ تم تحديث روابط simhallen للروابط الصحيحة الحالية
        self.direct_links = {
            # النفايات والتنظيف
            'soporna': [
                'https://fagersta.se/avfall-och-atervinning',
                'https://fagersta.se/boende-och-miljo/avfall-och-atervinning',
                'https://fagersta.se/tjanster/avfall-och-atervinning'
            ],
            'avfall': [
                'https://fagersta.se/avfall-och-atervinning',
                'https://fagersta.se/boende-och-miljo/avfall-och-atervinning'
            ],
            'sophämtning': [
                'https://fagersta.se/avfall-och-atervinning',
                'https://fagersta.se/boende-och-miljo/avfall-och-atervinning'
            ],
            'återvinning': [
                'https://fagersta.se/avfall-och-atervinning',
                'https://fagersta.se/boende-och-miljo/avfall-och-atervinning'
            ],

            # المكتبة والكتب
            'bibliotek': [
                'https://fagersta.se/bibliotek',
                'https://fagersta.se/kultur-och-fritid/bibliotek',
                'https://fagersta.se/bibliotek/oppettider-och-kontakt'
            ],
            'böcker': [
                'https://fagersta.se/bibliotek',
                'https://fagersta.se/kultur-och-fritid/bibliotek'
            ],
            'låna': [
                'https://fagersta.se/bibliotek',
                'https://fagersta.se/bibliotek/lana-och-fornya'
            ],

            # المسبح والسباحة (✅ تحديث)
            'simhallen': [
                'https://fagersta.se/uppleva--gora/idrottshallar-lokaler-och-anlaggningar/fagerstahallen/simhall',
                'https://fagersta.se/uppleva--gora/idrottshallar-lokaler-och-anlaggningar/fagerstahallen/oppettider-och-kontakt-fagerstahallen'
            ],
            'simning': [
                'https://fagersta.se/uppleva--gora/idrottshallar-lokaler-och-anlaggningar/fagerstahallen/simhall'
            ],
            'bad': [
                'https://fagersta.se/uppleva--gora/idrottshallar-lokaler-och-anlaggningar/fagerstahallen/simhall'
            ],

            # المستندات والتسجيل
            'dokument': [
                'https://fagersta.se/blanketter-och-ansokningar',
                'https://fagersta.se/tjanster/blanketter-och-ansokningar'
            ],
            'blankett': [
                'https://fagersta.se/blanketter-och-ansokningar',
                'https://fagersta.se/tjanster/blanketter-och-ansokningar'
            ],
            'ansökan': [
                'https://fagersta.se/blanketter-och-ansokningar',
                'https://fagersta.se/tjanster/blanketter-och-ansokningar'
            ],
            'registrera': [
                'https://fagersta.se/folkbokforing',
                'https://fagersta.se/tjanster/folkbokforing'
            ],

            # المساعدات المالية
            'ekonomiskt': [
                'https://fagersta.se/ekonomiskt-bistand',
                'https://fagersta.se/omsorg-och-stod/ekonomiskt-bistand'
            ],
            'bistånd': [
                'https://fagersta.se/ekonomiskt-bistand',
                'https://fagersta.se/omsorg-och-stod/ekonomiskt-bistand'
            ],
            'bidrag': [
                'https://fagersta.se/bidrag-och-ersattningar',
                'https://fagersta.se/omsorg-och-stod/bidrag-och-ersattningar'
            ],

            # المواصلات والنقل
            'färdtjänst': [
                'https://fagersta.se/fardtjanst',
                'https://fagersta.se/trafik-och-transport/fardtjanst'
            ],
            'transport': [
                'https://fagersta.se/trafik-och-transport',
                'https://fagersta.se/trafik-och-transport/kollektivtrafik'
            ],

            # المولود الجديد
            'nyfött': [
                'https://fagersta.se/barn-och-utbildning/nyfott-barn',
                'https://fagersta.se/vard-och-omsorg/nyfott-barn'
            ],
            'barn': [
                'https://fagersta.se/barn-och-utbildning',
                'https://fagersta.se/vard-och-omsorg/barn-och-ungdom'
            ],

            # المدارس والتعليم
            'skola': [
                'https://fagersta.se/skola',
                'https://fagersta.se/barn-och-utbildning/skola'
            ],
            'förskola': [
                'https://fagersta.se/forskola',
                'https://fagersta.se/barn-och-utbildning/forskola'
            ],
            'utbildning': [
                'https://fagersta.se/utbildning',
                'https://fagersta.se/barn-och-utbildning/utbildning'
            ],

            # الصحة والرعاية
            'vård': [
                'https://fagersta.se/halsa-och-vard',
                'https://fagersta.se/vard-och-omsorg/halsa-och-vard'
            ],
            'hälsa': [
                'https://fagersta.se/halsa-och-vard',
                'https://fagersta.se/vard-och-omsorg/halsa-och-vard'
            ],

            # الثقافة والترفيه
            'kultur': [
                'https://fagersta.se/kultur-och-fritid',
                'https://fagersta.se/kultur-och-fritid/kultur'
            ],
            'fritid': [
                'https://fagersta.se/kultur-och-fritid',
                'https://fagersta.se/kultur-och-fritid/fritid'
            ],
            'aktiviteter': [
                'https://fagersta.se/aktiviteter',
                'https://fagersta.se/kultur-och-fritid/aktiviteter'
            ],

            # السكن والبيئة
            'boende': [
                'https://fagersta.se/boende-och-miljo',
                'https://fagersta.se/boende-och-miljo/boende'
            ],
            'miljö': [
                'https://fagersta.se/boende-och-miljo',
                'https://fagersta.se/boende-och-miljo/miljo'
            ],

            # الرياضة
            'idrott': [
                'https://fagersta.se/idrott-och-fritid',
                'https://fagersta.se/kultur-och-fritid/idrott'
            ],
            'sport': [
                'https://fagersta.se/idrott-och-fritid',
                'https://fagersta.se/kultur-och-fritid/idrott'
            ],

            # العمل والوظائف
            'jobb': [
                'https://fagersta.se/jobb-och-karriar',
                'https://fagersta.se/arbete-och-foretagande/jobb-och-karriar'
            ],
            'arbete': [
                'https://fagersta.se/arbete-och-foretagande',
                'https://fagersta.se/arbete-och-foretagande/arbete'
            ],

            # الأعمال والشركات
            'företag': [
                'https://fagersta.se/arbete-och-foretagande',
                'https://fagersta.se/arbete-och-foretagande/foretagande'
            ],

            # الاتصال والمعلومات
            'kontakt': [
                'https://fagersta.se/kontakt',
                'https://fagersta.se/om-kommunen/kontakt'
            ],
            'information': [
                'https://fagersta.se/om-kommunen',
                'https://fagersta.se/om-kommunen/information'
            ]
        }
        # ============ نهاية الروابط المباشرة ============

        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'sv-SE,sv;q=0.9,en-US;q=0.8,en;q=0.7,ar;q=0.6',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        self.session.verify = True
        self.timeout = 15
        self.max_pages_to_search = 15
        self.max_depth = 4
        self.timeout_per_page = 8

    # ✅✅✅ تعديل مهم: التحقق ما عاد يعتمد على HEAD فقط ولا يشترط 200 فقط
    def validate_link(self, url: str) -> bool:
        """تحقق مما إذا كان الرابط يعمل فعليًا (يتعامل مع redirects وHEAD غير المدعوم)."""
        try:
            # جرّب HEAD أولًا (أسرع)
            r = self.session.head(url, timeout=5, allow_redirects=True)
            if 200 <= r.status_code < 400:
                return True

            # إذا HEAD فشل (403/405…)، جرّب GET خفيف
            r = self.session.get(url, timeout=8, allow_redirects=True, stream=True)
            r.close()
            return 200 <= r.status_code < 400

        except requests.RequestException:
            return False

    def get_direct_links_for_question(self, question: str) -> List[str]:
        """الحصول على روابط مباشرة للسؤال"""
        question_lower = question.lower()
        direct_links: List[str] = []

        # البحث عن كلمات مفتاحية في السؤال
        for keyword, links in self.direct_links.items():
            if keyword in question_lower:
                direct_links.extend(links)

        # إزالة التكرار
        unique_links = list(set(direct_links))

        # التحقق من صحة الروابط
        valid_links: List[str] = []
        for link in unique_links:
            if self.validate_link(link):
                valid_links.append(link)
            else:
                logger.warning(f"⚠️ رابط غير صالح: {link}")

        return valid_links[:5]  # أول 5 روابط صالحة فقط

    def search_for_answer(self, question: str, max_pages: int = 10) -> Dict:
        """البحث عن إجابة لسؤال محدد عبر الزحف الديناميكي"""
        logger.info(f"🔍 بدء البحث عن: '{question[:50]}...'")

        # وضع الاختبار السريع
        if use_quick_test:
            logger.info("🚀 استخدام وضع الاختبار السريع (بيانات تجريبية)")
            test_data = quick_test()

            # التأكد من أن الروابط صالحة
            valid_links = []
            for link in test_data["suggested_followup_links"]:
                if self.validate_link(link):
                    valid_links.append(link)
                else:
                    valid_links.append("https://fagersta.se")
            test_data["suggested_followup_links"] = valid_links
            return test_data

        default_result = {
            "question": question,
            "keywords": [],
            "pages_searched": 0,
            "relevant_content": [],
            "best_answer_candidates": [],
            "search_time_seconds": 0,
            "suggested_followup_links": []
        }

        try:
            # 1) روابط مباشرة
            direct_links = self.get_direct_links_for_question(question)

            if direct_links:
                logger.info(f"🔗 وجدت {len(direct_links)} روابط مباشرة للموضوع")

                start_time = time.time()
                found_data = self.crawl_direct_links(question, direct_links)
                search_time = time.time() - start_time

                # إذا المحتوى قليل، أكمل crawl ذكي
                if len(found_data.get("content", [])) < 3 and len(found_data.get("candidates", [])) < 1:
                    logger.info("⚠️ الروابط المباشرة لم تعط محتوى كافٍ، استمرار بالزحف العادي")
                    keywords = self.extract_keywords(question)
                    additional_data = self.intelligent_crawl(question, keywords, max_pages // 2)

                    found_data["pages"].extend(additional_data.get("pages", []))
                    found_data["content"].extend(additional_data.get("content", []))
                    found_data["candidates"].extend(additional_data.get("candidates", []))
                    found_data["links"].extend(additional_data.get("links", []))
            else:
                logger.info("ℹ️ لم توجد روابط مباشرة، استخدام الزحف العادي")
                keywords = self.extract_keywords(question)
                logger.info(f"الكلمات المفتاحية: {keywords}")

                start_time = time.time()
                found_data = self.intelligent_crawl(question, keywords, max_pages)
                search_time = time.time() - start_time

            # تحقق نهائي من الروابط قبل الإرجاع
            valid_links = []
            for link in found_data.get("links", []):
                if self.validate_link(link):
                    valid_links.append(link)

            # إضافة الروابط المباشرة (إن وجدت)
            if direct_links:
                valid_links = direct_links + valid_links

            valid_links = list(set(valid_links))
            if not valid_links:
                valid_links = ["https://fagersta.se"]

            candidates = found_data.get("candidates", [])
            candidates.sort(key=lambda x: x.get("confidence", 0), reverse=True)

            return {
                "question": question,
                "keywords": self.extract_keywords(question),
                "pages_searched": len(found_data.get("pages", [])),
                "relevant_content": found_data.get("content", []),
                "best_answer_candidates": candidates[:5],
                "search_time_seconds": round(search_time, 2),
                "suggested_followup_links": valid_links[:5]
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"❌ خطأ في الاتصال: {e}")
            default_result["error"] = f"خطأ اتصال: {str(e)}"
            default_result["suggested_followup_links"] = ["https://fagersta.se"]
            return default_result

        except Exception as e:
            logger.error(f"❌ خطأ غير متوقع: {e}")
            import traceback
            logger.error(traceback.format_exc())
            default_result["error"] = f"خطأ عام: {str(e)}"
            default_result["suggested_followup_links"] = ["https://fagersta.se"]
            return default_result

    def crawl_direct_links(self, question: str, direct_links: List[str]) -> Dict:
        """الزحف من الروابط المباشرة"""
        content_fragments: List[str] = []
        answer_candidates: List[Dict] = []
        pages_checked: List[Dict] = []

        for link in direct_links[:3]:
            try:
                logger.info(f"🔗 زحف الرابط المباشر: {link}")

                response = self.session.get(link, timeout=self.timeout_per_page, allow_redirects=True)
                if response.status_code != 200:
                    continue

                soup = BeautifulSoup(response.content, 'html.parser')

                pages_checked.append({
                    "url": link,
                    "relevance": 0.9,
                    "title": soup.find('title').get_text()[:100] if soup.find('title') else "",
                    "snippet": soup.get_text()[:200] + "..."
                })

                page_text = soup.get_text()

                if len(page_text) > 500:
                    content_fragments.append(page_text[:500] + "...")
                else:
                    content_fragments.append(page_text)

                for paragraph in soup.find_all('p'):
                    p_text = paragraph.get_text().strip()
                    if len(p_text) > 50:
                        content_fragments.append(p_text[:300])

                for list_item in soup.find_all('li'):
                    li_text = list_item.get_text().strip()
                    if len(li_text) > 20:
                        content_fragments.append(f"• {li_text}")

                for fragment in content_fragments[-10:]:
                    if len(fragment) > 30:
                        confidence = 0.7

                        question_words = set(re.findall(r'\b\w+\b', question.lower()))
                        fragment_words = set(re.findall(r'\b\w+\b', fragment.lower()))
                        common_words = question_words.intersection(fragment_words)

                        if len(common_words) >= 1:
                            confidence += 0.2

                        answer_candidates.append({
                            "text": fragment,
                            "confidence": round(min(confidence, 1.0), 2),
                            "source": "direct_link",
                            "url": link
                        })

                time.sleep(0.3)

            except Exception as e:
                logger.warning(f"خطأ في الرابط المباشر {link}: {e}")
                continue

        return {
            "pages": pages_checked,
            "content": content_fragments[:15],
            "candidates": answer_candidates,
            "links": direct_links[:3]
        }

    # ✅✅✅ تعديل صغير: دعم أسئلة "متى يفتح؟" بإضافة öppettider/öppet
    def extract_keywords(self, question: str) -> List[str]:
        """استخراج الكلمات المفتاحية من السؤال"""
        question_lower = question.lower()
        keywords: List[str] = []

        for keyword in self.direct_links.keys():
            if keyword in question_lower:
                keywords.append(keyword)

        if not keywords:
            text = re.sub(r'[^\w\s]', ' ', question_lower)
            words = text.split()

            stop_words = {
                'hur', 'var', 'när', 'vad', 'vilka', 'är', 'och', 'för',
                'på', 'med', 'som', 'att', 'kan', 'ska', 'mig', 'dig',
                'mitt', 'min', 'ditt', 'din', 'hans', 'hennes'
            }

            keywords = [w for w in words if len(w) > 2 and w not in stop_words]

        # إذا السؤال عن فتح/وقت
        if any(w in question_lower for w in ['öppnar', 'öppet', 'öppettider', 'när']):
            keywords.extend(['öppettider', 'öppet'])

        keywords.extend(['fagersta', 'kommun', 'information'])

        unique_keywords = list(set(keywords))
        final_keywords = [kw for kw in unique_keywords if len(kw) > 2]

        if not final_keywords:
            final_keywords = ['fagersta', 'kommun', 'information']

        logger.info(f"🔑 الكلمات المفتاحية: {final_keywords}")
        return final_keywords

    def intelligent_crawl(self, question: str, keywords: List[str], max_pages: int) -> Dict:
        """زحف ذكي يركز على الصفحات التي قد تحتوي على الإجابة"""
        visited = set()
        to_visit = deque([(self.base_url, 0)])  # (url, depth)
        relevant_pages = []
        content_fragments: List[str] = []
        answer_candidates: List[Dict] = []
        useful_links: List[str] = []

        pages_checked = 0

        while to_visit and pages_checked < max_pages:
            current_url, depth = to_visit.popleft()

            if current_url in visited or depth > self.max_depth:
                continue

            try:
                response = self.session.get(current_url, timeout=self.timeout_per_page, allow_redirects=True)
                if response.status_code != 200:
                    continue

                soup = BeautifulSoup(response.content, 'html.parser')

                page_relevance, page_data = self.analyze_page_relevance(
                    soup, current_url, question, keywords
                )

                visited.add(current_url)
                pages_checked += 1

                if page_relevance > 0.3:
                    relevant_pages.append({
                        "url": current_url,
                        "relevance": page_relevance,
                        "title": page_data.get("title", "")[:100],
                        "snippet": page_data.get("snippet", "")[:200]
                    })

                    relevant_content = self.extract_relevant_content(soup, keywords)
                    if relevant_content:
                        content_fragments.extend(relevant_content)

                        candidates = self.extract_answer_candidates(relevant_content, question)
                        answer_candidates.extend(candidates)

                    new_links = self.find_relevant_links(soup, current_url, keywords)
                    for link, link_relevance in new_links:
                        if link not in visited and link not in [u for u, _ in to_visit]:
                            to_visit.append((link, depth + 1))
                            if link_relevance > 0.5:
                                useful_links.append(link)

                elif depth < 2 and pages_checked % 3 == 0:
                    some_links = self.get_some_links(soup, current_url)
                    for link in some_links[:3]:
                        if link not in visited:
                            to_visit.append((link, depth + 1))

                time.sleep(0.5)

            except Exception as e:
                logger.warning(f"خطأ في {current_url}: {e}")
                continue

        answer_candidates.sort(key=lambda x: x.get("confidence", 0), reverse=True)

        valid_links: List[str] = []
        for link in useful_links:
            if self.validate_link(link):
                valid_links.append(link)

        return {
            "pages": relevant_pages,
            "content": content_fragments[:10],
            "candidates": answer_candidates[:5],
            "links": list(set(valid_links))[:5]
        }

    def analyze_page_relevance(self, soup: BeautifulSoup, url: str,
                               question: str, keywords: List[str]) -> Tuple[float, Dict]:
        """تحليل مدى صلة الصفحة بالسؤال"""
        page_text = soup.get_text().lower()
        relevance_score = 0.0

        title = soup.find('title')
        title_text = title.get_text().lower() if title else ""

        for keyword in keywords:
            if keyword in title_text:
                relevance_score += 0.3
            if keyword in page_text:
                relevance_score += 0.1

        for heading in soup.find_all(['h1', 'h2', 'h3']):
            heading_text = heading.get_text().lower()
            for keyword in keywords:
                if keyword in heading_text:
                    relevance_score += 0.2

        special_pages = {
            'faq': 0.4,
            'frågor': 0.4,
            'vanliga': 0.4,
            'information': 0.3,
            'tjänster': 0.3,
            'service': 0.3,
            'öppettider': 0.5,
            'tid': 0.3,
            'avfall': 0.6,
            'sophämtning': 0.6,
            'bibliotek': 0.5,
            'simhall': 0.5,
            'fagerstahallen': 0.5,
            'bistånd': 0.5,
            'färdtjänst': 0.5
        }

        for page_type, bonus in special_pages.items():
            if page_type in url.lower() or page_type in page_text:
                relevance_score += bonus

        page_data = {
            "title": title_text[:100] if title_text else "No title",
            "snippet": (page_text[:300] + "...") if len(page_text) > 300 else page_text
        }

        return min(relevance_score, 1.0), page_data

    def extract_relevant_content(self, soup: BeautifulSoup, keywords: List[str]) -> List[str]:
        """استخراج المحتوى ذو الصلة بالكلمات المفتاحية"""
        relevant_content: List[str] = []

        for paragraph in soup.find_all('p'):
            p_text = paragraph.get_text().strip()
            if len(p_text) > 30:
                p_lower = p_text.lower()
                keyword_count = sum(1 for kw in keywords if kw in p_lower)
                if keyword_count > 0:
                    relevant_content.append(p_text[:500])

        for list_item in soup.find_all('li'):
            li_text = list_item.get_text().strip()
            if len(li_text) > 10:
                li_lower = li_text.lower()
                if any(kw in li_lower for kw in keywords):
                    relevant_content.append(f"• {li_text}")

        return relevant_content

    def extract_answer_candidates(self, content_fragments: List[str], question: str) -> List[Dict]:
        """استخراج إجابات محتملة من المحتوى"""
        candidates: List[Dict] = []
        question_lower = question.lower()

        for i, fragment in enumerate(content_fragments):
            confidence = 0.0

            if 20 < len(fragment) < 500:
                confidence += 0.2

            question_words = set(re.findall(r'\b\w+\b', question_lower))
            fragment_words = set(re.findall(r'\b\w+\b', fragment.lower()))
            common_words = question_words.intersection(fragment_words)

            if len(common_words) >= 2:
                confidence += 0.3

            answer_indicators = ['är', 'är att', 'måste', 'ska', 'gäller']
            if any(indicator in fragment.lower() for indicator in answer_indicators):
                confidence += 0.2

            if re.search(r'\d{1,2}[:\.]\d{2}', fragment) or re.search(r'\d{1,2}\s*(jan|feb|mar|apr|maj|jun|jul|aug|sep|okt|nov|dec)', fragment, re.I):
                confidence += 0.3

            if 'fagersta' in fragment.lower():
                confidence += 0.2

            if confidence > 0.3:
                candidates.append({
                    "text": fragment,
                    "confidence": round(confidence, 2),
                    "source_index": i
                })

        return candidates

    def find_relevant_links(self, soup: BeautifulSoup, current_url: str,
                            keywords: List[str]) -> List[Tuple[str, float]]:
        """إيجاد روابط ذات صلة للمتابعة"""
        relevant_links: List[Tuple[str, float]] = []

        for link in soup.find_all('a', href=True):
            href = link['href']

            if (href.startswith('#') or href.startswith('mailto:') or
                    href.startswith('javascript:') or '#' in href):
                continue

            absolute_url = urljoin(current_url, href)

            if urlparse(absolute_url).netloc != urlparse(self.base_url).netloc:
                continue

            link_relevance = 0.0
            link_text = link.get_text().lower().strip()

            for keyword in keywords:
                if keyword in link_text:
                    link_relevance += 0.3
                if keyword in absolute_url.lower():
                    link_relevance += 0.4

            useful_pages = {
                'faq': 0.5, 'information': 0.4, 'service': 0.4,
                'tid': 0.5, 'öppet': 0.5, 'öppettider': 0.6, 'frågor': 0.5,
                'vanliga': 0.5, 'hjälp': 0.4,
                'avfall': 0.6, 'sophämtning': 0.6, 'återvinning': 0.6,
                'bibliotek': 0.5, 'simhall': 0.5, 'fagerstahallen': 0.5,
                'bistånd': 0.5, 'färdtjänst': 0.5
            }

            for page, bonus in useful_pages.items():
                if page in absolute_url.lower():
                    link_relevance += bonus

            if link_relevance > 0.2:
                relevant_links.append((absolute_url, min(link_relevance, 1.0)))

        return relevant_links

    def get_some_links(self, soup: BeautifulSoup, current_url: str) -> List[str]:
        """الحصول على بعض الروابط للاستمرار في الزحف"""
        links: List[str] = []

        for link in soup.find_all('a', href=True):
            href = link['href']

            if href and not href.startswith(('#', 'mailto:', 'javascript:')):
                absolute_url = urljoin(current_url, href)
                if urlparse(absolute_url).netloc == urlparse(self.base_url).netloc:
                    links.append(absolute_url)

        return list(set(links))[:10]


def quick_test():
    """اختبار سريع بدون زحف حقيقي"""
    print("🧪 اختبار سريع لنظام الزحف...")

    sample_answer = """
    Fagersta kommun - Avfall och återvinning

    Sophämtning sker enligt följande schema:
    • Måndag: Område A och B
    • Tisdag: Område C och D
    • Onsdag: Område E och F
    • Torsdag: Område G och H
    • Fredag: Extra insamling

    För mer information: https://fagersta.se/avfall-och-atervinning
    """

    return {
        "question": "När hämtas soporna i mitt område?",
        "keywords": ["soporna", "avfall", "sophämtning"],
        "pages_searched": 3,
        "relevant_content": [sample_answer[:200] + "..."],
        "best_answer_candidates": [
            {"text": sample_answer, "confidence": 0.85, "source_index": 0}
        ],
        "search_time_seconds": 1.5,
        "suggested_followup_links": [
            "https://fagersta.se/avfall-och-atervinning",
            "https://fagersta.se"
        ]
    }


def test_real_crawling():
    """اختبار الزحف الحقيقي"""
    print("🔍 تجربة الزحف الحقيقي...")
    print("=" * 60)

    crawler = RealTimeFagerstaCrawler()

    test_questions = [
        "När hämtas soporna i mitt område?",
        "När öppnar biblioteket?",
        "Vilka dokument behövs för att registrera ett nyfött barn?",
        "Ekonomiskt bistånd - Ansökan",
        "Färdtjänst - Ansökan",
        "När öppnar simhallen?"
    ]

    for question in test_questions[:6]:
        print(f"\n🧪 اختبار السؤال: '{question}'")

        result = crawler.search_for_answer(question, max_pages=5)

        print("📊 النتائج:")
        print(f"- صفحات تم زحفها: {result['pages_searched']}")
        print(f"- روابط مقترحة: {result['suggested_followup_links']}")
        print(f"- محتوى ذو صلة: {len(result['relevant_content'])} فقرة")

        if result.get('best_answer_candidates'):
            print(f"- أفضل إجابة (مقتطف): {result['best_answer_candidates'][0]['text'][:180]}...")

        if result.get("error"):
            print(f"- خطأ: {result['error']}")

        print("-" * 40)

    print("=" * 60)
    print("✅ تم اختبار نظام الزحف!")


if __name__ == "__main__":
    test_real_crawling()
