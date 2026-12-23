libclean.so: session.o other.o
	g++-14 -shared -o $@ $^
%.o: src/%.cpp
	g++-14 -g -std=c++17 -fPIC -Iinclude -c $< -o $@
