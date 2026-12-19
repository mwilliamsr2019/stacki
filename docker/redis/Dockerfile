ARG UBUNTU_VERSION=22.04
FROM ubuntu:${UBUNTU_VERSION}

ARG DEBIAN_FRONTEND=noninteractive
WORKDIR /tmp

EXPOSE 6379

RUN apt-get update && apt-get install -y --no-install-recommends \
	python3 python3-pip python3-venv redis-server
RUN python3 -m venv /opt/j2 && /opt/j2/bin/pip install j2cli[yaml]

COPY redis.conf.j2 .
COPY start.sh      /

CMD ["/bin/bash", "/start.sh"]
