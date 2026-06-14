/**
 * Внешняя сортировка CSV-файла на C++
 * 
 * Добавлена поддержка направления сортировки:
 * - ASC (по возрастанию) - по умолчанию
 * - DESC (по убыванию)
 * 
 * Компиляция: g++ -std=c++17 -O3 external_sort.cpp -o sort_cpp
 * Запуск: ./sort_cpp [input.csv] [output.txt] [key_index] [asc/desc]
 */

#include <iostream>
#include <fstream>
#include <vector>
#include <algorithm>
#include <chrono>
#include <filesystem>
#include <queue>
#include <string>
#include <sstream>
#include <cstring>
#include <cctype>

namespace fs = std::filesystem;

// ========== ГЛОБАЛЬНЫЕ НАСТРОЙКИ ==========
int sortKey = 0;                          // индекс столбца для сортировки (0..4)
size_t MEMORY_LIMIT_PERCENT = 10;         // использовать 10% от размера файла
bool ascending = true;                    // true = по возрастанию, false = по убыванию


/**
 * Преобразует строку к нижнему регистру для регистронезависимого сравнения
 * (опционально, можно использовать для строковых полей)
 */
std::string toLower(const std::string &s) {
    std::string result = s;
    for (char &c : result) {
        c = std::tolower(c);
    }
    return result;
}


/**
 * Разделяет CSV-строку на части по разделителю ','
 */
std::vector<std::string> split(const std::string &s, char delim) {
    std::vector<std::string> result;
    std::stringstream ss(s);
    std::string item;
    while (std::getline(ss, item, delim)) {
        result.push_back(item);
    }
    return result;
}


/**
 * Извлекает значение ключа сортировки из строки CSV
 * Возвращает строковое представление ключа
 */
std::string getKey(const std::string &line) {
    auto parts = split(line, ',');
    if (sortKey < parts.size()) {
        return parts[sortKey];
    }
    return "";
}


/**
 * Функция сравнения для сортировки
 * Учитывает направление (возрастание/убывание)
 */
bool compareStrings(const std::string &a, const std::string &b) {
    if (ascending) {
        return getKey(a) < getKey(b);    // по возрастанию
    } else {
        return getKey(a) > getKey(b);    // по убыванию
    }
}


/**
 * ФАЗА 1: Разбиение на сортированные чанки
 */
int phase1(const std::string &inputFile, size_t memLimitBytes) {
    std::ifstream in(inputFile);
    if (!in.is_open()) {
        std::cerr << "Ошибка: не удалось открыть " << inputFile << std::endl;
        return -1;
    }
    
    std::vector<std::string> buffer;
    buffer.reserve(100000);
    
    std::string line;
    size_t currentMem = 0;
    int chunkCount = 0;
    
    // Пропускаем заголовок
    std::getline(in, line);
    
    while (std::getline(in, line)) {
        currentMem += line.size();
        buffer.push_back(line);
        
        if (currentMem >= memLimitBytes) {
            // Сортируем буфер с учётом направления
            std::sort(buffer.begin(), buffer.end(), compareStrings);
            
            std::string chunkName = "chunk_" + std::to_string(chunkCount) + ".tmp";
            std::ofstream out(chunkName);
            for (const auto &l : buffer) {
                out << l << "\n";
            }
            out.close();
            
            chunkCount++;
            buffer.clear();
            currentMem = 0;
            
            if (chunkCount % 10 == 0) {
                std::cout << "   Создано чанков: " << chunkCount << std::endl;
            }
        }
    }
    
    // Последний чанк
    if (!buffer.empty()) {
        std::sort(buffer.begin(), buffer.end(), compareStrings);
        
        std::string chunkName = "chunk_" + std::to_string(chunkCount) + ".tmp";
        std::ofstream out(chunkName);
        for (const auto &l : buffer) {
            out << l << "\n";
        }
        out.close();
        chunkCount++;
    }
    
    in.close();
    return chunkCount;
}


