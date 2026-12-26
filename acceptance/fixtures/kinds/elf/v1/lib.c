// The linker-level contract: symbol kinds, versions, thread-local storage.
int lab_a(void) { return 1; }
int lab_b(void) { return 2; }
int lab_table[4] = {1, 2, 3, 4};
_Thread_local int lab_errno;
int lab_c(void) { return 2; }
