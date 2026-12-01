FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates git cmake g++ make libvulkan-dev glslc spirv-headers mesa-vulkan-drivers vulkan-tools ffmpeg curl
RUN git clone --depth 1 https://github.com/ggml-org/whisper.cpp /w && cmake -S /w -B /w/build -DGGML_VULKAN=1 -DCMAKE_BUILD_TYPE=Release && cmake --build /w/build -j12
