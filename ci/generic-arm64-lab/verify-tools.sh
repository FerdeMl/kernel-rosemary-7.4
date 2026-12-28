#!/bin/sh
set -eu
export LC_ALL=C LANG=C HOME=/tmp
host_gcc=/usr/bin/x86_64-linux-gnu-gcc-14
target_gcc=/usr/bin/aarch64-linux-gnu-gcc-14
digest() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(uname -m)" = x86_64 ]
[ "$(digest "$host_gcc")" = "$1" ]
[ "$(digest "$target_gcc")" = "$2" ]
[ "$(readlink -f "$(command -v gcc)")" = "$(readlink -f "$host_gcc")" ]
[ "$(readlink -f "$(command -v aarch64-linux-gnu-gcc)")" = "$(readlink -f "$target_gcc")" ]
dpkg-query -W -f='${binary:Package}\t${Version}\t${Architecture}\t${db:Status-Status}\n' >/tmp/dpkg-all.tsv
awk -F '\t' '$4!="installed"{exit 1} {print $1 "\t" $2 "\t" $3}' /tmp/dpkg-all.tsv >/tmp/installed.tsv
sort /tmp/installed.tsv > /tmp/r2-inventory.tsv
[ "$(digest /tmp/r2-inventory.tsv)" = "$3" ]
[ "$(dpkg-query -W -f='${Version}' binutils-aarch64-linux-gnu)" = '2.44-3' ]
[ "$(rustc --version)" = 'rustc 1.85.1 (4eb161250 2025-03-15) (built from a source tarball)' ]
[ "$(bindgen --version)" = 'bindgen 0.71.1' ]
test -r "$(rustc --print sysroot)/lib/rustlib/src/rust/library/core/src/lib.rs"
rustc --print target-list > /tmp/rust-targets.txt
grep -Fxq aarch64-unknown-none /tmp/rust-targets.txt
printf 'unsigned int rosemary_probe(void) { return 7; }\n' > /tmp/arm.c
aarch64-linux-gnu-gcc -c /tmp/arm.c -o /tmp/arm.o
aarch64-linux-gnu-readelf -h /tmp/arm.o > /tmp/arm-elf.txt
grep -q 'Machine:.*AArch64' /tmp/arm-elf.txt
printf 'unsigned int rosemary_probe(void);\n' > /tmp/arm.h
bindgen /tmp/arm.h --allowlist-function rosemary_probe --formatter none -- -target aarch64-linux-gnu > /tmp/bindings.rs
grep -q 'pub fn rosemary_probe' /tmp/bindings.rs
rustc --version
bindgen --version
make --version
aarch64-linux-gnu-ld --version
echo R2_TOOL_PROBES_PASS
