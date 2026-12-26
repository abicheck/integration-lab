#pragma once

namespace abicheck_lab {

// Stable public ABI used by the GitHub Actions test matrix.
class Calculator {
 public:
  Calculator() = default;
  int add(int left, int right) const;

 private:
  // Source/API break with NO binary break: access is not part of the
  // mangled name, so every already-linked binary keeps working while every
  // caller that names Calculator::multiply stops compiling. This is the
  // L4-only case -- invisible at binary depth, caught at header depth.
  int multiply(int left, int right) const;
};

int api_version();

}  // namespace abicheck_lab
