#pragma once

// The header is the same in v1 and v2. In v2 close.cc defines LAB_TRACE before
// it includes this file, so the library disagrees with itself, and with its
// users, about the size of lab_options.
struct lab_options {
    int level;
#ifdef LAB_TRACE
    int trace;
#endif
};

int lab_open(const lab_options *options);
int lab_close(const lab_options *options);
