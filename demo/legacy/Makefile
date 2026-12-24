CC ?= gcc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Werror

card_check: card_check.c luhn.c luhn.h
	$(CC) $(CFLAGS) -o $@ card_check.c luhn.c

clean:
	rm -f card_check

.PHONY: clean
