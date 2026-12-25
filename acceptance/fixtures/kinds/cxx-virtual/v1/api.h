#pragma once
// A plugin SDK: users derive from Codec and call through Codec pointers.
class Codec {
public:
    virtual ~Codec();
    virtual int decode(int byte);
    virtual int reset();
};
class Sink {
public:
    virtual ~Sink();
    virtual int write(int byte);
    int close();
};
class Clock {                       // had no virtual function: no vptr either
public:
    int now();
    int ticks;
};
class Closed
{
public:
    virtual ~Closed();
};
