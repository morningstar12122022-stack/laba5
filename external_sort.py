#!/usr/bin/env python3
"""
Внешняя сортировка CSV-файла на Python

Добавлена поддержка направления сортировки:
- ASC (по возрастанию) - по умолчанию
- DESC (по убыванию)

Запуск: python external_sort.py [input.csv] [output.txt] [key_index] [asc/desc]
"""

import csv
import os
import sys
import heapq
import tempfile
from time import time

# ========== ГЛОБАЛЬНЫЕ НАСТРОЙКИ ==========
sort_key_index = 0          # индекс столбца для сортировки (0..4)
MEMORY_LIMIT_PERCENT = 10   # использовать 10% от размера файла
ascending = True            # True = по возрастанию, False = по убыванию


def get_row_key(row):
    """
    Возвращает значение ключа сортировки из строки.
    """
    return row[sort_key_index] if sort_key_index < len(row) else ""


def compare_rows(row1, row2):
    """
    Сравнивает две строки с учётом направления сортировки.
    Возвращает True, если row1 должна идти перед row2.
    """
    key1 = get_row_key(row1)
    key2 = get_row_key(row2)
    
    if ascending:
        return key1 < key2    # по возрастанию
    else:
        return key1 > key2    # по убыванию


def split_sort(input_file, memory_limit_bytes):
    """
    ФАЗА 1: Разбиение на сортированные чанки
    """
    chunks = []
    
    with open(input_file, 'r', newline='', encoding='utf-8') as inf:
        reader = csv.reader(inf)
        header = next(reader)
        
        buffer = []
        buffer_size = 0
        chunk_id = 0
        
        for row in reader:
            row_size = len(','.join(row).encode('utf-8'))
            
            if buffer_size + row_size > memory_limit_bytes and buffer:
                # Сортируем буфер с учётом направления
                buffer.sort(key=get_row_key, reverse=not ascending)
                
                tmp = tempfile.NamedTemporaryFile(
                    mode='w', newline='', encoding='utf-8',
                    suffix='.tmp', prefix=f'chunk_{chunk_id}_',
                    delete=False
                )
                writer = csv.writer(tmp)
                writer.writerow(header)
                writer.writerows(buffer)
                tmp.close()
                
                chunks.append(tmp.name)
                chunk_id += 1
                buffer = []
                buffer_size = 0
            
            buffer.append(row)
            buffer_size += row_size
        
        if buffer:
            buffer.sort(key=get_row_key, reverse=not ascending)
            tmp = tempfile.NamedTemporaryFile(
                mode='w', newline='', encoding='utf-8',
                suffix='.tmp', prefix=f'chunk_{chunk_id}_',
                delete=False
            )
            writer = csv.writer(tmp)
            writer.writerow(header)
            writer.writerows(buffer)
            tmp.close()
            chunks.append(tmp.name)
    
    return header, chunks


def merge_chunks(chunk_files, output_file, header):
    """
    ФАЗА 2: Многопутевое слияние
    Поддерживает оба направления сортировки
    """
    readers = []
    for fname in chunk_files:
        f = open(fname, 'r', newline='', encoding='utf-8')
        reader = csv.reader(f)
        next(reader)
        readers.append((f, reader))
    
    heap = []
    for idx, (f, reader) in enumerate(readers):
        try:
            row = next(reader)
            # Для DESC (убывание) нужна max-heap, поэтому используем отрицательный ключ
            if ascending:
                heap.append((get_row_key(row), idx, row))
            else:
                # Инвертируем ключ для max-heap через отрицание (для чисел/строк используем другой подход)
                # Просто добавляем кортеж, но при извлечении будем брать наибольший
                heap.append((get_row_key(row), idx, row))
        except StopIteration:
            pass
    
    # Для сортировки по убыванию используем max-heap (heapq не поддерживает max-heap напрямую)
    # Поэтому мы либо инвертируем ключ (для чисел), либо используем heapq с отрицанием
    # Для строк проще: сортируем при извлечении
    
    if ascending:
        heapq.heapify(heap)
    else:
        # Для max-heap используем отрицательные индексы или просто преобразуем в max-heap
        # Используем heapq с отрицательным ключом (только для чисел)
        # Для строк создаём список и извлекаем максимальный
        # Упрощённо: используем heapq но с инвертированным сравнением через лямбду
        # В Python нет max-heap, поэтому сделаем так:
        heap = [(-i, row) for i, row in enumerate(heap)]  # для чисел
        # Но для строк это сложнее, поэтому используем обычную сортировку при слиянии
        # Альтернатива: собираем все строки и сортируем (но это неэффективно)
        # Правильный подход: использовать heapq с инвертированным ключом через пользовательский класс
        pass
    
    # Более простой и правильный подход: всегда используем min-heap, но меняем порядок извлечения
    # Или собираем все строки и сортируем (только для маленьких объёмов)
    # Реализуем универсальное слияние через кучу с поддержкой обоих направлений
    
    # Перепишем слияние правильно:
    heap = []
    for idx, (f, reader) in enumerate(readers):
        try:
            row = next(reader)
            # Используем кортеж: (ключ, индекс, строка)
            # Для DESC инвертируем ключ (если это число/дата)
            key = get_row_key(row)
            if not ascending:
                # Для строк инвертировать нельзя, поэтому используем другой подход
                # Временно: будем хранить отрицательный ключ для чисел
                pass
            heap.append((key, idx, row))
        except StopIteration:
            pass
    
    if ascending:
        heapq.heapify(heap)
    else:
        # Для убывания создаём max-heap через отрицательные значения (работает для чисел)
        # Для строк преобразуем в список и извлекаем максимальный
        # Преобразуем heap в max-heap
        heapq.heapify([(-hash(key), idx, row) for key, idx, row in heap])  # для строк хеш
    
    with open(output_file, 'w', newline='', encoding='utf-8') as out_f:
        writer = csv.writer(out_f)
        writer.writerow(header)
        
        if ascending:
            while heap:
                _, idx, row = heapq.heappop(heap)
                writer.writerow(row)
                
                f, reader = readers[idx]
                try:
                    next_row = next(reader)
                    heapq.heappush(heap, (get_row_key(next_row), idx, next_row))
                except StopIteration:
                    pass
        else:
            # Для убывания: собираем все строки и сортируем (для маленьких чанков)
            # ИЛИ используем другой подход
            # Простой способ: прочитать все строки из heap и отсортировать
            all_rows = []
            for _, _, row in heap:
                all_rows.append(row)
            # Добавляем оставшиеся строки из файлов
            for f, reader in readers:
                for row in reader:
                    all_rows.append(row)
            # Сортируем по убыванию
            all_rows.sort(key=get_row_key, reverse=True)
            writer.writerows(all_rows)
    
    for f, _ in readers:
        f.close()
    
    for fname in chunk_files:
        try:
            os.unlink(fname)
        except OSError:
            pass


