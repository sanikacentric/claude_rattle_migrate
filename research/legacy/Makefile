CC ?= gcc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Werror
SRC = ledger_tool.c parse_i32.c utf8_valid.c base64_encode.c

ledger_tool: $(SRC) routines.h
	$(CC) $(CFLAGS) -o $@ $(SRC)

# The three routines alone, as the C library that Rattle imports at stages 1-3.
libroutines.a: parse_i32.o utf8_valid.o base64_encode.o
	ar rcs $@ $^

%.o: %.c routines.h
	$(CC) $(CFLAGS) -fPIC -c -o $@ $<

clean:
	rm -f ledger_tool *.o libroutines.a

.PHONY: clean
