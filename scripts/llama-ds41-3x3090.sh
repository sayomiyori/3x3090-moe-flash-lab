#!/usr/bin/env bash
# Launch the DeepSeek-V4.1-Flash-1214 GGUF profile on three Ampere GPUs.
set -euo pipefail

usage() {
  printf 'Usage: %s fit LLAMA_BIN_DIR MODEL_GGUF\n' "$0" >&2
  printf '       %s serve LLAMA_BIN_DIR MODEL_GGUF DSPARK_GGUF [PORT]\n' "$0" >&2
  exit 2
}

[[ $# -ge 3 ]] || usage
mode=$1
bin_dir=$2
model=$3

if [[ ! -r "$model" ]]; then
  printf 'Cannot read model: %s\n' "$model" >&2
  exit 1
fi

export CUDA_DEVICE_ORDER=PCI_BUS_ID
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0,1,2}"

# Leave target GPU layers at auto. Keep routed experts in host RAM to fit
# the first shard and subsequent shards together with DSpark on 3×24 GiB.
common=(
  -m "$model"
  --device CUDA0,CUDA1,CUDA2
  -sm layer
  -c 131072 -np 8
  -ctk q8_0 -ctv q8_0 -fa on
  --fit on --cpu-moe --moe-cache-fit
)

case "$mode" in
  fit)
    [[ $# -eq 3 ]] || usage
    # llama-fit-params in b13598 rejects -kvu.
    exec "$bin_dir/llama-fit-params" "${common[@]}"
    ;;
  serve)
    [[ $# -ge 4 && $# -le 5 ]] || usage
    draft=$4
    port=${5:-8091}
    if [[ ! -r "$draft" ]]; then
      printf 'Cannot read DSpark GGUF: %s\n' "$draft" >&2
      exit 1
    fi
    exec "$bin_dir/llama-server" "${common[@]}" \
      -md "$draft" --spec-type draft-dspark -ngld 99 -kvu \
      --alias deepseek-v4.1-flash-1214 --host 127.0.0.1 --port "$port"
    ;;
  *)
    usage
    ;;
esac
