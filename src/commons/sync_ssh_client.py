import logging
import re
from typing import Final

import paramiko

from src.commons.util import config_loader

log: Final = logging.getLogger(__name__)

class SyncSshClient:
    def __init__(self, host, username, password=None, key_filename=None, port=None):
        self.host = host
        self.username = username
        self.password = password
        self.key_filename = key_filename
        self.port = port
        self.client = None
        self.connect()

    def connect(self):
        """Establishes an SSH connection"""
        if not config_loader.load_config()['ssh']['enabled']:
            return
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self.client.connect(
            hostname=self.host,
            port=self.port,
            username=self.username,
            password=self.password,
            key_filename=self.key_filename,
            timeout=config_loader.load_config()['timeout']['ssh']
        )

        stdin, stdout, stderr = self.client.exec_command("sudo pwd", get_pty=True)
        stdin.write(self.password + "\n")
        stdin.flush()
        log.debug(f"stdout: {stdout.read().decode()}")
        err = stderr.read().decode()
        if err is not None and err != "":
            raise RuntimeError(f"stderr: {err}")

    def execute(self, command: str):
        """Executes a command on the remote host"""
        if self.client is None:
            raise RuntimeError("SSH connection not established")
        stdin, stdout, stderr = self.client.exec_command(command, get_pty=True)
        if "sudo " in command:
            stdin.write(self.password + "\n")
            stdin.flush()

        result = stdout.read().decode()
        result = result.replace("[sudo] password for admin:", "")
        result = result.replace(self.password, "")
        result = re.sub("\n\n", "", result)
        log.debug(f"stdout: {result}")
        err = stderr.read().decode()
        if err is not None and err != "":
            raise RuntimeError(f"stderr: {err}")
        return result

    def execute_passwd(self, username, password):
        log.info(f"Changing UNIX password {username}")
        chan = self.client.invoke_shell()
        chan.send(f"sudo passwd {username}\n")
        chan.send(self.password + "\n")
        buff = ''
        while not buff.endswith("New password: "):
            buff += chan.recv(1024).decode()
        chan.send(password + "\n")
        log.debug("buffer" + chan.recv(1024).decode())
        chan.send(password + "\n")

    def execute_smbpasswd(self, username, password):
        log.info(f"Changing SMB password {username}")
        chan = self.client.invoke_shell()
        chan.send(f"sudo smbpasswd {username}\n")
        chan.send(self.password + "\n")
        buff = ''
        while "New SMB password:" not in buff:
            buff += chan.recv(1024).decode()
        chan.send(password + "\n")
        while "Retype new SMB password:" not in buff:
            buff += chan.recv(1024).decode()
        chan.send(password + "\n")
        print("buff: " + chan.recv(1024).decode())

    def execute_sudo(self, command: str):
        """Executes a command on the remote host"""
        if self.client is None:
            raise RuntimeError("SSH connection not established")
        stdin, stdout, stderr = self.client.exec_command("sudo -S " + command)
        stdin.write(self.password + "\n")
        stdin.flush()
        return stdout.read().decode()

    def close(self):
        """Closes the SSH connection"""
        if self.client:
            self.client.close()
            self.client = None