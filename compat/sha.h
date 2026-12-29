/*
 * The SHA-1 half of libmd's sha.h, on top of CommonCrypto like its sha256.h.
 * libmd's own sha.h is derived from SSLeay, whose license has an advertising
 * clause.
 */
#pragma once
#include <CommonCrypto/CommonDigest.h>
#include <sys/types.h>
#define SHA_DIGEST_LENGTH CC_SHA1_DIGEST_LENGTH
#define SHA1_CTX CC_SHA1_CTX
#define SHA1_Init CC_SHA1_Init
#define SHA1_Update CC_SHA1_Update
#define SHA1_Final CC_SHA1_Final
char *SHA1_End(SHA1_CTX *, char *);
char *SHA1_Fd(int, char *);
char *SHA1_FdChunk(int, char *, off_t, off_t);
char *SHA1_File(const char *, char *);
char *SHA1_FileChunk(const char *, char *, off_t, off_t);
char *SHA1_Data(const void *, unsigned int, char *);
