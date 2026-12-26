// The linker-level contract: symbol kinds, versions, thread-local storage.
int lab_a(void) { return 1; }
int lab_b(void) { return 2; }
int lab_table[8] = {1, 2, 3, 4};
_Thread_local long lab_errno;
static int (*pick(void))(void) { return lab_b; }
int lab_c(void) __attribute__((ifunc("pick")));
