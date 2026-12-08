# Vendored IEEE 1752.1 schemas

Local copies of the IEEE 1752.1 (Open mHealth) schemas the validator needs, taken from
https://opensource.ieee.org/omh/1752 at commit `b24bdef4fdc1ad89c36b3e6e7dec2e9744360c32` (files under `schemas/`).
They are licensed under the Apache License 2.0, see [LICENSE](LICENSE).

The validator resolves `https://opensource.ieee.org/omh/1752/-/raw/main/schemas/...` refs to these
files instead of downloading them, so validation does not depend on that server being reachable.

To update, copy the same files from a newer checkout of that repository.
