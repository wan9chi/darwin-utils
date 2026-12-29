/*
 * The functions of libsbuf that rsync uses.  macOS 11 doesn't have the
 * library.
 */

#pragma once

#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>

struct sbuf {
	FILE *stream;
	char *data;
	size_t len;
};

static inline struct sbuf *
sbuf_new_auto(void)
{
	struct sbuf *s = calloc(1, sizeof(*s));

	if (s != NULL && (s->stream = open_memstream(&s->data, &s->len)) == NULL) {
		free(s);
		s = NULL;
	}
	return (s);
}

static inline int
sbuf_bcat(struct sbuf *s, const void *data, size_t len)
{
	return (fwrite(data, 1, len, s->stream) == len ? 0 : -1);
}

static inline int
sbuf_cat(struct sbuf *s, const char *str)
{
	return (fputs(str, s->stream) == EOF ? -1 : 0);
}

static inline int
sbuf_putc(struct sbuf *s, int c)
{
	return (fputc(c, s->stream) == EOF ? -1 : 0);
}

static inline int
sbuf_printf(struct sbuf *s, const char *fmt, ...)
{
	va_list ap;
	int ret;

	va_start(ap, fmt);
	ret = vfprintf(s->stream, fmt, ap);
	va_end(ap);
	return (ret < 0 ? -1 : 0);
}

static inline ssize_t
sbuf_len(struct sbuf *s)
{
	if (s->stream != NULL && fflush(s->stream) != 0)
		return (-1);
	return (s->len);
}

/* Ends the writing.  The data is only complete after this. */
static inline int
sbuf_finish(struct sbuf *s)
{
	int failed = ferror(s->stream);

	failed |= fclose(s->stream);
	s->stream = NULL;
	return (failed ? -1 : 0);
}

static inline char *
sbuf_data(struct sbuf *s)
{
	return (s->data);
}

static inline void
sbuf_delete(struct sbuf *s)
{
	if (s->stream != NULL)
		(void)fclose(s->stream);
	free(s->data);
	free(s);
}
