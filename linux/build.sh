#!/usr/bin/env bash
# Сборка .deb на Linux (нужен dpkg-deb из пакета dpkg)
set -euo pipefail
cd "$(dirname "$0")"

VERSION="$(sed -n 's/^Version: *//p' pkg/DEBIAN/control | head -n1)"

# Права на файлы пакета
chmod 0755 pkg/usr/bin/kion-music pkg/DEBIAN/postinst pkg/DEBIAN/postrm
chmod 0644 pkg/DEBIAN/control \
    pkg/usr/share/kion-music/kion_music.py \
    pkg/usr/share/applications/io.github.nikitaaw.KionMusic.desktop \
    pkg/usr/share/metainfo/io.github.nikitaaw.KionMusic.metainfo.xml
find pkg/usr/share/icons -type f -exec chmod 0644 {} +

# Контрольные суммы
( cd pkg && find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums )

# Сборка
dpkg-deb --root-owner-group --build pkg "kion-music_${VERSION}_all.deb"

echo "Готово: kion-music_${VERSION}_all.deb"
