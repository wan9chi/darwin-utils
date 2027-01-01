/*
 * The functions of unzip's match.c, which this replaces.  Part of that file is
 * under an older license that doesn't allow selling it, so nothing here is
 * taken from it.
 *
 * Patterns have `?`, `*`, sets such as [a-z], [!a-z] and [^a-z], and `\` to
 * quote.  What unusual ones match is as in Apple's unzip, where noted below.
 */

#include <ctype.h>
#include <stdbool.h>
#include <string.h>

int iswild(const char *pattern);
int match(const char *name, const char *pattern, int ignore_case);

static int
fold(unsigned char c, bool ignore_case)
{
	return (ignore_case ? tolower(c) : c);
}

/* Whether the rest of a pattern has anything but literal characters. */
int
iswild(const char *pattern)
{
	while (*(pattern += strcspn(pattern, "\\?*[")) != '\0') {
		if (*pattern != '\\')
			return (1);
		pattern += pattern[1] != '\0' ? 2 : 1;
	}
	return (0);
}

static bool
ends_with(const char *name, const char *end, bool ignore_case)
{
	size_t name_len = strlen(name), end_len = strlen(end);

	if (end_len > name_len)
		return (false);
	for (name += name_len - end_len; *end != '\0'; name++, end++) {
		if (fold(*name, ignore_case) != fold(*end, ignore_case))
			return (false);
	}
	return (true);
}

/* The `]` that ends the set whose first member is at `set`, or NULL. */
static const char *
set_end(const char *set)
{
	while (*(set += strcspn(set, "\\]")) == '\\') {
		if (*++set != '\0')
			set++;
	}
	return (*set == ']' ? set : NULL);
}

/*
 * A `-` is literal if it is first or quoted.  Else it makes a range of its
 * neighbors, and the one before it isn't a member by itself: [a-] is empty.
 */
static bool
in_set(unsigned char c, const char *set, const char *end, bool ignore_case)
{
	unsigned int low = 0, high;

	for (const char *p = set; p < end; p++) {
		if (*p == '-' && p != set) {
			low = (unsigned char)p[-1];
			continue;
		}
		if (*p == '\\')
			p++;
		high = (unsigned char)*p;
		if (low == 0)
			low = high;
		if (p[1] != '-') {
			for (; low <= high; low++) {
				if (fold(low, ignore_case) == fold(c, ignore_case))
					return (true);
			}
		}
		low = 0;
	}
	return (false);
}

int
match(const char *name, const char *pattern, int ignore_case)
{
	/* Where the last `*` ends, and the rest of the name it was tried with. */
	const char *star = NULL, *rest = NULL;

	for (;;) {
		const char *next = pattern + 1;
		bool matches;

		if (*pattern == '*') {
			if (*next == '\0')
				return (1);
			/* As in Apple's, a `\` after the last `*` is literal. */
			if (!iswild(next))
				return (ends_with(name, next, ignore_case));
			/* As in Apple's, a `**` at the end needs a character. */
			if (*name == '\0')
				return (0);
			star = pattern = next;
			rest = name;
			continue;
		}
		if (*pattern == '\0') {
			if (*name == '\0')
				return (1);
			matches = false;
		} else if (*name == '\0') {
			return (0);
		} else if (*pattern == '?') {
			matches = true;
		} else if (*pattern == '[') {
			bool negated = *next == '!' || *next == '^';
			const char *set = next + negated, *end = set_end(set);

			if (end == NULL)
				return (0);
			matches = in_set(*name, set, end, ignore_case) != negated;
			next = end + 1;
		} else {
			if (*pattern == '\\') {
				if (*next == '\0')
					return (0);
				pattern = next++;
			}
			matches = fold(*name, ignore_case) == fold(*pattern, ignore_case);
		}
		if (matches) {
			pattern = next;
			name++;
		} else {
			/* Only the last `*` needs to be tried with more. */
			if (star == NULL || *++rest == '\0')
				return (0);
			pattern = star;
			name = rest;
		}
	}
}
