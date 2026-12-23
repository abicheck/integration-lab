CXXFLAGS = -g -std=c++17 -fPIC -Iinclude -fshort-enums
libladder.so: ladder.o util.o
	g++-14 -shared -o $@ $^
%.o: src/%.cpp
	g++-14 $(CXXFLAGS) -c $< -o $@
