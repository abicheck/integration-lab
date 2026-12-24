struct task { int pid; int prio;
#ifdef WITH_CPU
    int cpu;
#endif
    unsigned long flags; };
int task_flags(struct task *t) { return (int)t->flags + t->pid; }
