typedef long lab_id;
struct lab_point { int x; int y; int z; };
struct lab_holder { lab_id id; struct lab_point p; };
extern struct lab_point lab_origin;
struct lab_point lab_make(lab_id id);
int lab_use(struct lab_holder *h);
