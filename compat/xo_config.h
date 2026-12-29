/* What libxo's configure would write for macOS 11 or later. */
#pragma once
#define HAVE_CTYPE_H 1
#define HAVE_DLFCN_H 1
#define HAVE_ERRNO_H 1
#define HAVE_GETPROGNAME 1
#define HAVE_HUMANIZE_NUMBER 1
#define HAVE_LANGINFO_H 1
#define HAVE_STRLCPY 1
#define HAVE_SYSCTLBYNAME 1
#define HAVE_SYS_PARAM_H 1
#define HAVE_SYS_TIME_H 1
#define HAVE_UNISTD_H 1
#define LIBXO_VERSION "1.6.0"
#define LIBXO_VERSION_EXTRA ""
#define LIBXO_WCWIDTH 1
/* Where libxo would look for encoder plugins. We ship none. */
#define XO_ENCODERDIR "/var/empty"
