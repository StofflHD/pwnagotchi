#!/bin/bash -e

echo -e "\e[32m### Creating Pwnagotchi folders ###\e[0m"
install -v -d "${ROOTFS_DIR}/etc/pwnagotchi"
install -v -d "${ROOTFS_DIR}/etc/pwnagotchi/log"
install -v -d "${ROOTFS_DIR}/etc/pwnagotchi/conf.d/"
install -v -d "${ROOTFS_DIR}/etc/pwnagotchi/custom-plugins/"
install -v -d "${ROOTFS_DIR}/etc/pwnagotchi/handshakes/"
install -v -d "${ROOTFS_DIR}/etc/pwnagotchi/backups/"
install -v -d "${ROOTFS_DIR}/etc/pwnagotchi/sessions/"
# local fork: install the pwnagotchi package from this checkout instead of
# cloning upstream, so local fixes actually end up in the image
echo -e "\e[32m### Copying local pwnagotchi source ###\e[0m"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
rm -rf "${ROOTFS_DIR}/opt/pwnagotchi"
install -v -d "${ROOTFS_DIR}/opt/pwnagotchi"
cp -a "${REPO_ROOT}/pwnagotchi" "${REPO_ROOT}/pyproject.toml" "${REPO_ROOT}/MANIFEST.in" \
      "${REPO_ROOT}/README.md" "${REPO_ROOT}/LICENSE.md" "${ROOTFS_DIR}/opt/pwnagotchi/"
find "${ROOTFS_DIR}/opt/pwnagotchi" -name '__pycache__' -prune -exec rm -rf {} +
