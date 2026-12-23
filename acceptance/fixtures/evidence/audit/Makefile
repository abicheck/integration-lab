libaudit.so: wide.o narrow.o
	g++-14 -shared -o $@ $^
wide.o: src/wide.cpp
	g++-14 -g -std=c++17 -fPIC -Iinclude -DWIDE -c $< -o $@
narrow.o: src/narrow.cpp
	g++-14 -g -std=c++17 -fPIC -Iinclude -c $< -o $@
