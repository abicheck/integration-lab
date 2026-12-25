#pragma once
struct Base { int tag; };
struct Extra { int more; };
struct Same : Base, Extra { int own; };
struct Reordered : Base, Extra { int own; };
struct Rooted : Base { int own; };
struct Pinned { int a; };
struct Holder {
    int size() const;
    int take() &;
    static int make(int x);
};
int use(Same *, Reordered *, Rooted *, Holder *);
int pass(Pinned p);
