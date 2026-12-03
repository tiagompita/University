# SIC Linux Security laboratory — build as an ordinary user.
CC ?= cc
CPPFLAGS ?=
CFLAGS ?= -O2
WARNFLAGS = -std=c11 -Wall -Wextra -Wpedantic -Werror
LDFLAGS ?=
LDLIBS ?=

.PHONY: all clean
all: raw-probe server

raw-probe: raw-probe.c
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARNFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

server: server.c
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARNFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

# Optional extension: students must first create server-fixed.c.
server-fixed: server-fixed.c
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARNFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

clean:
	$(RM) raw-probe server server-fixed
