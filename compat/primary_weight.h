/* Used by tr and awk for equivalence classes, such as [=a=]. */
#pragma once
#include <stdbool.h>
#include <wchar.h>

static bool
later_character_decides(wchar_t a, wchar_t b, wchar_t low, wchar_t high)
{
	return (wcscoll((wchar_t[]){a, low, 0}, (wchar_t[]){b, high, 0}) < 0 &&
	    wcscoll((wchar_t[]){a, high, 0}, (wchar_t[]){b, low, 0}) > 0);
}

/*
 * Whether two characters have the same primary weight in the locale's
 * collation order, as `a` and `A` do.  libc has no public function for that,
 * but strings are ordered by all their primary weights first.  So, only if two
 * characters have the same one, what follows them decides.
 *
 * One pair to follow them isn't enough: with an `a` that has no weight, `1`
 * and `2` also decide the order if `b` is `1`.  `aa` is a letter in Danish.
 */
static bool
same_primary_weight(wchar_t a, wchar_t b)
{
	return (a == b || (later_character_decides(a, b, L'1', L'2') &&
	    later_character_decides(a, b, L'b', L'z')));
}
