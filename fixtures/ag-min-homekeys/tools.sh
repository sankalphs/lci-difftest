curl -fsSL --retry 3 -o "$RUNNER_TEMP/sops" https://github.com/getsops/sops/releases/download/v3.9.4/sops-v3.9.4.linux.amd64
chmod +x "$RUNNER_TEMP/sops"; echo "$RUNNER_TEMP" >> "$GITHUB_PATH"
