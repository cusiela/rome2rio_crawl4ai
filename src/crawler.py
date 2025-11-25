import asyncio
import json
import random
from itertools import permutations
from crawl4ai import AsyncWebCrawler
from locations import INDONESIAN_LOCATIONS

# Konfigurasi Output
OUTPUT_FILE = "data/rome2rio_routes.jsonl"

async def crawl_rome2rio():
    # 1. Generate Rute (Permutasi 2 lokasi)
    # Ini akan menghasilkan pasangan: (Jakarta, Bandung), (Jakarta, Jogja), dst.
    routes = list(permutations(INDONESIAN_LOCATIONS, 2))
    
    print(f"🚀 Memulai crawling untuk {len(routes)} rute potensial...")
    
    # Membuka file untuk append data (stream writing agar hemat memori)
    with open(OUTPUT_FILE, 'a', encoding='utf-8') as f:
        
        # Inisialisasi Crawler
        async with AsyncWebCrawler(verbose=True) as crawler:
            
            for origin, destination in routes:
                # Construct URL Rome2Rio
                # Format URL biasanya: https://www.rome2rio.com/map/Origin/Destination
                # Kita ganti spasi dengan %20 atau biarkan browser handle, tapi replace spasi dengan '+' lebih aman untuk URL
                org_url = origin.replace(" ", "+").replace(",", "")
                dest_url = destination.replace(" ", "+").replace(",", "")
                url = f"https://www.rome2rio.com/map/{org_url}/{dest_url}"
                
                print(f"\n🔍 Sedang mengambil rute: {origin} -> {destination}")
                
                try:
                    # Jalankan Crawl
                    # css_selector="div" (opsional) bisa digunakan untuk mempersempit area, 
                    # tapi biarkan default agar crawl4ai mengambil main content.
                    result = await crawler.arun(
                        url=url,
                        bypass_cache=True, # Agar selalu ambil data terbaru
                        magic=True,        # Fitur anti-bot & handling javascript kompleks
                    )

                    if result.success:
                        # 2. Strukturisasi Data untuk PEFT/RAG
                        # Kita ambil markdown karena struktur teksnya paling bagus untuk LLM
                        content = result.markdown
                        
                        # Buat object data
                        data_entry = {
                            "source_url": url,
                            "origin": origin,
                            "destination": destination,
                            "content_raw": content, # Simpan raw markdown untuk RAG context
                            
                            # Format khusus untuk Fine-Tuning (Instruction Tuning)
                            "instruction": f"Bagaimana cara pergi dari {origin} ke {destination} dan berapa estimasi biayanya?",
                            "input": "", # Kosong karena konteks ada di output/content
                            "output": content # Model belajar menghasilkan teks ini
                        }
                        
                        # Tulis ke JSONL
                        f.write(json.dumps(data_entry, ensure_ascii=False) + "\n")
                        print("✅ Data tersimpan.")
                    else:
                        print(f"❌ Gagal mengambil {url}: {result.error_message}")

                except Exception as e:
                    print(f"⚠️ Error tak terduga: {e}")

                # 3. Jeda Waktu (Sangat Penting!)
                # Random delay 5-15 detik agar tidak terdeteksi sebagai serangan DDOS
                delay = random.uniform(5, 15)
                print(f"⏳ Menunggu {delay:.2f} detik...")
                await asyncio.sleep(delay)

if __name__ == "__main__":
    # Pastikan folder data ada
    import os
    os.makedirs("data", exist_ok=True)
    
    asyncio.run(crawl_rome2rio())