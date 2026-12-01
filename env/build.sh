#!/usr/bin/env bash
# Builds the two Apache Fineract® images the study runs (kit ADR-0011), with Fineract's own Jib build
# at the pinned commit and the MariaDB driver added:
#   <repo>:<sha>                 the build under test
#   <repo>:<sha>-seeded-defect   the same build with patches/break-idempotency.patch applied
# Default: into the local Docker daemon. PUSH=1: to the registry (needs JIB_USER and JIB_PASSWORD).
# Prints each image's digest; the digest, not this recipe, is what env/versions.lock pins.
set -euo pipefail

SHA=a7ba25277839265ffba896562533a0789daa4db6
REPO="${REPO:-ghcr.io/codeaiforge/fineract}"
PATCH="$(cd "$(dirname "$0")/.." && pwd)/patches/break-idempotency.patch"
SRC="${SRC:-$(mktemp -d)}"

if [ ! -d "$SRC/.git" ]; then
  git -C "$SRC" init -q
  git -C "$SRC" fetch -q --depth 1 https://github.com/apache/fineract.git "$SHA"
  git -C "$SRC" checkout -q FETCH_HEAD
fi
cd "$SRC"
git reset -q --hard "$SHA"
# A shallow clone has no tag for Fineract's version plugin to find. This local one holds x.y.z but is not one,
# so the build is versioned 0.1.0-SNAPSHOT, as any develop commit after 0.0.0 is.
git tag -f 0.0.0-study "$SHA" >/dev/null
# The MariaDB driver beside the PostgreSQL one in the image (version from Fineract's own BOM).
sed -i "s|^        implementation 'org.postgresql:postgresql'$|&\n        implementation 'org.mariadb.jdbc:mariadb-java-client'|" fineract-provider/build.gradle
grep -q "implementation 'org.mariadb.jdbc:mariadb-java-client'" fineract-provider/build.gradle

if [ "${PUSH:-0}" = 1 ]; then
  task=jib; auth=(-Djib.to.auth.username="$JIB_USER" -Djib.to.auth.password="$JIB_PASSWORD")
else
  task=jibDockerBuild; auth=()
fi

build() {
  ./gradlew -q --no-daemon ":fineract-provider:$task" -x test \
    -Djib.to.image="$REPO:$1" -Djib.to.tags="$1" "${auth[@]}"
  echo "$REPO:$1 $(cat fineract-provider/build/jib-image.digest)"
}

build "$SHA"
git apply "$PATCH"
build "$SHA-seeded-defect"
