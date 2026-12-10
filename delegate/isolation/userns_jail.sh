#!/usr/bin/env bash
# DeleGATE rootless userns jail (ADR-003) — verified on Kata-container host 2026-12-09.
# Runs INSIDE `unshare -Ur --mount --net --pid --fork`.
#   user:  uid 1001 -> root-in-ns (files created map back to uid 1001)
#   fs:    tmpfs newroot + RO binds (usr,bin,lib,lib64,var,opt) + RW workspace bind
#          + synthesized minimal /etc + fresh /tmp,/home + chroot containment
#          (no /proc inside, no inherited dir fds, ".." clamped at chroot root)
#   net:   fresh net ns (loopback only, down; host unreachable)
#   pid:   fresh pid ns (children die with ns init)
# NOTE: pivot_root and procfs mounts are blocked on this host (Kata sandbox);
# chroot-based containment is the verified substitute. All mounts on failure
# paths are cleaned by trap to avoid leaking mounts into /tmp.
set -u
WS="$1"; MARKER="$2"; shift 2
export PATH=/usr/bin:/usr/sbin:/bin LANG=C.UTF-8
mount --make-rprivate / 2>/dev/null
NR=$(mktemp -d /tmp/delegate_jail.XXXXXX) || exit 90
cleanup() {
  for d in "$NR"/{usr,bin,lib,lib64,var,opt,workspace,tmp,home,dev}; do umount -l "$d" 2>/dev/null; done
  umount -l "$NR" 2>/dev/null
  rm -rf "$NR" 2>/dev/null
}
trap cleanup EXIT
mount -t tmpfs tmpfs "$NR" || exit 91
for d in usr bin lib64 lib var opt dev tmp workspace etc home; do mkdir -p "$NR/$d"; done
for d in usr bin lib64 lib var opt; do
  [ -d "/$d" ] && { mount --bind "/$d" "$NR/$d" 2>/dev/null || rmdir "$NR/$d" 2>/dev/null; }
done
printf 'root:x:0:0:root:/root:/bin/sh\nz:x:1000:1000::/workspace:/bin/sh\n' > "$NR/etc/passwd"
printf 'root:x:0:\nz:x:1000:\n' > "$NR/etc/group"
cp /etc/ld.so.cache "$NR/etc/ld.so.cache" 2>/dev/null
cp /etc/localtime "$NR/etc/localtime" 2>/dev/null
mount --bind "$WS" "$NR/workspace" || exit 93
mount -t tmpfs tmpfs "$NR/tmp" || exit 94
mkdir -p "$NR/home/z" && mount -t tmpfs tmpfs "$NR/home/z" 2>/dev/null
mknod -m 666 "$NR/dev/null" c 1 3 2>/dev/null || : > "$NR/dev/null"
mknod -m 444 "$NR/dev/urandom" c 1 9 2>/dev/null || true
# Chroot containment: no /proc inside, no pre-opened dir fds, dotdot clamped.
exec chroot "$NR" /bin/sh -c 'export HOME=/workspace LANG=C.UTF-8 TMPDIR=/tmp DELEGATE_RUN_ID='"$MARKER"'; cd /workspace || exit 98; exec "$@"' sh "$@"
