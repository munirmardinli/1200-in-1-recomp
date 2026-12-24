# Linux x86-64 builder for 1200-in-1 Recomp.
# The image holds only the toolchain. The project is mounted at run time.
# The ROM is never copied into the image.

FROM ubuntu:24.04

LABEL org.opencontainers.image.description="Linux x86-64 builder for 1200-in-1 Recomp"

ENV DEBIAN_FRONTEND=noninteractive
ENV APPIMAGE_EXTRACT_AND_RUN=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        cmake \
        curl \
        file \
        git \
        ninja-build \
        pkg-config \
        python3 \
        xz-utils \
        zlib1g-dev \
        libsdl2-dev \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL -o /usr/local/bin/appimagetool \
        https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage \
    && chmod +x /usr/local/bin/appimagetool

WORKDIR /work
