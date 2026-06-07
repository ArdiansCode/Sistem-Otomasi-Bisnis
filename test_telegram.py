import config
import requests
import json

def send_telegram_notification_test(message):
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
        print(f"Telegram API response status: {res.status_code}")
        print(f"Telegram API response body: {res.text}")
        return res.status_code == 200
    except Exception as e:
        print(f"Error mengirim notifikasi Telegram: {e}")
        return False

if __name__ == "__main__":
    print("Menguji notifikasi Telegram...")
    test_message = "Ini adalah pesan uji dari OpenClaw! Jika Anda melihat ini, konfigurasi Telegram Anda berhasil."
    success = send_telegram_notification_test(test_message)
    if success:
        print("Pesan uji Telegram berhasil dikirim!")
    else:
        print("Pesan uji Telegram GAGAL dikirim. Periksa token bot dan ID chat Anda.")
