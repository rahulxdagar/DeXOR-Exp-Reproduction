#!/usr/bin/env bash
# Record the test machine and software versions (no serial numbers or user data).
#
#   scripts/machine_info.sh            writes results/machine/machine_info.txt
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
IMAGE="maven:3.9.9-eclipse-temurin-8@sha256:e20e4fc05fb5480c884a1f750c362ed0e91aca15cec5736e12796713710ec9b3"
NATIVE_JAVA="${NATIVE_JAVA:-/opt/homebrew/opt/openjdk/bin/java}"
mkdir -p results/machine
{
  echo "recorded: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "## hardware"
  system_profiler SPHardwareDataType 2>/dev/null \
    | grep -E "Model Name|Model Identifier|Chip|Total Number of Cores|Memory:" | sed 's/^ *//'
  echo "Storage: $(system_profiler SPStorageDataType 2>/dev/null | grep -m1 'Medium Type' | sed 's/^ *//'), $(system_profiler SPStorageDataType 2>/dev/null | grep -m1 'File System' | sed 's/^ *//')"
  echo "## operating system"
  echo "$(sw_vers -productName) $(sw_vers -productVersion) (build $(sw_vers -buildVersion)), kernel $(uname -sr), $(uname -m)"
  echo "## docker"
  docker version --format 'Docker client {{.Client.Version}}, server {{.Server.Version}}'
  docker info --format 'Docker VM: {{.OperatingSystem}}, Linux {{.KernelVersion}}, {{.NCPU}} CPUs, {{.MemTotal}} bytes memory, storage driver {{.Driver}}'
  echo "Runs limited to 1 CPU (--cpu-period=100000 --cpu-quota=100000) and --memory=16g, as in the authors' start.sh"
  echo "## java"
  echo "Docker image: $IMAGE"
  docker run --rm "$IMAGE" java -version 2>&1
  echo "Native: $NATIVE_JAVA"
  "$NATIVE_JAVA" -version 2>&1
  echo "## python (analysis only)"
  .venv/bin/python -I --version
} > results/machine/machine_info.txt
cat results/machine/machine_info.txt