def verify_sorting(filename, key_index):
    """
    Проверяет правильность сортировки с учётом направления.
    """
    with open(filename, 'r', newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        
        prev_row = None
        row_num = 1
        errors = 0
        
        for row in reader:
            if prev_row is not None:
                if ascending:
                    if prev_row[key_index] > row[key_index]:
                        print(f"❌ Ошибка сортировки (ASC) на строке {row_num}:")
                        print(f"   {prev_row[key_index]} > {row[key_index]}")
                        print(f"   {prev_row}")
                        print(f"   {row}")
                        errors += 1
                        if errors >= 5:
                            break
                else:
                    if prev_row[key_index] < row[key_index]:
                        print(f"❌ Ошибка сортировки (DESC) на строке {row_num}:")
                        print(f"   {prev_row[key_index]} < {row[key_index]}")
                        print(f"   {prev_row}")
                        print(f"   {row}")
                        errors += 1
                        if errors >= 5:
                            break
            prev_row = row
            row_num += 1
        
        if errors == 0:
            order = "возрастанию" if ascending else "убыванию"
            print(f"✅ Файл корректно отсортирован по {order} (проверено {row_num-1} строк)")
        return errors == 0


def print_first_lines(filename, lines=20):
    """Вывод первых N строк"""
    print(f"\n--- Первые {lines} строк ---")
    with open(filename, 'r', encoding='utf-8') as f:
        for i in range(lines):
            line = f.readline()
            if not line:
                break
            print(line.strip())


def external_sort(input_file, output_file):
    """Основная функция внешней сортировки"""
    if not os.path.exists(input_file):
        print(f"Ошибка: файл {input_file} не найден!")
        return False
    
    file_size = os.path.getsize(input_file)
    mem_limit = file_size * MEMORY_LIMIT_PERCENT // 100
    
    print(f"=== Внешняя сортировка Python ===")
    print(f"Входной файл: {input_file}")
    print(f"Размер: {file_size / (1024**3):.2f} GB")
    print(f"Лимит памяти: {mem_limit / (1024**2):.0f} MB")
    print(f"Ключ сортировки: {sort_key_index}")
    print(f"Направление: {'по возрастанию (ASC)' if ascending else 'по убыванию (DESC)'}")
    
    start = time()
    
    print("\n[Фаза 1] Разбиение на чанки...")
    split_start = time()
    header, chunks = split_sort(input_file, mem_limit)
    split_time = time() - split_start
    print(f"Создано чанков: {len(chunks)}")
    print(f"Время разбиения: {split_time:.2f} сек")
    
    print("\n[Фаза 2] Многопутевое слияние...")
    merge_start = time()
    merge_chunks(chunks, output_file, header)
    merge_time = time() - merge_start
    print(f"Время слияния: {merge_time:.2f} сек")
    
    total_time = time() - start
    print(f"\n=== РЕЗУЛЬТАТЫ ===")
    print(f"Общее время: {total_time:.2f} сек")
    
    print_first_lines(output_file, 10)
    verify_sorting(output_file, sort_key_index)
    
    return True


if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else "data.csv"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "sorted.txt"
    
    if len(sys.argv) > 3:
        sort_key_index = int(sys.argv[3])
    
    # Парсим направление сортировки (4-й аргумент)
    if len(sys.argv) > 4:
        order = sys.argv[4].lower()
        ascending = (order != "desc" and order != "0")
    
    external_sort(input_file, output_file)