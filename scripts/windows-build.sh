#!/bin/sh
set -eu
# Cross-build a standalone Windows x64 agent on the Linux Render builder.
tools=$(mktemp -d)
curl -fsSL --retry 2 https://go.dev/dl/go1.26.12.linux-amd64.tar.gz -o "$tools/go.tar.gz"
echo "625e6b3f7170876645a980a9c5813c1bba8b3182ba2d06f002b8dcbb599b9f1f  $tools/go.tar.gz" | sha256sum -c -
tar -C "$tools" -xzf "$tools/go.tar.gz"
cd native
export GOPATH="$tools/modules" GOCACHE="$tools/cache" CGO_ENABLED=0
"$tools/go/bin/go" tool rsrc -arch amd64 -manifest student.manifest -o student_windows_amd64.syso
"$tools/go/bin/go" test ./...
GOOS=windows GOARCH=amd64 "$tools/go/bin/go" build -trimpath -buildvcs=false -ldflags="-s -w -H=windowsgui" -o ../LabPulse-Student.exe .
