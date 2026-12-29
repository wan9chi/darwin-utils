/*
 * Stands in for a private header of macOS.  Its function changes the directory
 * of one thread, or with -1 goes back to that of the process.  tar only has
 * one thread, and saves the directory it goes back to.
 */

#pragma once

#include <unistd.h>

static inline int
pthread_fchdir_np(int fd)
{
	return (fd == -1 ? 0 : fchdir(fd));
}
