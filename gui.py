#!/usr/bin/env python3
"""
GUI для внешней сортировки больших файлов
Поддерживает:
- Генерацию тестовых данных (>1 ГБ)
- Сортировку C++ и Python
- Выбор ключа сортировки (0-4)
- Выбор направления (ASC/DESC)
- Просмотр начала/конца файла
- Проверку правильности сортировки
- Очистку временных файлов
"""

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
import subprocess
import os
import sys
import threading
import csv


class SortApp:
    """Главный класс приложения"""
    
    def __init__(self, root):
        self.root = root
        root.title("Внешняя сортировка больших файлов")
        root.geometry("1100x800")
        root.resizable(True, True)
        
        # Переменные состояния
        self.sort_key = tk.IntVar(value=0)      # ключ сортировки 0..4
        self.sort_order = tk.StringVar(value="asc")  # asc или desc
        self.running = False                    # флаг выполнения операции
        
        self.create_widgets()
    
    def create_widgets(self):
        """Создаёт все элементы интерфейса"""
        
        # ========== ЗАГОЛОВОК ==========
        title = tk.Label(
            self.root, 
            text="📊 Внешняя сортировка больших файлов", 
            font=("Arial", 18, "bold")
        )
        title.pack(pady=10)
        
        # ========== ФРЕЙМ ДЕЙСТВИЙ ==========
        actions_frame = tk.LabelFrame(
            self.root, 
            text="⚡ Основные действия", 
            font=("Arial", 11, "bold"),
            padx=10, pady=10
        )
        actions_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Кнопка генерации данных
        self.btn_generate = tk.Button(
            actions_frame, 
            text="📁 1. Сгенерировать data.csv (>1 ГБ)", 
            command=self.ask_generate,
            bg="#90EE90",  # светло-зелёный
            font=("Arial", 10, "bold"),
            width=30,
            height=2
        )
        self.btn_generate.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        
        # Кнопка сортировки C++
        self.btn_cpp = tk.Button(
            actions_frame, 
            text="⚙️ 2. Сортировка C++", 
            command=self.ask_sort_cpp,
            bg="#87CEEB",  # голубой
            font=("Arial", 10, "bold"),
            width=30,
            height=2
        )
        self.btn_cpp.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")
        
        # Кнопка сортировки Python
        self.btn_python = tk.Button(
            actions_frame, 
            text="🐍 3. Сортировка Python", 
            command=self.ask_sort_python,
            bg="#FFD700",  # золотистый
            font=("Arial", 10, "bold"),
            width=30,
            height=2
        )
        self.btn_python.grid(row=0, column=2, padx=5, pady=5, sticky="nsew")
        
        # Настройка растягивания колонок
        actions_frame.columnconfigure(0, weight=1)
        actions_frame.columnconfigure(1, weight=1)
        actions_frame.columnconfigure(2, weight=1)
        
        # ========== ФРЕЙМ НАСТРОЕК ==========
        settings_frame = tk.LabelFrame(
            self.root, 
            text="⚙️ Настройки сортировки", 
            font=("Arial", 11, "bold"),
            padx=10, pady=10
        )
        settings_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # --- Выбор ключа ---
        key_label = tk.Label(settings_frame, text="Ключ сортировки:", font=("Arial", 10))
        key_label.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        
        keys = [
            ("0: first_name (имя)", 0),
            ("1: last_name (фамилия)", 1),
            ("2: site_url (сайт)", 2),
            ("3: visit_date (дата)", 3),
            ("4: is_blocked (блокировка)", 4)
        ]
        
        key_frame = tk.Frame(settings_frame)
        key_frame.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        
        for text, val in keys:
            rb = tk.Radiobutton(
                key_frame, 
                text=text, 
                variable=self.sort_key, 
                value=val,
                font=("Arial", 9)
            )
            rb.pack(side=tk.LEFT, padx=8)
        
        # --- Выбор направления ---
        order_label = tk.Label(settings_frame, text="Направление:", font=("Arial", 10))
        order_label.grid(row=1, column=0, padx=5, pady=5, sticky="w")
        
        order_frame = tk.Frame(settings_frame)
        order_frame.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        
        tk.Radiobutton(
            order_frame, 
            text="📈 По возрастанию (ASC)", 
            variable=self.sort_order, 
            value="asc",
            font=("Arial", 9)
        ).pack(side=tk.LEFT, padx=8)
        
        tk.Radiobutton(
            order_frame, 
            text="📉 По убыванию (DESC)", 
            variable=self.sort_order, 
            value="desc",
            font=("Arial", 9)
        ).pack(side=tk.LEFT, padx=8)
        
        # ========== ФРЕЙМ ПРОСМОТРА ==========
        view_frame = tk.LabelFrame(
            self.root, 
            text="👁️ Просмотр и проверка", 
            font=("Arial", 11, "bold"),
            padx=10, pady=10
        )
        view_frame.pack(fill=tk.X, padx=10, pady=5)
        
        btn_head = tk.Button(
            view_frame, 
            text="📄 Показать НАЧАЛО sorted.txt (20 строк)",
            command=lambda: self.show_file_part("sorted.txt", "head"),
            bg="#E0E0E0",
            font=("Arial", 9)
        )
        btn_head.pack(side=tk.LEFT, padx=5, pady=5)
        
        btn_tail = tk.Button(
            view_frame, 
            text="📄 Показать КОНЕЦ sorted.txt (20 строк)",
            command=lambda: self.show_file_part("sorted.txt", "tail"),
            bg="#E0E0E0",
            font=("Arial", 9)
        )
        btn_tail.pack(side=tk.LEFT, padx=5, pady=5)
        
        btn_verify = tk.Button(
            view_frame, 
            text="✅ Проверить правильность сортировки",
            command=self.verify_sorting,
            bg="#FFA500",  # оранжевый
            font=("Arial", 9, "bold")
        )
        btn_verify.pack(side=tk.LEFT, padx=5, pady=5)
        
        btn_clean = tk.Button(
            view_frame, 
            text="🗑️ Очистить временные файлы",
            command=self.clean_temp,
            bg="#D3D3D3",
            font=("Arial", 9)
        )
        btn_clean.pack(side=tk.LEFT, padx=5, pady=5)
        
        btn_clear_log = tk.Button(
            view_frame, 
            text="🧹 Очистить лог",
            command=self.clear_log,
            bg="#D3D3D3",
            font=("Arial", 9)
        )
        btn_clear_log.pack(side=tk.LEFT, padx=5, pady=5)
        
        # ========== ЛОГ (текстовое поле) ==========
        log_frame = tk.LabelFrame(
            self.root, 
            text="📝 Лог выполнения", 
            font=("Arial", 11, "bold"),
            padx=10, pady=10
        )
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Создаём текстовое поле с прокруткой
        self.log_text = scrolledtext.ScrolledText(
            log_frame, 
            width=110, 
            height=25,
            font=("Courier New", 9),
            wrap=tk.WORD
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # ========== СТАТУСБАР ==========
        self.status_var = tk.StringVar(value="✅ Готов к работе")
        status_bar = tk.Label(
            self.root, 
            textvariable=self.status_var, 
            bd=1, 
            relief=tk.SUNKEN, 
            anchor=tk.W,
            font=("Arial", 9),
            padx=5
        )
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def log(self, msg):
        """Добавляет сообщение в лог"""
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.root.update()
    
    def clear_log(self):
        """Очищает лог"""
        self.log_text.delete(1.0, tk.END)
        self.log("Лог очищен")
    
    def set_status(self, msg):
        """Устанавливает статус в статусбар"""
        self.status_var.set(msg)
        self.root.update()
    
    def run_subprocess(self, cmd, description):
        """Запускает внешний процесс и выводит его вывод в лог"""
        self.log(f"\n{'='*70}")
        self.log(f">>> {description}")
        self.log(f"📋 Команда: {' '.join(cmd)}")
        self.log(f"{'='*70}")
        
        self.running = True
        self.set_status(f"⏳ Выполняется: {description}")
        
        # Блокируем кнопки
        self.btn_generate.config(state=tk.DISABLED)
        self.btn_cpp.config(state=tk.DISABLED)
        self.btn_python.config(state=tk.DISABLED)
        
        try:
            # Запускаем процесс
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            # Читаем вывод построчно
            for line in process.stdout:
                self.log(line.rstrip())
            
            process.wait()
            
            if process.returncode == 0:
                self.log(f"\n✅ {description} - УСПЕШНО ЗАВЕРШЕНО")
                self.set_status("✅ Готов")
                return True
            else:
                self.log(f"\n❌ {description} - ОШИБКА (код {process.returncode})")
                self.set_status("❌ Ошибка")
                return False
                
        except FileNotFoundError as e:
            self.log(f"\n❌ Ошибка: команда не найдена - {e}")
            self.set_status("❌ Ошибка: команда не найдена")
            return False
        except Exception as e:
            self.log(f"\n❌ Исключение: {e}")
            self.set_status("❌ Ошибка")
            return False
        finally:
            self.running = False
            # Разблокируем кнопки
            self.btn_generate.config(state=tk.NORMAL)
            self.btn_cpp.config(state=tk.NORMAL)
            self.btn_python.config(state=tk.NORMAL)
    
    # ========== ГЕНЕРАЦИЯ ДАННЫХ ==========
    def ask_generate(self):
        """Открывает диалог выбора файла для генерации"""
        if self.running:
            messagebox.showwarning("Внимание", "Операция уже выполняется, подождите")
            return
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile="data.csv",
            title="Сохранить сгенерированный файл как"
        )
        if not filepath:
            self.log("❌ Генерация отменена пользователем")
            return
        
        # Запускаем в отдельном потоке
        threading.Thread(target=self.generate_data, args=(filepath,), daemon=True).start()
    
    def generate_data(self, filepath):
        """Запускает генератор данных"""
        if not os.path.exists("generator.py"):
            self.log("❌ Файл generator.py не найден в текущей папке")
            return
        
        self.run_subprocess(
            ["python3", "generator.py", filepath],
            f"Генерация файла {os.path.basename(filepath)}"
        )
        
        if os.path.exists(filepath):
            size_bytes = os.path.getsize(filepath)
            size_gb = size_bytes / (1024**3)
            self.log(f"📊 Итоговый размер файла: {size_gb:.2f} GB ({size_bytes:,} байт)")
    
    # ========== СОРТИРОВКА C++ ==========
    def ask_sort_cpp(self):
        """Открывает диалоги выбора файлов для C++ сортировки"""
        if self.running:
            messagebox.showwarning("Внимание", "Операция уже выполняется, подождите")
            return
        
        input_file = filedialog.askopenfilename(
            title="Выберите CSV-файл для сортировки",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not input_file:
            return
        
        output_file = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile="sorted.txt",
            title="Сохранить отсортированный файл как",
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not output_file:
            return
        
        threading.Thread(target=self.sort_cpp, args=(input_file, output_file), daemon=True).start()
    
    def sort_cpp(self, input_file, output_file):
        """Запускает C++ сортировку"""
        # Проверяем существование входного файла
        if not os.path.exists(input_file):
            self.log(f"❌ Входной файл не найден: {input_file}")
            return
        
        # Компилируем, если нужно
        exe_name = "./sort_cpp" if os.name != "nt" else "sort_cpp.exe"
        if not os.path.exists(exe_name):
            self.log("📦 Компиляция external_sort.cpp...")
            if not self.run_subprocess(
                ["g++", "-std=c++17", "-O3", "external_sort.cpp", "-o", "sort_cpp"],
                "Компиляция C++"
            ):
                self.log("❌ Ошибка компиляции! Убедитесь, что g++ установлен")
                return
        
        # Запускаем сортировку
        key = str(self.sort_key.get())
        order = self.sort_order.get()
        
        self.log(f"🎯 Параметры сортировки: ключ={key}, направление={order}")
        
        self.run_subprocess(
            [exe_name, input_file, output_file, key, order],
            f"Сортировка C++ (ключ {key}, {order})"
        )
    
    # ========== СОРТИРОВКА PYTHON ==========
    def ask_sort_python(self):
        """Открывает диалоги выбора файлов для Python сортировки"""
        if self.running:
            messagebox.showwarning("Внимание", "Операция уже выполняется, подождите")
            return
        
        input_file = filedialog.askopenfilename(
            title="Выберите CSV-файл для сортировки",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not input_file:
            return
        
        output_file = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile="sorted.txt",
            title="Сохранить отсортированный файл как",
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not output_file:
            return
        
        threading.Thread(target=self.sort_python, args=(input_file, output_file), daemon=True).start()
    
    def sort_python(self, input_file, output_file):
        """Запускает Python сортировку"""
        if not os.path.exists(input_file):
            self.log(f"❌ Входной файл не найден: {input_file}")
            return
        
        if not os.path.exists("external_sort.py"):
            self.log("❌ Файл external_sort.py не найден в текущей папке")
            return
        
        key = str(self.sort_key.get())
        order = self.sort_order.get()
        
        self.log(f"🎯 Параметры сортировки: ключ={key}, направление={order}")
        
        self.run_subprocess(
            ["python3", "external_sort.py", input_file, output_file, key, order],
            f"Сортировка Python (ключ {key}, {order})"
        )
    
    # ========== ПРОСМОТР ФАЙЛОВ ==========
    def show_file_part(self, filename, part="head"):
        """Показывает начало или конец файла"""
        # Ищем файл в разных местах
        if not os.path.exists(filename):
            # Попробуем найти в домашней папке или предложим выбрать
            filename = filedialog.askopenfilename(
                title=f"Файл {filename} не найден. Выберите файл для просмотра",
                filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All files", "*.*")]
            )
            if not filename:
                return
        
        self.log(f"\n{'='*50}")
        self.log(f"📄 {part.upper()} файла: {os.path.basename(filename)}")
        self.log(f"📁 Путь: {filename}")
        self.log(f"{'='*50}")
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                if part == "head":
                    show_lines = lines[:20]
                else:
                    show_lines = lines[-20:] if len(lines) > 20 else lines
                
                if not show_lines:
                    self.log("(файл пуст)")
                else:
                    for i, line in enumerate(show_lines, 1):
                        # Обрезаем слишком длинные строки
                        display_line = line.rstrip()
                        if len(display_line) > 120:
                            display_line = display_line[:117] + "..."
                        self.log(f"{i:3d}: {display_line}")
                        
        except Exception as e:
            self.log(f" Ошибка чтения файла: {e}")
    
    # ========== ПРОВЕРКА СОРТИРОВКИ ==========
    def verify_sorting(self):
        """Проверяет правильность сортировки выбранного файла"""
        filename = filedialog.askopenfilename(
            title="Выберите файл для проверки",
            filetypes=[("CSV/TXT files", "*.txt *.csv"), ("All files", "*.*")]
        )
        if not filename:
            return
        
        self.log(f"\n{'='*60}")
        self.log(f"🔍 ПРОВЕРКА СОРТИРОВКИ: {os.path.basename(filename)}")
        self.log(f"{'='*60}")
        
        try:
            key = self.sort_key.get()
            order = self.sort_order.get()
            is_ascending = (order == "asc")
            
            with open(filename, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                
                # Читаем заголовок
                try:
                    header = next(reader)
                    self.log(f"📋 Заголовок: {header}")
                except StopIteration:
                    self.log(" Файл пуст!")
                    return
                
                prev_row = None
                row_num = 1
                errors = 0
                total_rows = 0
                
                self.log(f"🎯 Ожидаемый порядок: {'возрастание' if is_ascending else 'убывание'} по полю {key}")
                self.log("")
                
                for row in reader:
                    total_rows += 1
                    
                    if prev_row is not None:
                        # Проверяем порядок
                        if is_ascending:
                            if prev_row[key] > row[key]:
                                errors += 1
                                self.log(f" ОШИБКА #{errors} на строке {row_num}:")
                                self.log(f"   Ожидалось: {prev_row[key]} <= {row[key]}")
                                self.log(f"   Получено:  {prev_row[key]} > {row[key]}")
                                self.log(f"   Строка {row_num-1}: {prev_row}")
                                self.log(f"   Строка {row_num}:   {row}")
                                self.log("")
                        else:
                            if prev_row[key] < row[key]:
                                errors += 1
                                self.log(f" ОШИБКА #{errors} на строке {row_num}:")
                                self.log(f"   Ожидалось: {prev_row[key]} >= {row[key]}")
                                self.log(f"   Получено:  {prev_row[key]} < {row[key]}")
                                self.log(f"   Строка {row_num-1}: {prev_row}")
                                self.log(f"   Строка {row_num}:   {row}")
                                self.log("")
                        
                        if errors >= 10:
                            self.log("⚠️ Показано первых 10 ошибок, дальнейшие пропущены")
                            break
                    
                    prev_row = row
                    row_num += 1
                    
                    # Показываем прогресс каждые 1 млн строк
                    if total_rows % 1000000 == 0:
                        self.log(f"📊 Проверено строк: {total_rows:,}...")
                
                self.log(f"\n Статистика:")
                self.log(f"   Всего строк: {total_rows:,}")
                self.log(f"   Ошибок: {errors}")
                
                if errors == 0:
                    self.log(f"\n ФАЙЛ КОРРЕКТНО ОТСОРТИРОВАН!")
                    self.log(f"   Порядок: {'возрастание' if is_ascending else 'убывание'}")
                    self.log(f"   Ключ: {key} ({header[key] if key < len(header) else '?'})")
                    messagebox.showinfo("Результат проверки", 
                                        f" Файл корректно отсортирован!\n"
                                        f"Проверено {total_rows:,} строк, ошибок нет.")
                else:
                    self.log(f"\n ФАЙЛ ОТСОРТИРОВАН НЕПРАВИЛЬНО!")
                    self.log(f"   Найдено {errors} ошибок")
                    messagebox.showerror("Результат проверки", 
                                        f" Файл содержит ошибки сортировки!\n"
                                        f"Проверено {total_rows:,} строк, найдено {errors} ошибок.")
                    
        except Exception as e:
            self.log(f" Ошибка при проверке: {e}")
            messagebox.showerror("Ошибка", f"Не удалось проверить файл:\n{e}")
    
    # ========== ОЧИСТКА ВРЕМЕННЫХ ФАЙЛОВ ==========
    def clean_temp(self):
        """Удаляет временные файлы (chunk_*.tmp и *.tmp)"""
        import glob
        
        temp_files = glob.glob("chunk_*.tmp") + glob.glob("*.tmp")
        
        if not temp_files:
            self.log("🧹 Нет временных файлов для удаления")
            return
        
        self.log(f"\n🧹 Поиск временных файлов...")
        self.log(f"   Найдено файлов: {len(temp_files)}")
        
        deleted = 0
        for f in temp_files:
            try:
                os.remove(f)
                deleted += 1
                self.log(f"   Удалён: {f}")
            except Exception as e:
                self.log(f"    Не удалён: {f} - {e}")
        
        self.log(f"\n✅ Удалено {deleted} из {len(temp_files)} временных файлов")


# ========== ТОЧКА ВХОДА ==========
if __name__ == "__main__":
    root = tk.Tk()
    app = SortApp(root)
    
    # Проверяем наличие необходимых файлов при запуске
    root.after(100, lambda: app.log(" Приложение запущено. Готов к работе!"))
    root.after(100, lambda: app.log(" Совет: сначала сгенерируйте data.csv, затем выполните сортировку"))
    
    root.mainloop()
