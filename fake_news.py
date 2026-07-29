import os
import re
import requests
from bs4 import BeautifulSoup
import streamlit as st
from groq import Groq

# =========================================================
# 🔑 ضع مفتاح Groq الخاص بك هنا مباشرة بين التنصيص:
# =========================================================
MY_GROQ_API_KEY = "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"

# ---------------------------------------------------------
# 1. إعداد الصفحة والتصميم الرئيسي
# ---------------------------------------------------------
st.set_page_config(
    page_title="نظام اكتشاف الأخبار الكاذبة",
    page_icon="🤖",
    layout="centered"
)

st.title("🤖 نظام اكتشاف الأخبار الكاذبة (Fake News Detector)")
st.markdown("اختر نوع المدخل من التبويبات أدناه للحصول على تحليل دقيق ومصداقية فورية.")

# ---------------------------------------------------------
# 2. دالة جلب محتوى الـ URL مع تجاوز حظر المنصات (تويتر وغيره)
# ---------------------------------------------------------
def fetch_url_content(url):
    try:
        # استخدام هيدر متصفح حقيقي لتفادي الحظر
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'ar,en-US;q=0.9,en;q=0.8'
        }
        response = requests.get(url, headers=headers, timeout=6)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # حذف السكربتات والتصاميم الزائدة
            for script in soup(["script", "style", "header", "footer", "nav"]):
                script.extract()
                
            paragraphs = soup.find_all(['p', 'h1', 'h2', 'article'])
            text = ' '.join([p.get_text().strip() for p in paragraphs])
            
            # فلترة صفحات تسجيل دخول تويتر/X المضللة
            if "twitter.com" in url or "x.com" in url:
                if "Sign in" in text or "Log in" in text or "تجميع الأحداث" in text:
                    return None # إجبار الكود على عدم اعتماد نص صفحة تسجيل الدخول
            
            return text if len(text) > 40 else None
    except Exception:
        pass
    return None

# ---------------------------------------------------------
# 3. دالة التحليل المتقدمة باستخدام Groq
# ---------------------------------------------------------
def analyze_news(input_type, content, client):
    if input_type == "url":
        extracted_text = fetch_url_content(content)
        if extracted_text:
            context_prompt = f"المدخل: رابط خبر (URL)\nالرابط: {content}\nالنص المستخرج حقيقة من الصفحة:\n{extracted_text}"
        else:
            context_prompt = f"المدخل: رابط خبر (URL) مغلق أو من منصة محمية (مثل تويتر/X).\nالرابط المطلوب تحليله: {content}\n(تنبيه للمحلل: يتعذر جلب النص الداخلي مباشرة من التغريدة بسبب الحماية، يرجى الاستدلال والتحليل الذكي من الكلمات والموضوع الوارد في هيكل الرابط والعنوان)."
    else:
        context_prompt = f"المدخل: نص خبر/موضوع مكتوب مباشرة من المستخدم.\nالنص المدخل:\n{content}"

    system_instruction = """
    أنت خبير صحفي ومحلل بيانات متقدم متخصص في كشف الأخبار الكاذبة والمضللة.
    قواعد صارمة للرد:
    1. اكتب باللغة العربية الفصحى السليمة، الواضحة، والراقية جداً.
    2. يُمنع منعاً باتاً القول بأن الرابط عبارة عن (دعوة للاشتراك في تويتر أو صفحة تسجيل دخول).
    3. إذا كان الرابط لتغريدة أو خبر، قم بتحليل موضوع الخبر المفترض فيها بذكاء ومنطق صحفي.
    4. قدم تحليلاً منطقياً وعميقاً ومفيداً جداً بعيداً عن الردود السطحية.
    """

    prompt = f"""
    {context_prompt}

    قم بتقديم تحليل متكامل وعميق باتباع التنسيق التالي بدقة:

    📌 **1. ملخص الخبر والموضوع الرئيسي:**
    (لخص الموضوع المطروح بوضوح واختصار شديد).

    🔍 **2. نتيجة التقييم والمصداقية:**
    - **التصنيف:** [🟢 خبر موثوق / Real] أو [🔴 خبر كاذب ومضلل / Fake] أو [🟡 يحتاج للتحقق / Unverified].
    - **نسبة الثقة في التقييم:** (مثال: 85%).

    🧠 **3. التحليل اللغوي والمنطقي:**
    - **صياغة النص والأسلوب:** (شرح طبيعة الأسلوب وهل هو شائعة محلية، خبر رسمي، أم ادعاء عاطفي).
    - **المصادر والأدلة:** (هل الخبر مدعوم ببيانات من جهات رسمية كأمانات المناطق/الشركات أم مجرد تناقل في الشبكات؟).
    - **مؤشرات الصدق أو الكذب:** (اذكر نقطتين منطقيتين تؤيدان النتيجة).

    💡 **4. نصيحة وتوصية للمستخدم:**
    (توجيه عملي لكيفية التأكد من هذا الخبر محلياً أو من المصادر الرسمية).
    """

    chat_completion = client.chat.completions.create(
        messages=[
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": prompt}
        ],
        model="llama-3.3-70b-versatile",
        temperature=0.2
    )
    return chat_completion.choices[0].message.content

