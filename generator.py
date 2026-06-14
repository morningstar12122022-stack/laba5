#!/usr/bin/env python3
"""
Генератор CSV-файла размером >1 ГБ
Структура: first_name,last_name,site_url,visit_date,is_blocked
"""

import csv
import random
import datetime
import os
import sys
from tqdm import tqdm

# Списки для генерации (50+50+20)
FIRST_NAMES = [
    "Ivan", "Petr", "Sidor", "Alexey", "Dmitry", "Maxim", "Vladimir", "Sergey", "Andrey", "Pavel",
    "Mikhail", "Nikolay", "Viktor", "Alexander", "Vasily", "Grigory", "Fedor", "Yuri", "Roman", "Igor",
    "Oleg", "Denis", "Anton", "Artem", "Egor", "Timur", "Ruslan", "Stanislav", "Leonid", "Boris",
    "Elena", "Olga", "Maria", "Natalia", "Tatiana", "Anna", "Irina", "Svetlana", "Yulia", "Nadezhda",
    "Vera", "Galina", "Ksenia", "Inna", "Alina", "Valentina", "Daria", "Polina", "Varvara", "Larisa"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
    "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
    "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson",
    "Walker", "Young", "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores",
    "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell", "Carter", "Roberts"
]

SITE_URLS = [
    "https://google.com", "https://youtube.com", "https://facebook.com", "https://wikipedia.org",
    "https://amazon.com", "https://yahoo.com", "https://reddit.com", "https://ebay.com",
    "https://netflix.com", "https://microsoft.com", "https://github.com", "https://stackoverflow.com",
    "https://linkedin.com", "https://instagram.com", "https://twitter.com", "https://tiktok.com",
    "https://pinterest.com", "https://whatsapp.com", "https://zoom.us", "https://spotify.com"
]

def generate_csv(filename, target_gb=1.1, show_progress=True):
    """
    Генерирует CSV-файл размером более target_gb гигабайт
    """
    target_bytes = target_gb * 1024 ** 3
    start_date = datetime.date(2022, 1, 1)
    end_date = datetime.date(2026, 1, 1)
    date_range = (end_date - start_date).days

    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["first_name", "last_name", "site_url", "visit_date", "is_blocked"])
        
        row_count = 0
        current_size = 0
        
        if show_progress:
            pbar = tqdm(total=target_bytes, unit='B', unit_scale=True, desc="Генерация")
        
        while current_size < target_bytes:
            first = random.choice(FIRST_NAMES)
            last = random.choice(LAST_NAMES)
            site = random.choice(SITE_URLS)
            days_offset = random.randint(0, date_range)
            visit_date = start_date + datetime.timedelta(days=days_offset)
            is_blocked = random.choice([True, False])
            
            row = [first, last, site, visit_date.isoformat(), is_blocked]
            writer.writerow(row)
            
            # Подсчёт размера (приблизительный)
            row_str = ','.join(map(str, row)) + "\n"
            row_bytes = len(row_str.encode('utf-8'))
            current_size += row_bytes
            row_count += 1
            
            if show_progress:
                pbar.update(row_bytes)
        
        if show_progress:
            pbar.close()
    
    final_size = os.path.getsize(filename)
    print(f"\n✅ Генерация завершена!")
    print(f"   Файл: {os.path.abspath(filename)}")
    print(f"   Строк: {row_count:,}")
    print(f"   Размер: {final_size / (1024**3):.2f} GB")

def preview(filename, num_lines=10):
    """Показать первые строки файла"""
    print(f"\n--- Preview первых {num_lines} строк ---")
    with open(filename, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            if i >= num_lines:
                break
            print(line.strip())

if __name__ == "__main__":
    output_file = sys.argv[1] if len(sys.argv) > 1 else "data.csv"
    generate_csv(output_file, target_gb=1.1)
    preview(output_file)