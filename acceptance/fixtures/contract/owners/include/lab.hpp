#pragma once
namespace lab {
int open(int flags);
int probe(int value);
namespace priv { int helper(int value); }
}
