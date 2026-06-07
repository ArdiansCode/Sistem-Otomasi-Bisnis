import sys
import argparse
import config
from src.scraper import GoogleMapsScraper, LeadFilter

def main():
    parser = argparse.ArgumentParser(description="Lead Generation & Outreach (Google Maps Scraper)")
    parser.add_argument(
        "--keyword", 
        type=str, 
        default=config.DEFAULT_KEYWORD, 
        help=f"Keyword pencarian di Google Maps (default: '{config.DEFAULT_KEYWORD}')"
    )
    parser.add_argument(
        "--limit", 
        type=int, 
        default=config.MAX_RESULTS, 
        help=f"Batas maksimal hasil yang diproses (default: {config.MAX_RESULTS})"
    )
    parser.add_argument(
        "--headless", 
        action="store_true", 
        default=config.HEADLESS, 
        help="Jalankan browser tanpa GUI (headless mode)"
    )
    
    args = parser.parse_args()

    print("=" * 60)
    print("      PROYEK OTOMASI BISNIS (LEAD GENERATION & OUTREACH)      ")
    print("=" * 60)
    print(f"Keyword pencarian : {args.keyword}")
    print(f"Maksimal tempat   : {args.limit}")
    print(f"Headless Mode     : {args.headless}")
    print(f"Output File       : {config.OUTPUT_FILE}")
    print("=" * 60)

    # Inisialisasi Scraper
    scraper = GoogleMapsScraper(headless=args.headless)
    
    # Menjalankan Scraping
    print("Memulai scraping data Google Maps. Mohon tunggu...")
    raw_leads = scraper.scrape(args.keyword, max_results=args.limit)
    
    print("\n" + "=" * 60)
    print(f"Scraping selesai. Berhasil mendapatkan {len(raw_leads)} data mentah.")
    print("=" * 60)
    
    # Melakukan Filtering dan Menyimpan hasil ke CSV
    print("Menyaring dan menyimpan data UMKM ke file CSV...")
    saved_count = LeadFilter.filter_and_save(raw_leads, config.OUTPUT_FILE)
    
    print("=" * 60)
    print(f"Proses End-to-End Selesai!")
    print(f"Total data baru yang memenuhi kriteria disimpan: {saved_count}")
    print("=" * 60)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nProses dibatalkan oleh pengguna (KeyboardInterrupt).")
        sys.exit(0)
