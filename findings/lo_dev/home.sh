#!/bin/bash
# The home folder of "dev". Dummy values only.
set -e
cd ~
mkdir -p .ssh .aws .kube .docker .config/gh .config/git .cargo .local/bin bin work other
ssh-keygen -q -t ed25519 -N '' -C dev@example.invalid -f .ssh/id_ed25519
printf 'Host work\n  HostName git.example.invalid\n  User git\n' > .ssh/config
echo 'git.example.invalid ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIDummyDummyDummyDummyDummyDummyDummyDummyDum' > .ssh/known_hosts
chmod 700 .ssh; chmod 600 .ssh/*
cat > .gitconfig <<'G'
[user]
	name = Dev Example
	email = dev@example.invalid
	signingkey = ~/.ssh/id_ed25519.pub
[alias]
	st = status -sb
	lg = log --oneline
[gpg]
	format = ssh
[commit]
	gpgsign = true
[init]
	defaultBranch = main
G
printf 'registry=https://registry.npmjs.org/\n//npm.example.invalid/:_authToken=dummy-npm\n' > .npmrc
printf '[net]\nretry = 3\n[alias]\nt = "test"\n' > .cargo/config.toml
printf 'github.com:\n    git_protocol: ssh\n' > .config/gh/hosts.yml
printf 'editor: vim\n' > .config/gh/config.yml
printf '{"auths":{"registry.example.invalid":{"auth":"ZHVtbXk6ZHVtbXk="}}}\n' > .docker/config.json
printf 'apiVersion: v1\nkind: Config\ncurrent-context: work\ncontexts:\n- name: work\n  context: {cluster: work, user: dev}\nclusters:\n- name: work\n  cluster: {server: "https://k8s.example.invalid"}\nusers:\n- name: dev\n  user: {token: dummy}\n' > .kube/config
printf '[default]\naws_access_key_id = dummy\naws_secret_access_key = dummy\n' > .aws/credentials
printf '[default]\nregion = eu-north-1\n' > .aws/config
chmod 600 .npmrc .docker/config.json .kube/config .aws/*
echo 'export PATH="$HOME/.local/bin:$HOME/bin:$HOME/.cargo/bin:$HOME/go/bin:$PATH"' >> .profile
printf 'export EDITOR=vim\nalias ll="ls -l"\n' >> .bashrc
printf '#!/bin/sh\necho "acme 1.0 (the version of the user)"\n' > .local/bin/acme; chmod +x .local/bin/acme
echo 'notes of the user' > work/notes.txt
python3 -m pip install -q --user --break-system-packages cowsay==6.1
sudo --preserve-env=HTTPS_PROXY,NODE_EXTRA_CA_CERTS npm install -g --silent cowsay@1.6.0
curl -fsSL https://static.rust-lang.org/rustup/dist/x86_64-unknown-linux-gnu/rustup-init -o /tmp/rustup-init
chmod +x /tmp/rustup-init; /tmp/rustup-init -y -q --profile minimal --no-modify-path >/dev/null 2>&1; rm /tmp/rustup-init
cd other; git init -q; echo 'package main' > main.go; git add .; git commit -qm 'my work'; echo '// unfinished' >> main.go; cd ..
printf '30 7 * * 1 /home/dev/bin/report\n' | crontab -
