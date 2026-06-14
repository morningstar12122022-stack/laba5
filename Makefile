CXX = g++
CXXFLAGS = -std=c++17 -O3 -Wall

all: sort_cpp

sort_cpp: external_sort.cpp
	$(CXX) $(CXXFLAGS) external_sort.cpp -o sort_cpp

clean:
	rm -f sort_cpp
	rm -f chunk_*.tmp
	rm -f sorted.txt

run-cpp: sort_cpp
	./sort_cpp data.csv sorted.txt 0

run-py:
	python external_sort.py data.csv sorted.txt 0

test:
	python test_sort.py

.PHONY: all clean run-cpp run-py test