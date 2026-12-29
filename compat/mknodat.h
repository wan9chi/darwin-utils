/*
 * mkfifoat() and mknodat() need macOS 13.  Included ahead of a tool's source,
 * this creates the file from inside its directory before that.
 */

#pragma once

#include <sys/stat.h>

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static inline int
compat_mknodat(int dd, const char *path, mode_t mode, dev_t dev)
{
	int cwd, ret, serrno;

	if (__builtin_available(macOS 13.0, *)) {
		if (S_ISFIFO(mode))
			return (mkfifoat(dd, path, mode));
		return (mknodat(dd, path, mode, dev));
	}
	cwd = -1;
	if (dd != AT_FDCWD) {
		if ((cwd = open(".", O_RDONLY | O_DIRECTORY)) < 0)
			return (-1);
		if (fchdir(dd) != 0) {
			serrno = errno;
			(void)close(cwd);
			errno = serrno;
			return (-1);
		}
	}
	if (S_ISFIFO(mode))
		ret = mkfifo(path, mode);
	else
		ret = mknod(path, mode, dev);
	if (cwd >= 0) {
		serrno = errno;
		if (fchdir(cwd) != 0) {
			perror("fchdir");
			exit(1);
		}
		(void)close(cwd);
		errno = serrno;
	}
	return (ret);
}

#define	mknodat(dd, path, mode, dev)	compat_mknodat(dd, path, mode, dev)
#define	mkfifoat(dd, path, mode)	compat_mknodat(dd, path, S_IFIFO | (mode), 0)
