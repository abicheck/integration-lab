/* The host resolves plugin_init and plugin_run with dlsym. */
int plugin_init(int version) { return version; }
int plugin_run(int job) { return job; }
int plugin_debug(void) { return 0; }
