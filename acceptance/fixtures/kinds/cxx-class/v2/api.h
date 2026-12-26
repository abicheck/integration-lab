#pragma once
struct Base { int tag; };
struct Extra { int more; };
struct Same : Base, Extra { int own; };
struct Reordered : Extra, Base { int own; };
struct Rooted : virtual Base { int own; };
struct Pinned { int a; ~Pinned(); };
struct Holder {
    int size();
    int take() &&;
    int make(int x);
};
int use(Same *, Reordered *, Rooted *, Holder *);
int pass(Pinned p);
