/* Used by date and split, which have options with an optional argument. */
#pragma once
#include <getopt.h>
#include <stdio.h>

/* getopt(), whose `::` needs macOS 13. getopt_long() always had it. */
static int
getopt_optional(int argc, char *const argv[], const char *options)
{
	static const struct option none[] = {{0}};
	char in_order[64];

	if (__builtin_available(macOS 13.0, *))
		return (getopt(argc, argv, options));
	/* `+` stops at the first operand, as getopt() does. */
	snprintf(in_order, sizeof(in_order), "+%s", options);
	return (getopt_long(argc, argv, in_order, none, NULL));
}
