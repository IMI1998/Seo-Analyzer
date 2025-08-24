import streamlit as st
import pandas as pd
from urllib.parse import urlparse, urljoin
from collections import Counter
import requests
from bs4 import BeautifulSoup
import re
import idna


with open('stopwords.txt',encoding='utf-8') as stopwords_file:
    stopwords = stopwords_file.readlines()
stopwords = [line.replace('\n', '') for line in stopwords]

st.set_page_config(page_title="SEO Keyword Analyzer", layout="wide")
# ---------------- Utility Functions ----------------
def normalize_url(url):
    parts = urlparse(url)
    hostname = idna.encode(parts.hostname).decode() if parts.hostname else ""
    return f"{parts.scheme}://{hostname}{parts.path or ''}"

def clean_text(text):
    return re.sub(r'\s+', ' ', text).strip()

def find_keywords_from_text(texts, top_n=100):
    all_text = " ".join(texts)
    words = re.findall(r'\b\w+\b', all_text.lower())
    filtered = [w for w in words if w not in stopwords and len(w) > 2]
    return Counter(filtered).most_common(top_n)

# ---------------- Section 1: Whole Site ----------------
st.header("Section 1: Whole Domain Keyword Analysis")

main_url = st.text_input("Enter Main Domain URL", "https://www.example.com")
max_pages = st.number_input("Max Pages to Crawl", min_value=1, max_value=200, value=10)

def get_internal_links(url, domain):
    try:
        r = requests.get(url, timeout=10)
        r.encoding = r.apparent_encoding
        soup = BeautifulSoup(r.text, "lxml")
        links = set()
        for a in soup.find_all("a", href=True):
            href = urljoin(url, a['href'])
            if urlparse(href).netloc == domain:
                links.add(href.split('#')[0])
        return links
    except:
        return set()

def crawl_site(base_url, limit=10):
    visited = set()
    to_visit = [base_url]
    all_texts = []

    domain = urlparse(base_url).netloc

    while to_visit and len(visited) < limit:
        url = to_visit.pop(0)
        if url in visited:
            continue
        try:
            r = requests.get(url, timeout=10)
            r.encoding = r.apparent_encoding
            soup = BeautifulSoup(r.text, "lxml")
            visited.add(url)
            # Extract all text from page
            page_text = soup.get_text(separator=" ", strip=True)
            if page_text:
                all_texts.append(page_text)
            # Add new internal links
            to_visit.extend(get_internal_links(url, domain) - visited)
        except:
            continue

    return all_texts

if st.button("Analyze Whole Site"):
    if main_url:
        try:
            with st.spinner("Crawling whole site..."):
                texts = crawl_site(main_url, limit=max_pages)
                keywords = find_keywords_from_text(texts)
                df_keywords = pd.DataFrame(keywords, columns=["Keyword", "Frequency"])
            st.subheader("Top Keywords from Whole Site")
            st.dataframe(df_keywords)
        except Exception as e:
            st.error(str(e))
    else:
        st.error("Please enter a valid domain URL.")

# ---------------- Section 2: Specific Page ----------------
st.header("Section 2: Specific Page Text Extraction & Keywords")

import streamlit as st
import requests
from bs4 import BeautifulSoup
from collections import Counter
import re
import io
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

def get_page_content(url):
    """
    دریافت محتوای HTML از یک URL با استفاده از Selenium برای صفحات JavaScript-Rendered
    """
    try:
        # تنظیمات برای اجرای مرورگر کروم به صورت Headless (بدون رابط کاربری)
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        
        # استفاده از WebDriverManager برای دانلود خودکار درایور (اختیاری ولی توصیه می‌شود)
        # اگر از WebDriverManager استفاده نمی‌کنید، باید مسیر chromedriver را دستی بدهید
        # driver = webdriver.Chrome(options=chrome_options, service=Service('/path/to/your/chromedriver'))
        # با WebDriverManager
        from webdriver_manager.chrome import ChromeDriverManager
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        driver.get(url)
        time.sleep(5)  # صبر برای بارگذاری کامل صفحه
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        driver.quit()
        return soup, None

    except Exception as e:
        return None, f"خطا در برقراری ارتباط با وب‌سایت یا بارگذاری صفحه: {e}"

def analyze_seo(soup):
    """
    تحلیل سئو و استخراج اطلاعات
    """
    if soup is None:
        return None

    results = {}

    # استخراج عنوان، توضیحات و کلمات کلیدی
    title_tag = soup.find('title')
    results['title'] = title_tag.text if title_tag else 'یافت نشد'
    
    meta_desc = soup.find('meta', attrs={'name': 'description'})
    results['description'] = meta_desc['content'] if meta_desc else 'یافت نشد'
    
    meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
    results['keywords'] = meta_keywords['content'] if meta_keywords else 'یافت نشد'

    # استخراج متن تمام div ها از تگ article
    p_tag = []
    p_tags = soup.find_all('p')
    for p_tag in p_tags:
        p = p_tag.get_text().strip("True")
        p_tag.append(p)
                                        
    results['p_texes'] = p_tag
    

    # استخراج متن تگ‌های H1 تا H7
    header_texts = {}
    for i in range(1, 8):
        header_tag = f'h{i}'
        headers = [h.text.strip() for h in soup.find_all(header_tag) if h.text.strip()]
        header_texts[header_tag.upper()] = headers
    results['headers'] = header_texts

    # استخراج متن alt تصاویر
    img_alts = [img.get('alt', 'بدون متن alt') for img in soup.find_all('img')]
    results['image_alts'] = img_alts

    # استخراج کلمات پرتکرار
    text = soup.get_text()
    words = re.findall(r'\b\w+\b', text.lower())
    filtered_words = [word for word in words if word not in stopwords and len(word) > 2]
    word_counts = Counter(filtered_words)
    results['frequent_words'] = word_counts.most_common(20)

    return results

def create_pdf(url, results):
    """
    ساخت فایل PDF با اطلاعات کامل تحلیل سئو
    """
    # این تابع بدون تغییر است و از همان کدهای قبلی استفاده می‌کند
    # (کد اینجا حذف شده برای کوتاهی)
    pass
    
# رابط کاربری Streamlit (بدون تغییر)

st.write(" Enter the specific url 🔍")

url = st.text_input("Specific link with https://)")

if url:
    if st.button("Analyze specific url "):
        with st.spinner('wait for seconds '):
            soup, error_message = get_page_content(url)
            
            if error_message:
                st.error(error_message)
            else:
                try:
                    results = analyze_seo(soup)
                    st.write(results)
                    if not results:
                        st.error("خطا در تحلیل اطلاعات. ممکن است ساختار وب‌سایت نامناسب باشد.")
                    else:
                        st.success("تحلیل با موفقیت انجام شد! 🎉")
                        # نمایش نتایج و دکمه دانلود PDF
                        # ...
                except Exception as e:
                    st.error(f"خطایی در زمان تحلیل رخ داد: {e}")