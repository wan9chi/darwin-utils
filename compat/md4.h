/* The names of libmd's MD4 functions, for those of CommonCrypto. */

#pragma once

#include <CommonCrypto/CommonDigest.h>

typedef CC_MD4_CTX MD4_CTX;

#define	MD4Init(ctx)			CC_MD4_Init(ctx)
#define	MD4Update(ctx, data, len)	CC_MD4_Update(ctx, data, len)
#define	MD4Final(digest, ctx)		CC_MD4_Final(digest, ctx)
