#pragma once
// A plugin SDK: users derive from Codec and call through Codec pointers.
class Codec {
public:
    virtual ~Codec();
    virtual int decode(int byte);
    virtual int flush();          // a new slot every subclass's table lacks
    virtual int reset();
};
class Sink {
public:
    virtual ~Sink();
    virtual int write(int byte) = 0;   // subclasses that relied on the default are abstract
    virtual int close();
};
class Clock {                       // had no virtual function: no vptr either
public:
    int now();
    virtual int tick();
    int ticks;
};
class Closed
    final
{
public:
    virtual ~Closed();
};