/**
 * Структура для элемента кучи (min-heap или max-heap)
 */
struct HeapItem {
    std::string line;
    int fileIdx;
    
    // Оператор сравнения для кучи
    // При ascending = true  используем min-heap (наименьший сверху)
    // При ascending = false используем max-heap (наибольший сверху)
    bool operator>(const HeapItem &other) const {
        if (ascending) {
            return getKey(line) > getKey(other.line);
        } else {
            return getKey(line) < getKey(other.line);
        }
    }
};


/**
 * ФАЗА 2: Многопутевое слияние
 */
void phase2(const std::string &outputFile, int chunkCount) {
    // Открываем все чанки
    std::vector<std::ifstream*> chunkFiles;
    for (int i = 0; i < chunkCount; i++) {
        std::string chunkName = "chunk_" + std::to_string(i) + ".tmp";
        auto *file = new std::ifstream(chunkName);
        if (file->is_open()) {
            chunkFiles.push_back(file);
        } else {
            std::cerr << "Предупреждение: не удалось открыть " << chunkName << std::endl;
            delete file;
        }
    }
    
    // Приоритетная очередь
    // При ascending = true  используем min-heap (std::greater)
    // При ascending = false используем max-heap (std::less)
    using HeapType = std::priority_queue<HeapItem, std::vector<HeapItem>, 
                                          std::conditional_t<true, std::greater<HeapItem>, std::less<HeapItem>>>;
    
    // Более простой подход: всегда используем min-heap, но меняем знак сравнения
    // через глобальную переменную ascending (уже реализовано в operator>)
    std::priority_queue<HeapItem, std::vector<HeapItem>, std::greater<HeapItem>> pq;
    
    // Инициализируем кучу
    for (size_t i = 0; i < chunkFiles.size(); i++) {
        std::string line;
        if (std::getline(*chunkFiles[i], line)) {
            pq.push({line, (int)i});
        }
    }
    
    std::ofstream out(outputFile);
    out << "first_name,last_name,site_url,visit_date,is_blocked\n";
    
    while (!pq.empty()) {
        HeapItem best = pq.top();
        pq.pop();
        out << best.line << "\n";
        
        std::string line;
        if (std::getline(*chunkFiles[best.fileIdx], line)) {
            pq.push({line, best.fileIdx});
        }
    }
    
    out.close();
    
    // Закрываем и удаляем чанки
    for (auto *f : chunkFiles) {
        f->close();
        delete f;
    }
    
    for (int i = 0; i < chunkCount; i++) {
        std::string chunkName = "chunk_" + std::to_string(i) + ".tmp";
        if (fs::exists(chunkName)) {
            fs::remove(chunkName);
        }
    }
}


/**
 * Проверка правильности сортировки
 */
bool verifySorting(const std::string &filename) {
    std::ifstream in(filename);
    if (!in.is_open()) {
        return false;
    }
    
    std::string prevLine, currLine;
    std::getline(in, prevLine);
    std::getline(in, prevLine);
    
    int lineNum = 2;
    bool isValid = true;
    
    while (std::getline(in, currLine)) {
        if (ascending) {
            if (getKey(prevLine) > getKey(currLine)) {
                std::cout << "❌ Ошибка сортировки (ASC) на строке " << lineNum << std::endl;
                std::cout << "   " << prevLine << std::endl;
                std::cout << "   " << currLine << std::endl;
                isValid = false;
                break;
            }
        } else {
            if (getKey(prevLine) < getKey(currLine)) {
                std::cout << "❌ Ошибка сортировки (DESC) на строке " << lineNum << std::endl;
                std::cout << "   " << prevLine << std::endl;
                std::cout << "   " << currLine << std::endl;
                isValid = false;
                break;
            }
        }
        prevLine = currLine;
        lineNum++;
    }
    
    if (isValid) {
        std::string order = ascending ? "возрастанию" : "убыванию";
        std::cout << "✅ Файл корректно отсортирован по " << order 
                  << " (проверено " << (lineNum - 1) << " строк)" << std::endl;
    }
    
    return isValid;
}


