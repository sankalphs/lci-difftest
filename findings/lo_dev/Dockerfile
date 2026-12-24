# lo-dev: a developer machine that can be thrown away. All values are dummies.
# Build context: this folder plus ca.crt (CA bundle of the proxy), node/ (bin/node, lib/node_modules/{npm,corepack}), go/, gh, uv.
# docker build --network host --build-arg PROXY=127.0.0.1:PORT -t lo-dev .
FROM ubuntu:24.04
ARG PROXY
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8
COPY ca.crt /tmp/ca.crt
RUN mkdir -p /etc/ssl/certs && cp /tmp/ca.crt /etc/ssl/certs/ca-certificates.crt \
 && printf 'Acquire::https::Proxy "http://%s";\n' "$PROXY" > /etc/apt/apt.conf.d/99lo \
 && sed -i 's#http://#https://#' /etc/apt/sources.list.d/ubuntu.sources \
 && mkdir -p /usr/local/share/ca-certificates/lo && awk '/BEGIN CERT/{n++} n{print > ("/usr/local/share/ca-certificates/lo/" n ".crt")}' /tmp/ca.crt && rm /tmp/ca.crt \
 && apt-get update -qq \
 && apt-get install -y -qq --no-install-recommends ca-certificates sudo git openssh-client curl wget jq zip unzip xz-utils gnupg procps iproute2 lsof cron \
      build-essential python3 python3-venv python3-pip ruby ruby-dev openjdk-21-jdk-headless tzdata locales less file rsync netbase software-properties-common unattended-upgrades >/dev/null \
 && update-ca-certificates >/dev/null 2>&1 && apt-get clean; rm -rf /var/lib/apt/lists/archive* /var/lib/apt/lists/security*
COPY node/ /usr/local/
COPY go/ /usr/local/go/
COPY gh uv /usr/local/bin/
COPY systemctl.sh /usr/bin/systemctl
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm; ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx; ln -s ../lib/node_modules/corepack/dist/corepack.js /usr/local/bin/corepack; chmod 755 /usr/bin/systemctl \
 && ln -s /usr/local/go/bin/go /usr/local/go/bin/gofmt /usr/local/bin/ \
 && for d in /usr/share/dotnet /usr/local/lib/android/sdk /opt/ghc /opt/work-tool; do mkdir -p $d && echo "installed by the user" > $d/README; done \
 && echo 'export WORK_TOOL=1' > /etc/profile.d/work.sh && echo '10.1.2.3 intranet.example.invalid' > /etc/hosts.lo \
 && useradd -m -s /bin/bash dev && echo 'dev ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/dev \
 && echo 'Defaults env_keep += "HTTPS_PROXY https_proxy NO_PROXY no_proxy SSL_CERT_FILE NODE_EXTRA_CA_CERTS PIP_CERT REQUESTS_CA_BUNDLE CURL_CA_BUNDLE JAVA_TOOL_OPTIONS"' > /etc/sudoers.d/proxy
USER dev
WORKDIR /home/dev
COPY --chown=dev home.sh /tmp/home.sh
RUN HTTPS_PROXY=http://$PROXY SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt PIP_CERT=/etc/ssl/certs/ca-certificates.crt bash /tmp/home.sh && sudo rm /tmp/home.sh
CMD ["sleep", "infinity"]
