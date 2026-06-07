import re
from playwright.sync_api import sync_playwright
import config

class GoogleMapsScraper:
    """
    A robust scraper for Google Maps using Playwright.
    """
    def __init__(self, headless=None, slow_mo=None):
        self.headless = headless if headless is not None else config.HEADLESS
        self.slow_mo = slow_mo if slow_mo is not None else config.SLOW_MO
        self.timeout = config.TIMEOUT
        
    def scrape(self, keyword, max_results=None):
        """
        Orchestrates the scraping flow: search, scroll, extract.
        """
        max_results = max_results if max_results is not None else config.MAX_RESULTS
        leads = []
        
        print(f"Memulai Playwright (Headless: {self.headless}, SlowMo: {self.slow_mo}ms)...")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=self.slow_mo)
            context = browser.new_context(
                user_agent=config.HEADERS["User-Agent"],
                viewport={"width": 1280, "height": 800}
            )
            page = context.new_page()
            
            # Navigasi ke Google Maps search
            search_url = f"https://www.google.com/maps/search/{keyword}"
            print(f"Membuka URL pencarian: {search_url}")
            try:
                page.goto(search_url, timeout=self.timeout)
                # Tunggu hingga peta atau sidebar dimuat
                page.wait_for_timeout(3000)
            except Exception as e:
                print(f"Error saat membuka Google Maps: {e}")
                browser.close()
                return leads

            # Langkah 1: Scroll sidebar untuk memuat daftar tempat
            place_urls = self._scroll_sidebar(page, max_results)
            print(f"Daftar URL tempat berhasil dikumpulkan. Jumlah total: {len(place_urls)}")

            # Langkah 2: Iterasi setiap tempat untuk mengekstrak detail
            for index, url in enumerate(place_urls, 1):
                if index > max_results:
                    break
                print(f"[{index}/{len(place_urls)}] Mengambil data: {url}")
                try:
                    lead_data = self._scrape_place_details(page, url)
                    if lead_data:
                        leads.append(lead_data)
                        print(f"   -> Terambil: {lead_data['name']} | Telp: {lead_data['phone']} | Web: {lead_data['website']}")
                except Exception as e:
                    print(f"   -> Error saat mengambil detail tempat ke-{index}: {e}")
                    
            browser.close()
        
        return leads

    def _scroll_sidebar(self, page, max_results):
        """
        Melakukan scroll pada panel kiri Google Maps untuk menampilkan hasil lebih banyak.
        """
        print("Menelusuri daftar tempat (scrolling)...")
        feed_selector = 'div[role="feed"]'
        
        try:
            page.wait_for_selector(feed_selector, timeout=10000)
            feed = page.locator(feed_selector).first
        except Exception:
            print("Warning: Elemen 'div[role=\"feed\"]' tidak ditemukan. Menggunakan fallback scroll.")
            feed = None

        last_count = 0
        no_change_count = 0
        max_scroll_attempts = 30
        
        for attempt in range(max_scroll_attempts):
            # Mencari semua link tempat yang mengandung '/maps/place/'
            listings = page.locator('a[href*="/maps/place/"]').all()
            current_count = len(listings)
            
            if current_count >= max_results:
                print(f"Mencapai target jumlah hasil: {max_results} tempat.")
                break
                
            if current_count == last_count:
                no_change_count += 1
                if no_change_count >= 4:
                    print("Tidak ada hasil baru yang dimuat. Menghentikan scrolling.")
                    break
            else:
                no_change_count = 0
                
            last_count = current_count
            
            # Scroll menggunakan container feed jika ada
            if feed:
                try:
                    feed.evaluate("element => element.scrollBy(0, 4000)")
                except Exception:
                    if listings:
                        listings[-1].scroll_into_view_if_needed()
            else:
                if listings:
                    try:
                        listings[-1].scroll_into_view_if_needed()
                    except Exception:
                        pass
                        
            page.wait_for_timeout(1500)
            
            # Cek jika ada teks akhir pencarian
            end_detected = (
                page.locator('text="Anda telah mencapai akhir daftar"').is_visible() or
                page.locator('text="You\'ve reached the end of the list"').is_visible()
            )
            if end_detected:
                print("Telah mencapai akhir daftar Google Maps.")
                break
                
        # Dapatkan semua link unik
        listings = page.locator('a[href*="/maps/place/"]').all()
        urls = []
        for item in listings:
            try:
                url = item.get_attribute('href')
                if url and url not in urls:
                    urls.append(url)
            except Exception:
                continue
        return urls

    def _scrape_place_details(self, page, url):
        """
        Membuka URL tempat dan mengekstrak detail (Nama, Telp, Website) dengan error handling kuat.
        """
        # Arahkan halaman langsung ke URL tempat
        page.goto(url, timeout=self.timeout)
        # Tunggu hingga halaman detail tempat dimuat (biasanya h1 adalah nama usaha)
        try:
            page.wait_for_selector('h1', timeout=8000)
        except Exception:
            print("   -> Detail tempat lambat dimuat, mencoba melanjutkan...")

        # Ekstrak Nama Usaha
        name = "N/A"
        try:
            name_el = page.locator('h1').first
            if name_el and name_el.is_visible():
                name = name_el.inner_text().strip()
        except Exception as e:
            print(f"      [Error Nama] {e}")

        # Ekstrak Website dengan robust selectors
        website = ""
        try:
            # Selector utama Google Maps: authority link
            web_el = page.locator('a[data-item-id="authority"]').first
            if web_el and web_el.is_visible():
                website = web_el.get_attribute('href')
                
            # Fallback 1: Cari a tag di panel detail yang bukan domain internal google
            if not website:
                all_links = page.locator('div[role="main"] a').all()
                for link in all_links:
                    href = link.get_attribute('href')
                    if href and href.startswith('http'):
                        if not any(dom in href for dom in ['google.com', 'google.co.id', 'gstatic.com', 'ggpht.com', 'googleusercontent.com']):
                            website = href
                            break
        except Exception as e:
            print(f"      [Error Website] {e}")

        # Ekstrak Nomor Telepon
        phone = ""
        try:
            # Selector utama Google Maps: data-item-id diawali phone:tel:
            phone_el = page.locator('[data-item-id^="phone:tel:"]').first
            if phone_el and phone_el.is_visible():
                phone_attr = phone_el.get_attribute('data-item-id')
                phone = phone_attr.replace("phone:tel:", "").strip()
                
            # Fallback 1: Cek aria-label untuk kata kunci telepon
            if not phone:
                phone_aria = page.locator('[aria-label*="Telepon:"], [aria-label*="Phone:"]').first
                if phone_aria and phone_aria.is_visible():
                    label = phone_aria.get_attribute('aria-label')
                    phone = label.split(":")[-1].strip()
                    
            # Fallback 2: Regex scanner pada teks button/span di panel detail
            if not phone:
                phone_regex = re.compile(r'(\+62|0)[0-9\-\s]{8,15}')
                elements = page.locator('div[role="main"] button, div[role="main"] span').all()
                for el in elements:
                    text = el.inner_text().strip()
                    match = phone_regex.search(text)
                    if match and len(text) < 30:  # Batasi agar tidak salah memadankan teks panjang
                        phone = match.group(0).strip()
                        break
        except Exception as e:
            print(f"      [Error Telepon] {e}")

        return {
            "name": name,
            "phone": phone,
            "website": website
        }


