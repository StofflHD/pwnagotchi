#!/bin/bash -e

# Drop build-time caches left in /root by the Go and pip builds of earlier
# substages. They are not needed at runtime, and pi-gen sizes the image from
# the apparent rootfs size, so ~500 MB of small cache files can push the
# export over the root partition margin ("No space left on device").
echo -e "\e[32m### Removing build caches ###\e[0m"
rm -rf "${ROOTFS_DIR}/root/.cache/go-build" \
       "${ROOTFS_DIR}/root/.cache/pip" \
       "${ROOTFS_DIR}/root/go/pkg"
