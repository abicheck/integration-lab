# Four releases of one library and an application, for action-surface.yml.
# Every release has its header under one name: a client names the file.
# v2 removes widget_legacy, v3 adds widget_extra, v4 changes only a macro.
CC ?= gcc
OUT ?= build
CFLAGS := -g -fPIC -Ideps
RELEASES := 1 2 3 4

all: $(RELEASES:%=$(OUT)/v%/libwidget.so) $(RELEASES:%=$(OUT)/v%/compile_commands.json) \
     $(RELEASES:%=$(OUT)/sdk-v%/include/widget.h) $(OUT)/sysroot/usr/include $(OUT)/app $(OUT)/debug-v1.tar.gz $(OUT)/debug-v3.tar.gz

$(OUT)/v%/libwidget.so: v%.c v%/widget.h deps/widget_types.h
	mkdir -p $(@D)
	$(CC) $(CFLAGS) -shared -Wl,-soname,libwidget.so $< -o $@

$(OUT)/v%/compile_commands.json: v%.c
	mkdir -p $(@D)
	printf '[{"directory":"%s","file":"$<","arguments":["$(CC)","-g","-fPIC","-Ideps","-c","$<"]}]\n' "$(CURDIR)" > $@

$(OUT)/app: app.c $(OUT)/v1/libwidget.so
	$(CC) $(CFLAGS) app.c -L$(OUT)/v1 -lwidget -o $@

# A stripped library directory and the debug package that belongs to it.
$(OUT)/debug-v%.tar.gz: $(OUT)/v%/libwidget.so
	mkdir -p $(OUT)/stripped-v$* $(OUT)/debug-v$*/usr/lib/debug
	objcopy --only-keep-debug $< $(OUT)/debug-v$*/usr/lib/debug/libwidget.so.debug
	objcopy --strip-debug --add-gnu-debuglink=$(OUT)/debug-v$*/usr/lib/debug/libwidget.so.debug $< $(OUT)/stripped-v$*/libwidget.so
	tar -C $(OUT)/debug-v$* -czf $@ .

# An empty root is enough: the headers include nothing from the system.
$(OUT)/sysroot/usr/include:
	mkdir -p $@

# The same releases as installed SDKs, for the client matrix.
$(OUT)/sdk-v%/include/widget.h: v%/widget.h $(OUT)/v%/libwidget.so
	mkdir -p $(@D) $(OUT)/sdk-v$*/lib
	cp $(OUT)/v$*/libwidget.so $(OUT)/sdk-v$*/lib/
	cp deps/*.h $(@D)/
	cp $< $@