class LeadFilter:
    """
    Module to filter lead data and save it into a CSV file.
    """
    @staticmethod
    def filter_and_save(leads, output_file):
        """
        Filter: Jika website kosong (tidak ada) dan telepon ada (tidak kosong), simpan ke CSV.
        """
        import csv
        import os

        # Filter lead yang memenuhi kriteria
        filtered_leads = []
        for lead in leads:
            name = lead.get('name', '').strip()
            phone = lead.get('phone', '').strip()
            website = lead.get('website', '').strip()

            # Kriteria: Website KOSONG dan Telepon ADA
            if not website and phone:
                filtered_leads.append({
                    "name": name,
                    "phone": phone,
                    "website": website
                })

        if not filtered_leads:
            print("Hasil filter: Tidak ada lead baru yang tanpa website dan memiliki telepon.")
            return 0

        # Cek duplikat berdasarkan Nama Usaha yang sudah ada di CSV
        existing_names = set()
        if os.path.exists(output_file):
            try:
                with open(output_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        # Mendukung header Bahasa Indonesia maupun Inggris
                        row_name = row.get('Nama Usaha') or row.get('Business Name') or row.get('name')
                        if row_name:
                            existing_names.add(row_name.strip().lower())
            except Exception as e:
                print(f"Warning: Gagal membaca data lama di CSV: {e}")

        # Tulis/tambahkan lead ke file CSV
        file_exists = os.path.exists(output_file)
        new_leads_count = 0

        try:
            with open(output_file, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                # Tulis header jika file baru dibuat
                if not file_exists or os.stat(output_file).st_size == 0:
                    writer.writerow(['Nama Usaha', 'Nomor Telepon', 'Website'])

                for lead in filtered_leads:
                    name = lead['name']
                    phone = lead['phone']
                    web = lead['website']

                    if name.lower() not in existing_names:
                        writer.writerow([name, phone, web])
                        existing_names.add(name.lower())
                        new_leads_count += 1
                        
            print(f"Selesai! Berhasil menyimpan {new_leads_count} lead baru ke {output_file}.")
        except Exception as e:
            print(f"Error saat menulis file CSV: {e}")

        return new_leads_count
