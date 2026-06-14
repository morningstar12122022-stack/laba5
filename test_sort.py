import unittest
import tempfile
import os
import csv
import sys

# Правильный импорт
import external_sort as es

class TestExternalSort(unittest.TestCase):
    
    def create_test_csv(self, rows):
        fd, path = tempfile.mkstemp(suffix='.csv', text=True)
        os.close(fd)
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["first_name", "last_name", "site_url", "visit_date", "is_blocked"])
            writer.writerows(rows)
        return path
    
    def test_sorting_order(self):
        """Тест правильности сортировки"""
        rows = [
            ["Charlie", "Brown", "site.com", "2024-01-01", "False"],
            ["Alice", "Smith", "site.com", "2024-01-02", "True"],
            ["Bob", "Johnson", "site.com", "2024-01-03", "False"]
        ]
        
        input_path = self.create_test_csv(rows)
        output_path = tempfile.mktemp(suffix='.txt')
        
        # Сохраняем исходный ключ и меняем
        original_key = es.sort_key_index
        es.sort_key_index = 0
        
        # Вызываем функцию правильно
        success = es.external_sort(input_path, output_path)
        
        # Восстанавливаем ключ
        es.sort_key_index = original_key
        
        self.assertTrue(success)
        
        # Проверяем результат
        with open(output_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader)  # пропускаем заголовок
            sorted_rows = list(reader)
            
            expected = [
                ["Alice", "Smith", "site.com", "2024-01-02", "True"],
                ["Bob", "Johnson", "site.com", "2024-01-03", "False"],
                ["Charlie", "Brown", "site.com", "2024-01-01", "False"]
            ]
            
            self.assertEqual(sorted_rows, expected)
        
        # Очистка
        os.unlink(input_path)
        if os.path.exists(output_path):
            os.unlink(output_path)
    
    def test_empty_file(self):
        """Тест пустого файла (только заголовок)"""
        fd, path = tempfile.mkstemp(suffix='.csv', text=True)
        os.close(fd)
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write("first_name,last_name,site_url,visit_date,is_blocked\n")
        
        output_path = tempfile.mktemp(suffix='.txt')
        
        success = es.external_sort(path, output_path)
        self.assertTrue(success)
        
        # Проверяем, что выходной файл содержит только заголовок
        with open(output_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            self.assertEqual(len(lines), 1)  # только заголовок
        
        os.unlink(path)
        if os.path.exists(output_path):
            os.unlink(output_path)

if __name__ == "__main__":
    unittest.main()