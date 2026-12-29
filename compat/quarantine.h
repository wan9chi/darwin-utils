/*
 * Stands in for a private header of macOS.  Without a qtn_file_t, the tools
 * skip what they do for quarantine: marking the files they extract from a
 * downloaded archive as downloaded too.
 */

#pragma once

#include <stddef.h>

typedef void *qtn_file_t;

#define	qtn_file_alloc()			((qtn_file_t)NULL)
#define	qtn_file_free(qf)			((void)(qf))
#define	qtn_file_init_with_fd(qf, fd)		((void)(qf), (void)(fd), -1)
#define	qtn_file_apply_to_fd(qf, fd)		((void)(qf), (void)(fd), -1)
#define	qtn_file_apply_to_path(qf, path)	((void)(qf), (void)(path), -1)
