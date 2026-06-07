import csv
import os
import sys
import json
import re
import random
import time
import argparse
import requests
from playwright.sync_api import sync_playwright
import config

HISTORY_FILE = os.path.join(config.OUTPUT_DIR, "outreach_history.json")
NOTIFIED_FILE = os.path.join(config.OUTPUT_DIR, "telegram_notified.json")

# =====================================================================
# 1. HELPERS & UTILITIES
# =====================================================================

def parse_spintax(text):
    """
    Mengurai teks spintax seperti '{Halo|Permisi}' menjadi salah satu pilihan acak.
    """
    pattern = re.compile(r'\{([^{}]+)\}')
    while True:
        match = pattern.search(text)
        if not match:
            break
        options = match.group(1).split('|')
        text = text.replace(match.group(0), random.choice(options), 1)
    return text

def format_phone_number(phone):
    """
    Membersihkan nomor telepon dan memformatnya dengan kode negara '62' (Indonesia).
    """
    cleaned = re.sub(r'\D', '', phone)
    if not cleaned:
        return None
    
    if cleaned.startswith('0'):
        cleaned = '62' + cleaned[1:]
    elif cleaned.startswith('8'):
        cleaned = '62' + cleaned
        
    return cleaned

def load_json_file(file_path, default_type=dict):
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return set(data) if default_type == set else data
        except Exception:
            return default_type()
    return default_type()

def save_json_file(file_path, data):
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(list(data) if isinstance(data, set) else data, f, indent=4)
    except Exception as e:
        print(f"Gagal menyimpan file {file_path}: {e}")

def send_telegram_notification(message):
    """
    Mengirim pesan notifikasi hook ke bot Telegram pribadi.
    """
    token = config.TELEGRAM_BOT_TOKEN
    chat_id = config.TELEGRAM_CHAT_ID
    
    if token == "YOUR_TELEGRAM_BOT_TOKEN" or chat_id == "YOUR_TELEGRAM_CHAT_ID":
        print("Warning: Token Telegram / Chat ID masih default. Notifikasi dilewati.")
        return False
        
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "Markdown"
    }
    try:
        res = requests.post(url, json=payload, timeout=10)
        return res.status_code == 200
    except Exception as e:
        print(f"Error mengirim notifikasi Telegram: {e}")
        return False

# =====================================================================
# 2. INTI OTOMASI OUTREACH
# =====================================================================

