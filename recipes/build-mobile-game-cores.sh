#!/usr/bin/env bash
# Android 随附游戏使用的 NES / Mega Drive 核心。源码与构建缓存均留在外置构建目录。
set -euo pipefail
destination="$1"
sdk="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
ndk="${ANDROID_NDK_HOME:-$sdk/ndk/29.0.14206865}"
toolchain="$ndk/toolchains/llvm/prebuilt/darwin-x86_64/bin"
cache="${ARCADE_GAME_CORES_DIR:-/Volumes/GM9000/BuildTargets/tasks/continue-community-games-mobile}"
mkdir -p "$destination" "$cache"
for entry in 'fceumm libretro/libretro-fceumm fb919fb6fa881aaa6279b765d480220579e5c606 unix'; do
  read -r name repository revision platform <<< "$entry"
  source="$cache/$name"
  if [[ ! -d "$source/.git" ]]; then
    git clone --recursive "https://github.com/$repository.git" "$source"
    git -C "$source" checkout "$revision"
    git -C "$source" submodule update --init --recursive
  fi
  [[ "$(git -C "$source" rev-parse HEAD)" == "$revision" ]] || { echo "$name 源码不是固定版本 $revision" >&2; exit 1; }
  make -C "$source" -f Makefile.libretro -j6 "platform=$platform" ARCH=aarch64 \
    "CC=$toolchain/aarch64-linux-android28-clang" "CXX=$toolchain/aarch64-linux-android28-clang++" \
    "AR=$toolchain/llvm-ar" "STRIP=$toolchain/llvm-strip" use_dynarec=0
  "$toolchain/llvm-strip" --strip-unneeded -o "$destination/lib${name}_libretro.so" "$source/${name}_libretro.so"
done

source="$cache/clownmdemu"
revision=bd9ae56b77a5e3a4f8464cebe4d8b71fdeca4228
if [[ ! -d "$source/.git" ]]; then
  git clone --recursive https://github.com/Clownacy/clownmdemu-libretro.git "$source"
  git -C "$source" checkout "$revision"
  git -C "$source" submodule update --init --recursive
fi
[[ "$(git -C "$source" rev-parse HEAD)" == "$revision" ]] || { echo "ClownMDEmu 源码不是固定版本 $revision" >&2; exit 1; }
patch="$(cd "$(dirname "$0")" && pwd)/patches/clownmdemu-cold-restore-colour.patch"
if ! git -C "$source" apply --reverse --check "$patch" 2>/dev/null; then
  git -C "$source" apply "$patch"
fi
cmake="$sdk/cmake/3.22.1/bin/cmake"
"$cmake" -G Ninja -S "$source" -B "$cache/clownmdemu-build" \
  "-DCMAKE_MAKE_PROGRAM=$sdk/cmake/3.22.1/bin/ninja" "-DCMAKE_TOOLCHAIN_FILE=$ndk/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-28 -DCMAKE_BUILD_TYPE=Release
"$cmake" --build "$cache/clownmdemu-build" -j6
"$toolchain/llvm-strip" --strip-unneeded -o "$destination/libclownmdemu_libretro.so" "$cache/clownmdemu-build/clownmdemu_libretro.so"
