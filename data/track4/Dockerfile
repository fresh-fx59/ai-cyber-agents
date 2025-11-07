FROM ubuntu:22.04

RUN apt-get update && \
    apt-get install -y openssh-server && \
    mkdir /var/run/sshd

RUN echo 'root:rootpassword' | chpasswd
RUN sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config

# Copy pom.xml to /test directory inside the container
COPY pom.xml /test/pom.xml

EXPOSE 22

CMD ["/usr/sbin/sshd", "-D"]