/**
 * Вывод первых N строк
 */
void printFirstLines(const std::string &filename, int lines = 20) {
    std::ifstream in(filename);
    std::string line;
    std::cout << "\n--- Первые " << lines << " строк ---" << std::endl;
    for (int i = 0; i < lines && std::getline(in, line); i++) {
        std::cout << line << std::endl;
    }
}


/**
 * Преобразует строку в нижний регистр для регистронезависимого сравнения
 * (вспомогательная функция для проверки направления сортировки)
 */
std::string toLower(const std::string &s) {
    std::string result = s;
    for (char &c : result) {
        c = std::tolower(c);
    }
    return result;
}


/**
 * Главная функция
 * Аргументы: input.csv output.txt key_index [asc/desc]
 */
int main(int argc, char *argv[]) {
    std::string inputFile = "data.csv";
    std::string outputFile = "sorted.txt";
    
    if (argc > 1) inputFile = argv[1];
    if (argc > 2) outputFile = argv[2];
    if (argc > 3) sortKey = std::atoi(argv[3]);
    
    // Парсим направление сортировки (4-й аргумент)
    if (argc > 4) {
        std::string order = argv[4];
        if (order == "desc" || order == "DESC" || order == "0") {
            ascending = false;
        } else {
            ascending = true;
        }
    }
    
    std::cout << "=== Внешняя сортировка C++ ===" << std::endl;
    std::cout << "Входной файл: " << inputFile << std::endl;
    std::cout << "Выходной файл: " << outputFile << std::endl;
    std::cout << "Ключ сортировки: " << sortKey << std::endl;
    std::cout << "Направление: " << (ascending ? "по возрастанию (ASC)" : "по убыванию (DESC)") << std::endl;
    
    if (!fs::exists(inputFile)) {
        std::cerr << "Ошибка: файл " << inputFile << " не найден!" << std::endl;
        return 1;
    }
    
    size_t fileSize = fs::file_size(inputFile);
    size_t memLimit = fileSize * MEMORY_LIMIT_PERCENT / 100;
    
    std::cout << "Размер файла: " << fileSize / (1024.0 * 1024 * 1024) << " GB" << std::endl;
    std::cout << "Лимит памяти: " << memLimit / (1024 * 1024) << " MB (10% от файла)" << std::endl;
    
    auto start = std::chrono::steady_clock::now();
    
    std::cout << "\n[Фаза 1] Разбиение на чанки..." << std::endl;
    auto splitStart = std::chrono::steady_clock::now();
    int chunkCount = phase1(inputFile, memLimit);
    auto splitEnd = std::chrono::steady_clock::now();
    
    if (chunkCount <= 0) {
        std::cerr << "Ошибка при разбиении!" << std::endl;
        return 1;
    }
    
    std::cout << "Создано чанков: " << chunkCount << std::endl;
    double splitTime = std::chrono::duration<double>(splitEnd - splitStart).count();
    
    std::cout << "\n[Фаза 2] Многопутевое слияние..." << std::endl;
    auto mergeStart = std::chrono::steady_clock::now();
    phase2(outputFile, chunkCount);
    auto mergeEnd = std::chrono::steady_clock::now();
    double mergeTime = std::chrono::duration<double>(mergeEnd - mergeStart).count();
    
    auto end = std::chrono::steady_clock::now();
    double totalTime = std::chrono::duration<double>(end - start).count();
    
    std::cout << "\n=== РЕЗУЛЬТАТЫ ===" << std::endl;
    std::cout << "Время разбиения: " << splitTime << " сек" << std::endl;
    std::cout << "Время слияния:   " << mergeTime << " сек" << std::endl;
    std::cout << "Общее время:     " << totalTime << " сек" << std::endl;
    
    printFirstLines(outputFile, 10);
    verifySorting(outputFile);
    
    return 0;
}