# ---------------------------------------------------------
# 4. تقسيم الواجهة إلى جهتين (Tabs)
# ---------------------------------------------------------
tab1, tab2 = st.tabs(["🔗 تحليل عن طريق الرابط (URL)", "📝 تحليل عن طريق النص/الموضوع"])

# --- التبويب الأول: الرابط ---
with tab1:
    st.subheader("تحليل رابط موقع أو تغريدة")
    url_input = st.text_input("أدخل رابط الخبر (URL):", placeholder="https://x.com/user/status/123456 أو رابط موقع إخباري...")
    
    if st.button("🚀 تحليل الرابط", key="btn_url", use_container_width=True):
        if not MY_GROQ_API_KEY or "gsk_" not in MY_GROQ_API_KEY:
            st.error("❌ يرجى إضافة مفتاح Groq API Key الصحيح في السطر 11 من الكود.")
        elif not url_input.strip():
            st.warning("⚠️ يرجى أدخال رابط أولاً.")
        else:
            try:
                client = Groq(api_key=MY_GROQ_API_KEY)
                with st.spinner("⏳ جاري فحص الرابط واستخراج التحليل..."):
                    result = analyze_news("url", url_input, client)
                    st.success("تم التحليل بنجاح!")
                    st.markdown("---")
                    st.markdown(result)
            except Exception as e:
                st.error(f"❌ حدث خطأ أثناء الاتصال: {e}")

# --- التبويب الثاني: النص المباشر ---
with tab2:
    st.subheader("تحليل نص أو موضوع مكتوب")
    text_input = st.text_area("اكتب تفاصيل الخبر أو الموضوع هنا:", height=140, placeholder="مثال: إغلاق فرع باسكن روبنز في حي الأندلس بجدة...")
    
    if st.button("🚀 تحليل النص", key="btn_text", use_container_width=True):
        if not MY_GROQ_API_KEY or "gsk_" not in MY_GROQ_API_KEY:
            st.error("❌ يرجى إضافة مفتاح Groq API Key الصحيح في السطر 11 من الكود.")
        elif not text_input.strip():
            st.warning("⚠️ يرجى كتابة النص أو الموضوع أولاً.")
        else:
            try:
                client = Groq(api_key=MY_GROQ_API_KEY)
                with st.spinner("⏳ جاري تحليل النص والتحقق من المصداقية..."):
                    result = analyze_news("text", text_input, client)
                    st.success("تم التحليل بنجاح!")
                    st.markdown("---")
                    st.markdown(result)
            except Exception as e:
                st.error(f"❌ حدث خطأ أثناء الاتصال: {e}")