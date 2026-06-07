import csv
import os
import sys
import config
from PIL import Image, ImageDraw, ImageFont

class ProposalBuilder:
    """
    Generates premium website proposal designs for UMKM leads using Pillow.
    Follows clean, minimalist UI/UX design principles to avoid 'AI Slop'.
    """
    def __init__(self):
        self.csv_path = config.OUTPUT_FILE
        self.output_dir = config.OUTPUT_DESIGNS_DIR
        
        # Buat folder output_designs/ jika belum ada
        os.makedirs(self.output_dir, exist_ok=True)

    def get_category_tag(self, name):
        """
        Menyimpulkan kategori UMKM secara dinamis berdasarkan kata kunci pada nama usaha.
        """
        name_lower = name.lower()
        food_keywords = [
            'restoran', 'restaurant', 'resto', 'pawon', 'warung', 'rumah makan', 
            'bakso', 'soto', 'sate', 'rm', 'cafe', 'kopi', 'coffee', 'dapur', 
            'kitchen', 'seblak', 'bakmi', 'kuliner', 'dahar', 'kue', 'roti', 'bakery'
        ]
        laundry_keywords = ['laundry', 'cuci', 'wash', 'clean']
        spa_keywords = ['spa', 'salon', 'barber', 'pangkas', 'refleksi', 'pijat', 'massage', 'aesthetic', 'klinik']
        
        if any(k in name_lower for k in food_keywords):
            return "RESTORAN & KULINER"
        elif any(k in name_lower for k in laundry_keywords):
            return "JASA LAUNDRY LOKAL"
        elif any(k in name_lower for k in spa_keywords):
            return "SPA, SALON & KECANTIKAN"
        else:
            return "USAHA MIKRO KECIL MENENGAH (UMKM)"

    def load_fonts(self):
        """
        Memuat font segoeui/arial yang premium di Windows dengan fallback yang aman.
        """
        paths_bold = [
            "C:\\Windows\\Fonts\\segoeuib.ttf",  # Segoe UI Bold
            "C:\\Windows\\Fonts\\arialbd.ttf",   # Arial Bold
            "C:\\Windows\\Fonts\\calibrib.ttf",   # Calibri Bold
        ]
        paths_reg = [
            "C:\\Windows\\Fonts\\segoeui.ttf",   # Segoe UI Regular
            "C:\\Windows\\Fonts\\arial.ttf",     # Arial Regular
            "C:\\Windows\\Fonts\\calibri.ttf",   # Calibri Regular
        ]

        font_title = None
        font_body = None
        font_small = None
        font_tag = None

        # Muat Font Bold untuk Judul
        for path in paths_bold:
            if os.path.exists(path):
                try:
                    font_title = ImageFont.truetype(path, size=44)
                    font_logo = ImageFont.truetype(path, size=20)
                    break
                except Exception:
                    continue

        # Muat Font Regular untuk Body dan Label
        for path in paths_reg:
            if os.path.exists(path):
                try:
                    font_body = ImageFont.truetype(path, size=18)
                    font_small = ImageFont.truetype(path, size=13)
                    font_tag = ImageFont.truetype(path, size=11)
                    font_menu = ImageFont.truetype(path, size=15)
                    break
                except Exception:
                    continue

        # Fallback jika font sistem gagal dimuat
        if font_title is None:
            font_title = ImageFont.load_default()
            font_logo = ImageFont.load_default()
        if font_body is None:
            font_body = ImageFont.load_default()
            font_small = ImageFont.load_default()
            font_tag = ImageFont.load_default()
            font_menu = ImageFont.load_default()

        return {
            "title": font_title,
            "body": font_body,
            "small": font_small,
            "tag": font_tag,
            "menu": font_menu,
            "logo": font_logo
        }

    def wrap_text(self, text, font, max_width, draw):
        """
        Membagi string teks menjadi beberapa baris agar pas dengan batas lebar piksel.
        """
        words = text.split()
        lines = []
        current_line = []

        for word in words:
            current_line.append(word)
            line_str = " ".join(current_line)
            try:
                bbox = draw.textbbox((0, 0), line_str, font=font)
                w = bbox[2] - bbox[0]
            except Exception:
                # Fallback sederhana jika textbbox tidak didukung
                w = len(line_str) * 8
                
            if w > max_width:
                current_line.pop()
                if current_line:
                    lines.append(" ".join(current_line))
                current_line = [word]

        if current_line:
            lines.append(" ".join(current_line))

        return lines

    def generate_all_designs(self):
        """
        Membaca CSV dan meng-generate design gambar penawaran premium untuk setiap baris UMKM.
        """
        print("=" * 60)
        print("     MEMULAI PEMBUATAN DESAIN PROPOSAL PREMIUM (UI/UX)    ")
        print("=" * 60)

        if not os.path.exists(self.csv_path):
            print(f"Error: File CSV '{self.csv_path}' tidak ditemukan!")
            return 0

        leads = []
        try:
            with open(self.csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    name = row.get('Nama Usaha') or row.get('Business Name') or row.get('name')
                    if name:
                        leads.append(name.strip())
        except Exception as e:
            print(f"Error membaca file CSV: {e}")
            return 0

        if not leads:
            print("Tidak ada data UMKM dalam CSV.")
            return 0

        print(f"Ditemukan {len(leads)} UMKM untuk diproses.")
        fonts = self.load_fonts()

        generated_count = 0
        for index, name in enumerate(leads, 1):
            print(f"[{index}/{len(leads)}] Meng-generate desain: {name}...")
            
            # Sanitasi nama file
            clean_name = "".join([c for c in name if c.isalnum() or c in (' ', '-', '_')]).strip()
            clean_name = clean_name.replace(' ', '_')
            output_path = os.path.join(self.output_dir, f"design_{clean_name}.png")

            try:
                self._generate_single_design(name, fonts, output_path)
                print(f"   -> Tersimpan ke: {output_path}")
                generated_count += 1
            except Exception as e:
                print(f"   -> Gagal membuat desain untuk {name}: {e}")

        print("=" * 60)
        print(f"Proses Selesai! Berhasil membuat {generated_count} desain UI/UX premium.")
        print("=" * 60)
        return generated_count

    def _generate_single_design(self, name, fonts, output_path):
        """
        Menggambar tata letak minimalis modern (Split 60:40) dengan Pillow.
        """
        width, height = 1280, 720
        
        # 1. Canvas Background: Putih Bersih (#FFFFFF)
        img = Image.new("RGB", (width, height), "#FFFFFF")
        draw = ImageDraw.Draw(img)

        # -------------------------------------------------------------
        # NAVIGATION BAR (Y: 0 s.d 80)
        # -------------------------------------------------------------
        # Logo Kiri
        draw.text((80, 26), "KREASI", fill="#1F2937", font=fonts["logo"])  # Charcoal
        # Ambil lebar teks "KREASI" untuk menaruh teks berikutnya
        try:
            bbox_logo = draw.textbbox((0, 0), "KREASI", font=fonts["logo"])
            logo_w = bbox_logo[2] - bbox_logo[0]
        except Exception:
            logo_w = 80
        draw.text((80 + logo_w + 3, 26), "WEB", fill="#3B82F6", font=fonts["logo"])  # Accent Blue

        # Menu Kanan (Home, Produk/Menu, Kontak)
        draw.text((900, 30), "Home", fill="#6B7280", font=fonts["menu"])
        draw.text((980, 30), "Menu & Produk", fill="#6B7280", font=fonts["menu"])
        draw.text((1120, 30), "Hubungi Kami", fill="#6B7280", font=fonts["menu"])

        # Border tipis di bawah Navbar
        draw.line([(0, 80), (width, 80)], fill="#E5E7EB", width=1)

        # -------------------------------------------------------------
        # SISI KIRI: HERO TEXT AREA (60% Lebar)
        # -------------------------------------------------------------
        # Category Tag (dengan background pil halus)
        tag_text = self.get_category_tag(name)
        try:
            bbox_tag = draw.textbbox((0, 0), tag_text, font=fonts["tag"])
            tag_w = bbox_tag[2] - bbox_tag[0]
            tag_h = bbox_tag[3] - bbox_tag[1]
        except Exception:
            tag_w, tag_h = len(tag_text) * 7, 12

        tag_bg_x1 = 80
        tag_bg_y1 = 145
        tag_bg_x2 = tag_bg_x1 + tag_w + 24
        tag_bg_y2 = tag_bg_y1 + tag_h + 12
        
        # Gambar tag container (light-blue pill)
        draw.rounded_rectangle(
            [(tag_bg_x1, tag_bg_y1), (tag_bg_x2, tag_bg_y2)],
            radius=15,
            fill="#EFF6FF",  # Sangat muda/biru transparan
            outline="#DBEAFE",
            width=1
        )
        draw.text((tag_bg_x1 + 12, tag_bg_y1 + 5), tag_text, fill="#3B82F6", font=fonts["tag"])

        # Business Name (Bold, Charcoal)
        y_cursor = 195
        title_lines = self.wrap_text(name, fonts["title"], 600, draw)
        for line in title_lines:
            draw.text((80, y_cursor), line, fill="#1F2937", font=fonts["title"])
            y_cursor += 54

        # Subtitle (Wrapped, Muted Gray, dengan breathing room yang pas)
        y_cursor += 15
        sub_text = "Rasakan kemudahan memesan langsung dari website resmi kami. Lebih cepat, praktis, dan terpercaya."
        sub_lines = self.wrap_text(sub_text, fonts["body"], 580, draw)
        for line in sub_lines:
            draw.text((80, y_cursor), line, fill="#6B7280", font=fonts["body"])
            y_cursor += 28

        # Call-To-Action (CTA) Button "Pesan Sekarang"
        y_cursor += 35
        btn_w, btn_h = 200, 52
        btn_x1 = 80
        btn_y1 = y_cursor
        btn_x2 = btn_x1 + btn_w
        btn_y2 = btn_y1 + btn_h

        # Rounded rectangle untuk tombol
        draw.rounded_rectangle(
            [(btn_x1, btn_y1), (btn_x2, btn_y2)],
            radius=6,
            fill="#3B82F6"
        )
        
        # Center teks di dalam tombol
        btn_text = "Pesan Sekarang"
        try:
            bbox_btn = draw.textbbox((0, 0), btn_text, font=fonts["body"])
            btw = bbox_btn[2] - bbox_btn[0]
            bth = bbox_btn[3] - bbox_btn[1]
            bx = btn_x1 + (btn_w - btw) // 2
            by = btn_y1 + (btn_h - bth) // 2 - 2
            draw.text((bx, by), btn_text, fill="#FFFFFF", font=fonts["body"])
        except Exception:
            draw.text((btn_x1 + 35, btn_y1 + 15), btn_text, fill="#FFFFFF", font=fonts["body"])

        # -------------------------------------------------------------
        # SISI KANAN: MOCKUP PREVIEW AREA (40% Lebar)
        # -------------------------------------------------------------
        # Box container utama preview web (#F3F4F6)
        mock_x1, mock_y1 = 760, 130
        mock_x2, mock_y2 = 1200, 640
        
        draw.rounded_rectangle(
            [(mock_x1, mock_y1), (mock_x2, mock_y2)],
            radius=12,
            fill="#F3F4F6",  # Abu-abu kontras lembut
            outline="#E5E7EB",
            width=1
        )

        # 1. Fake Header / Cover Mockup (Aksen soft blue)
        cov_x1, cov_y1 = mock_x1 + 20, mock_y1 + 20
        cov_x2, cov_y2 = mock_x2 - 20, mock_y1 + 190
        draw.rounded_rectangle(
            [(cov_x1, cov_y1), (cov_x2, cov_y2)],
            radius=8,
            fill="#DBEAFE"  # Soft Blue
        )
        
        # Tambahkan teks minimalis di dalam cover
        draw.text((cov_x1 + 20, cov_y1 + 20), "KATEGORI UNGGULAN", fill="#2563EB", font=fonts["tag"])
        draw.text((cov_x1 + 20, cov_y1 + 45), "Diskon s.d 40%", fill="#1E3A8A", font=fonts["logo"])
        draw.text((cov_x1 + 20, cov_y1 + 75), "Pesan langsung, jaminan produk segar harian.", fill="#1E40AF", font=fonts["tag"])

        # Label Sekunder di bawah cover
        draw.text((mock_x1 + 20, cov_y2 + 25), "Produk Terpopuler", fill="#1F2937", font=fonts["menu"])

        # 2. Dua buah Product Cards Horizontal
        card_w, card_h = 190, 240
        
        # Card 1 (Kiri)
        card1_x1 = mock_x1 + 20
        card1_y1 = cov_y2 + 60
        card1_x2 = card1_x1 + card_w
        card1_y2 = card1_y1 + card_h
        
        draw.rounded_rectangle(
            [(card1_x1, card1_y1), (card1_x2, card1_y2)],
            radius=8,
            fill="#FFFFFF",
            outline="#E5E7EB",
            width=1
        )
        # Gambar placeholder cover produk Card 1
        draw.rounded_rectangle(
            [(card1_x1 + 10, card1_y1 + 10), (card1_x2 - 10, card1_y1 + 110)],
            radius=6,
            fill="#EFF6FF"
        )
        draw.text((card1_x1 + 12, card1_y1 + 125), "Produk Pilihan A", fill="#1F2937", font=fonts["small"])
        draw.text((card1_x1 + 12, card1_y1 + 150), "Rp 25.000", fill="#0D9488", font=fonts["small"]) # Teal accent
        
        # Fake button "Tambah" di Card 1
        draw.rounded_rectangle(
            [(card1_x1 + 12, card1_y2 - 40), (card1_x2 - 12, card1_y2 - 12)],
            radius=4,
            fill="#3B82F6"
        )
        draw.text((card1_x1 + 65, card1_y2 - 32), "Beli", fill="#FFFFFF", font=fonts["tag"])

        # Card 2 (Kanan)
        card2_x1 = card1_x2 + 20
        card2_y1 = cov_y2 + 60
        card2_x2 = card2_x1 + card_w
        card2_y2 = card2_y1 + card_h
        
        draw.rounded_rectangle(
            [(card2_x1, card2_y1), (card2_x2, card2_y2)],
            radius=8,
            fill="#FFFFFF",
            outline="#E5E7EB",
            width=1
        )
        # Gambar placeholder cover produk Card 2
        draw.rounded_rectangle(
            [(card2_x1 + 10, card2_y1 + 10), (card2_x2 - 10, card2_y1 + 110)],
            radius=6,
            fill="#FEF3C7"  # Soft amber background
        )
        draw.text((card2_x1 + 12, card2_y1 + 125), "Produk Pilihan B", fill="#1F2937", font=fonts["small"])
        draw.text((card2_x1 + 12, card2_y1 + 150), "Rp 35.000", fill="#0D9488", font=fonts["small"]) # Teal accent
        
        # Fake button "Tambah" di Card 2
        draw.rounded_rectangle(
            [(card2_x1 + 12, card2_y2 - 40), (card2_x2 - 12, card2_y2 - 12)],
            radius=4,
            fill="#3B82F6"
        )
        draw.text((card2_x1 + 65, card2_y2 - 32), "Beli", fill="#FFFFFF", font=fonts["tag"])

        # -------------------------------------------------------------
        # SIMPAN GAMBAR
        # -------------------------------------------------------------
        img.save(output_path, "PNG")

if __name__ == "__main__":
    builder = ProposalBuilder()
    builder.generate_all_designs()
