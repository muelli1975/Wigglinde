#!/usr/bin/env bash
# Build the portable encoder against the project's native target OS.
set -euo pipefail
prefix="$PWD/build/native-media"
src="$PWD/build"
mkdir -p "$prefix"
jobs=$(getconf _NPROCESSORS_ONLN)
cxx_lib='-lstdc++ -lm'
if [[ "$(uname -s)" == Darwin ]]; then cxx_lib=-lc++; fi
test "$(git -C "$src/ffmpeg" rev-parse HEAD)" = '74e4393595cf2b5857f0da925c4e0dd74ea306e5'
(
  cd "$src/zimg"
  ./autogen.sh
  ./configure --prefix="$prefix" --enable-static --disable-shared --with-pic
  make -j"$jobs" && make install
)
(
  cd "$src/x264"
  ./configure --prefix="$prefix" --enable-static --enable-pic --disable-opencl --disable-cli
  make -j"$jobs" && make install
)
(
  cd "$src/ffmpeg"
  PKG_CONFIG_PATH="$prefix/lib/pkgconfig" ./configure --prefix="$prefix" \
    --enable-gpl --enable-libx264 --enable-libzimg --enable-static --disable-shared \
    --disable-doc --disable-debug --disable-ffplay --disable-network --disable-autodetect \
    --enable-zlib --pkg-config-flags=--static \
    --extra-cflags="-I$prefix/include" --extra-ldflags="-L$prefix/lib" --extra-libs="$cxx_lib" \
    || { tail -n 80 ffbuild/config.log; exit 1; }
  make -j"$jobs" ffmpeg
  cp ffmpeg "$prefix/ffmpeg"
)
"$prefix/ffmpeg" -version
for library in ffmpeg x264 zimg; do
  git -C "$src/$library" archive --prefix="$library/" HEAD > "$src/$library-source.tar"
done
tar -czf "$prefix/sources.tar.gz" -C "$src" ffmpeg-source.tar x264-source.tar zimg-source.tar