class WhatsAppOutreach:
    def __init__(self, session_dir=None):
        self.session_dir = session_dir if session_dir is not None else config.WA_USER_DATA_DIR
        self.daily_limit = config.WA_DAILY_LIMIT
        self.delay_min = config.WA_DELAY_MIN
        self.delay_max = config.WA_DELAY_MAX
        self.csv_path = config.OUTPUT_FILE
        self.designs_dir = config.OUTPUT_DESIGNS_DIR
        
        # Buat folder session jika belum ada
        os.makedirs(self.session_dir, exist_ok=True)

    def scan_qr_only(self):
        """
        Membuka WhatsApp Web agar pengguna bisa memindai QR code dan menyimpan sesi.
        """
        print("=" * 60)
        print("            MEMBUKA WHATSAPP WEB UNTUK SCAN QR CODE         ")
        print("=" * 60)
        
        p = sync_playwright().start()
        try:
            context = p.chromium.launch_persistent_context(
                self.session_dir,
                headless=False,
                user_agent=config.HEADERS["User-Agent"],
                viewport={"width": 1024, "height": 768}
            )
            page = context.new_page()
            page.goto("https://web.whatsapp.com/")
            print("Silakan pindai QR Code di jendela browser yang terbuka.")
            print("Tutup jendela browser secara manual setelah Anda masuk untuk menyimpan sesi.")
            
            try:
                while not page.is_closed():
                    page.wait_for_timeout(1000)
            except Exception:
                pass
                
            print("Sesi terdeteksi telah selesai/ditutup. Menutup proses browser...")
            
            try:
                context.close()
            except Exception:
                pass
                
        finally:
            try:
                p.stop()
            except Exception:
                pass
            print("Proses browser dihentikan secara bersih. Selesai.")

    def run_outreach(self):
        """
        Menjalankan alur otomatisasi pengiriman pesan penawaran ke leads dari CSV.
        """
        print("=" * 60)
        print("            MEMULAI PROSES OUTREACH WHATSAPP WEB            ")
        print("=" * 60)
        
        if not os.path.exists(self.csv_path):
            print(f"Error: File CSV '{self.csv_path}' tidak ditemukan!")
            return
            
        leads = []
        try:
            with open(self.csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    name = row.get('Nama Usaha') or row.get('Business Name') or row.get('name')
                    phone = row.get('Nomor Telepon') or row.get('Phone') or row.get('phone')
                    if name and phone:
                        leads.append({'name': name.strip(), 'phone': phone.strip()})
        except Exception as e:
            print(f"Error membaca CSV: {e}")
            return
            
        history = load_json_file(HISTORY_FILE)
        
        targets = []
        for lead in leads:
            formatted_phone = format_phone_number(lead['phone'])
            if not formatted_phone:
                continue
            if formatted_phone in history:
                continue
            targets.append({
                'name': lead['name'],
                'phone': formatted_phone,
                'raw_phone': lead['phone']
            })
            
        if not targets:
            print("Semua target di dalam CSV sudah pernah dikontak atau tidak memiliki nomor telepon valid.")
            return

        print(f"Ditemukan {len(targets)} target baru yang akan dikirimi pesan.")
        print(f"Batasan harian pengiriman: {self.daily_limit} pesan.")
        
        targets_to_send = targets[:self.daily_limit]
        
        sent_count = 0
        with sync_playwright() as p:
            print("Membuka browser konteks persisten...")
            context = p.chromium.launch_persistent_context(
                self.session_dir,
                headless=False,
                user_agent=config.HEADERS["User-Agent"]
            )
            page = context.new_page()
            page.goto("https://web.whatsapp.com/")
            
            print("Menunggu sinkronisasi login WhatsApp Web (maksimal 60 detik)...")
            try:
                page.wait_for_selector("#side", timeout=60000)
                print("Login berhasil terverifikasi.")
            except Exception as e:
                print(f"Error: Tidak terdeteksi login. (Detail: {e})")
                print("Silakan jalankan script dengan opsi --scan terlebih dahulu untuk scan QR code.")
                context.close()
                return

            for index, target in enumerate(targets_to_send, 1):
                name = target['name']
                phone = target['phone']
                print(f"[{index}/{len(targets_to_send)}] Mengirim ke: {name} ({phone})...")
                
                clean_name = "".join([c for c in name if c.isalnum() or c in (' ', '-', '_')]).strip().replace(' ', '_')
                image_path = os.path.join(self.designs_dir, f"design_{clean_name}.png")
                
                if not os.path.exists(image_path):
                    print(f"   -> Warning: Desain gambar '{image_path}' tidak ditemukan. Mengabaikan UMKM ini.")
                    continue
                
                spintax_template = (
                    "{Halo|Permisi|Selamat siang} {kak|bos|bapak/ibu} [Nama UMKM], saya lihat di google maps usaha anda belum penya website, saya {buatkan|desainin} "
                    "draf contoh desain website untuk usaha Anda {seperti di foto ini|sesuai gambar ini} (bisa disesuaikan dengan keinginan) "
                    "agar terlihat lebih profesional. {Jika tertarik untuk dibuatkan websitenya|Kalau mau dibuatkan websitenya}, "
                    "balas '{MAU|MINAT|TERTARIK}' ya."
                )
                raw_msg = spintax_template.replace("[Nama UMKM]", name)
                message_text = parse_spintax(raw_msg)
                
                chat_url = f"https://web.whatsapp.com/send?phone={phone}"
                try:
                    page.goto(chat_url)
                    page.wait_for_timeout(4000)

                    invalid_phone = False
                    start_time = time.time()

                    while time.time() - start_time < 15:
                        ok_btn = page.locator('div[role="button"]:has-text("OK"), button:has-text("OK")')
                        if ok_btn.is_visible():
                            ok_btn.click()
                            invalid_phone = True
                            break
                        chat_input = page.locator('div[contenteditable="true"]').first
                        if chat_input.is_visible():
                            break
                        page.wait_for_timeout(500)

                    if invalid_phone:
                        print(f"   -> Nomor WA tidak terdaftar di sistem. Melewati...")
                        history[phone] = {
                            "status": "invalid_number",
                            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                        }
                        save_json_file(HISTORY_FILE, history)
                        continue

                    try:
                        page.wait_for_selector('div[contenteditable="true"]', timeout=20000)
                    except Exception:
                        print(f"   -> Kotak teks chat tidak ditemukan. Melewati...")
                        continue

                    print(f"   -> [1/4] Mengetik pesan teks...")
                    try:
                        text_box = page.locator('div[contenteditable="true"]').first
                        text_box.click()
                        page.wait_for_timeout(500)
                        text_box.fill(message_text)
                        page.wait_for_timeout(800)
                        page.keyboard.press("Enter")
                        print(f"   -> [2/4] Teks terkirim via keyboard Enter.")
                    except Exception as e:
                        print(f"   -> Gagal mengirim teks: {e}")
                        continue

                    page.wait_for_timeout(2500)

                    print(f"   -> [3/4] Mengupload gambar desain...")
                    try:
                        file_input = page.locator('input[type="file"][accept*="image"]')
                        file_input.set_input_files(image_path)
                    except Exception as e:
                        print(f"   -> Gagal menemukan input file gambar: {e}")
                        history[phone] = {
                            "status": "text_sent_only",
                            "name": name,
                            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                        }
                        save_json_file(HISTORY_FILE, history)
                        sent_count += 1
                        print(f"   -> Teks sudah terkirim. Gambar dilewati.")
                        continue

                    page.wait_for_timeout(3000)

                    print(f"   -> [4/4] Sedang menekan tombol kirim media...")
                    sent_via_button = False

                    try:
                        send_btn = page.locator(
                            'div[aria-label="Kirim"], div[aria-label="Send"], '
                            'button[aria-label="Kirim"], button[aria-label="Send"]'
                        ).first
                        if send_btn.is_visible(timeout=3000):
                            send_btn.click()
                            sent_via_button = True
                            print(f"   -> [Strategi 1] Tombol kirim via aria-label berhasil.")
                    except Exception:
                        pass

                    if not sent_via_button:
                        try:
                            send_icon = page.locator('span[data-icon="send"]').last
                            if send_icon.is_visible(timeout=3000):
                                send_icon.click()
                                sent_via_button = True
                                print(f"   -> [Strategi 2] Tombol kirim via data-icon=send berhasil.")
                        except Exception:
                            pass

                    if not sent_via_button:
                        try:
                            page.focus('div[contenteditable="true"]')
                            page.wait_for_timeout(300)
                            page.keyboard.press("Enter")
                            print(f"   -> [Strategi 3] Kirim via keyboard Enter (fallback).")
                        except Exception as e:
                            print(f"   -> Semua strategi kirim gambar gagal: {e}")

                    page.wait_for_timeout(5000)

                    history[phone] = {
                        "status": "sent",
                        "name": name,
                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                    }
                    save_json_file(HISTORY_FILE, history)
                    sent_count += 1
                    print(f"   -> Sukses! Teks & gambar terkirim ke {name}.")

                except Exception as e:
                    print(f"   -> Gagal mengirim pesan: {e}")
                    continue
                    
                if index < len(targets_to_send):
                    sleep_time = random.randint(self.delay_min, self.delay_max)
                    print(f"Waiting for {sleep_time} seconds (Anti-Banned Delay)...")
                    page.wait_for_timeout(sleep_time * 1000)

            try:
                context.close()
            except Exception:
                pass
            
        print("=" * 60)
        print(f"Outreach selesai! Total pesan sukses terkirim: {sent_count}")
        print("=" * 60)

    def start_reply_monitoring(self):
        """
        Memantau pesan masuk dari chat list secara real-time dan memicu Webhook Telegram.
        """
        print("=" * 60)
        print("             MEMULAI PEMANTAUAN BALASAN WHATSAPP            ")
        print("=" * 60)
        
        phone_mapping = {}
        if os.path.exists(self.csv_path):
            try:
                with open(self.csv_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        name = row.get('Nama Usaha') or row.get('Business Name') or row.get('name')
                        phone = row.get('Nomor Telepon') or row.get('Phone') or row.get('phone')
                        if name and phone:
                            phone_mapping[name.strip().lower()] = phone.strip()
            except Exception:
                pass

        notified_leads = load_json_file(NOTIFIED_FILE, set)

        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                self.session_dir,
                headless=False,
                args=["--disable-quic", "--enable-quic=false"],
                user_agent=config.HEADERS["User-Agent"]
            )
            page = context.new_page()
            page.goto("https://web.whatsapp.com/")
            
            print("Menunggu sinkronisasi login WhatsApp Web (maksimal 60 detik)...")
            try:
                page.wait_for_selector("#side", timeout=60000)
                print("Login terverifikasi. Sistem aktif memantau chat...")
            except Exception as e:
                print(f"Error: Gagal masuk ke WhatsApp Web. (Detail: {e})")
                context.close()
                return

            while True:
                try:
                    unread_badge = page.locator(
                        'span[aria-label*="unread"], span[aria-label*="belum dibaca"]'
                    ).first
                    
                    if unread_badge.is_visible(timeout=2000):
                        unread_badge.click()
                        page.wait_for_timeout(2000)
                        
                        header = page.locator('header[data-testid="conversation-header"]')
                        contact_name = header.locator(
                            'span[data-testid="conversation-info-header-chat-title"]'
                        ).inner_text().strip()
                        contact_name_key = contact_name.lower()
                        
                        all_msgs = page.locator('div[data-testid="msg-container"]').all()
                        if all_msgs:
                            msg_text = all_msgs[-1].inner_text().strip()
                            msg_text_lower = msg_text.lower()
                            
                            print(f"Pesan masuk baru dari '{contact_name}': \"{msg_text}\"")
                            
                            pos_keywords = ["mau", "minat", "tertarik", "berapa", "boleh", "silakan", "ok", "oke", "info"]
                            if any(kw in msg_text_lower for kw in pos_keywords):
                                if contact_name_key not in notified_leads:
                                    phone_no = phone_mapping.get(contact_name_key, "Tidak diketahui (cek WA)")
                                    
                                    alert = (
                                        f"🚨 *Bos, Pemilik {contact_name} TERTARIK!*\n\n"
                                        f"💬 Pesan: \"{msg_text}\"\n"
                                        f"📞 Nomor WA: {phone_no}\n\n"
                                        f"Silakan ambil alih chat sekarang!"
                                    )
                                    
                                    print(f"   -> Memicu hook notifikasi Telegram...")
                                    success = send_telegram_notification(alert)
                                    if success:
                                        notified_leads.add(contact_name_key)
                                        save_json_file(NOTIFIED_FILE, notified_leads)
                                        print("   -> Sukses mengirim notifikasi ke Telegram.")

                except KeyboardInterrupt:
                    break
                except Exception as e:
                    print(f"Error loop: {e}")
                
                page.wait_for_timeout(5000)

            context.close()

# =====================================================================
# 3. CLI ROUTING
# =====================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="WhatsApp Outreach & Hook Monitor")
    parser.add_argument("--scan", action="store_true", help="Scan QR Code WhatsApp Web untuk simpan sesi login")
    parser.add_argument("--send", action="store_true", help="Jalankan otomatisasi kirim proposal penawaran")
    parser.add_argument("--monitor", action="store_true", help="Jalankan looping pemantauan balasan chat (Telegram Hook)")
    
    args = parser.parse_args()
    
    outreach = WhatsAppOutreach()
    
    if args.scan:
        outreach.scan_qr_only()
    elif args.send:
        outreach.run_outreach()
    elif args.monitor:
        outreach.start_reply_monitoring()
    else:
        parser.print_help()