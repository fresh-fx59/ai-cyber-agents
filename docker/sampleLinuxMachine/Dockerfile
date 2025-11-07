# File: Dockerfile
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

# # Install essential tools
RUN apt-get update && apt-get install -y openssh-server sudo

# Enable host keys
RUN sed -i 's/#HostKey/HostKey/' /etc/ssh/sshd_config

# Create test user
RUN useradd -ms /bin/bash tester && echo 'tester:password' | chpasswd && adduser tester sudo

# Setup SSH (optional for real log entries)
RUN mkdir /var/run/sshd

# Copy scripts
WORKDIR /home/tester
COPY . /home/tester/app
RUN chown -R tester:tester /home/tester/app

USER tester
WORKDIR /home/tester/shared
ENV PATH="/home/tester/.local/bin:${PATH}"

EXPOSE 22

USER root
CMD ["/bin/bash", "-c", "ssh-keygen -A && exec /usr/sbin/sshd -D & tail -f /dev/null"]