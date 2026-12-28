#!/bin/sh
set -eu
export LC_ALL=C LANG=C DEBIAN_FRONTEND=noninteractive
cd /preflight-stage
# Prevent package service startup in the isolated staging root.
printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d
chmod 0755 /usr/sbin/policy-rc.d
set -- /packages/*.deb
[ "$#" -eq 234 ]
# Keep APT package acquisition local. The file worker resolves each already
# verified absolute .deb path; --no-download skips that worker.
mkdir /preflight-stage/empty-sources.d /preflight-stage/local-methods
: > /preflight-stage/empty.list
ln -s /usr/lib/apt/methods/file /preflight-stage/local-methods/file
ln -s /usr/lib/apt/methods/copy /preflight-stage/local-methods/copy
apt_offline() {
    apt-get --no-remove --no-upgrade --no-install-recommends \
      -o APT::Get::Download=true \
      -o Dir::Etc::sourcelist=/preflight-stage/empty.list \
      -o Dir::Etc::sourceparts=/preflight-stage/empty-sources.d \
      -o Dir::Bin::Methods=/preflight-stage/local-methods "$@"
}
apt_offline --simulate install "$@" > /preflight-stage/apt-simulation.txt
if grep -Eq '^Remv |^Inst [^ ]+ \[' /preflight-stage/apt-simulation.txt; then
    echo "Unexpected removal/update in simulation" >&2
    exit 1
fi
apt_offline --assume-yes install "$@"
dpkg --audit > /preflight-stage/dpkg-audit.txt
test ! -s /preflight-stage/dpkg-audit.txt
dpkg-query -W -f='${binary:Package}\t${Version}\t${Architecture}\t${db:Status-Status}\n' \
  > /preflight-stage/dpkg-all.tsv
awk -F '\t' '$4!="installed"{exit 1} {print $1 "\t" $2 "\t" $3}' /preflight-stage/dpkg-all.tsv \
  > /preflight-stage/dpkg-installed.tsv
LC_ALL=C sort /preflight-stage/dpkg-installed.tsv > /preflight-stage/actual-r2-inventory.tsv
cmp /preflight-stage/expected-r2-inventory.tsv /preflight-stage/actual-r2-inventory.tsv
# Package copies are a read-only build mount. Clean only this staging root's caches.
apt-get clean
