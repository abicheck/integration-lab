#include "msabi.h"
long __attribute__((ms_abi)) lab_read(long token) { return token; }
