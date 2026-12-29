/*
 * Before macOS 26, the kernel fails calls that pass AT_RESOLVE_BENEATH with
 * EINVAL.  Included ahead of a tool's source, this leaves the flag out there,
 * like the versions of the tools that those releases came with.
 */

#pragma once

#include <errno.h>
#include <fcntl.h>
#include <unistd.h>

enum { AT_RESOLVE_BENEATH_FLAG = AT_RESOLVE_BENEATH };

static inline int
resolve_beneath_flag(void)
{
	static int flag = -1;

	if (flag < 0) {
		int serrno = errno;

		/* This call always fails, and checks its flags first. */
		(void)unlinkat(-1, "", AT_RESOLVE_BENEATH_FLAG);
		flag = errno == EINVAL ? 0 : AT_RESOLVE_BENEATH_FLAG;
		errno = serrno;
	}
	return (flag);
}

#undef AT_RESOLVE_BENEATH
#define	AT_RESOLVE_BENEATH	resolve_beneath_flag()
