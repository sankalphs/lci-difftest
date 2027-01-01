. /etc/os-release
echo "DIFF::args=$# [$1] $INPUT_ARG $PWD"
echo "os=$ID" >> "$GITHUB_OUTPUT"
echo "DOCK_ENV=set" >> "$GITHUB_ENV"
echo written > from-docker.txt
