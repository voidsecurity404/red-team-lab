# Attacker box — your entry point into the lab network.
# Lightweight Alpine with the core offensive tooling.
FROM docker.io/library/alpine:3.21

RUN apk add --no-cache \
      nmap nmap-scripts \
      curl wget \
      bind-tools \
      samba-client \
      netcat-openbsd \
      openssh-client \
      python3 py3-pip \
      iproute2 iputils \
      john \
      proxychains-ng \
      sshpass \
      bash less jq git \
    && echo "alias ll='ls -la'" >> /root/.bashrc

COPY wordlists/lab.txt /usr/share/wordlists/lab.txt
# Pure-Python crypt cracker — works on CPUs without AVX2 (this lab host is an
# AMD E2-3800: AVX but no AVX2, so the SIMD john/hashcat builds will not run).
COPY crack.py /usr/local/bin/crack
RUN chmod +x /usr/local/bin/crack

WORKDIR /root
CMD ["sleep", "infinity"]
