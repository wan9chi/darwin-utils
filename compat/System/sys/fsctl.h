/*
 * Stands in for a private header of macOS.  ls includes it, but needs nothing
 * from it.  tar tries a private request before it uses fchflags(), so make
 * that fail.
 */

#pragma once

#include <errno.h>
#include <stdint.h>

struct fsioc_cas_bsdflags {
	uint32_t expected_flags;
	uint32_t new_flags;
	uint32_t actual_flags;
};

#define	FSIOC_CAS_BSDFLAGS			0
#define	ffsctl(fd, request, data, options)	((void)(data), errno = ENOTSUP, -1)
