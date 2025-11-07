import logging
import os
import threading
import time
from stat import S_ISDIR
from typing import Final

import paramiko
from paramiko.ssh_exception import SSHException, NoValidConnectionsError

log: Final = logging.getLogger(__name__)

class PersistentSSHClient:
    def __init__(self, host, port=22, username=None, password=None, key_filename=None, reconnect_attempts=3,
                 reconnect_delay=5):
        """
        Инициализация SSH-клиента.

        :param host: Хост SSH-сервера.
        :param port: Порт (по умолчанию 22).
        :param username: Имя пользователя.
        :param password: Пароль (если используется парольная аутентификация).
        :param key_filename: Путь к приватному ключу (если используется ключевая аутентификация).
        :param reconnect_attempts: Количество попыток переподключения (n).
        :param reconnect_delay: Задержка между попытками в секундах.
        """
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.key_filename = key_filename
        self.reconnect_attempts = reconnect_attempts
        self.reconnect_delay = reconnect_delay

        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(
            paramiko.AutoAddPolicy())  # Автоматически добавляем ключ хоста (не для продакшена!)

        self.lock = threading.Lock()  # Для синхронизации доступа из нескольких потоков
        self._connect()  # Первичное подключение

    def _connect(self):
        """Внутренний метод для подключения или переподключения."""
        try:
            self.client.connect(
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                key_filename=self.key_filename,
                timeout=10  # Таймаут подключения
            )
            # Включаем keepalive для поддержания соединения
            self.client.get_transport().set_keepalive(60)  # Каждые 60 секунд
            print(f"Подключено к {self.host}:{self.port}")
        except (SSHException, NoValidConnectionsError) as e:
            raise ConnectionError(f"Ошибка подключения: {e}")

    def _ensure_connected(self):
        """Проверяет и восстанавливает соединение, если оно упало."""
        if not self.client.get_transport() or not self.client.get_transport().is_active():
            for attempt in range(self.reconnect_attempts):
                try:
                    print(f"Попытка переподключения {attempt + 1}/{self.reconnect_attempts}...")
                    self._connect()
                    return
                except ConnectionError:
                    time.sleep(self.reconnect_delay)
            raise ConnectionError(f"Не удалось переподключиться после {self.reconnect_attempts} попыток")

    def exec_command(self, command):
        """
        Выполняет команду на удалённом сервере.

        :param command: Команда для выполнения.
        :return: (stdin, stdout, stderr)
        """
        with self.lock:  # Синхронизация для многопоточного доступа
            self._ensure_connected()
            try:
                return self.client.exec_command(command)
            except SSHException as e:
                # Если ошибка во время выполнения, пытаемся переподключиться
                self._ensure_connected()
                return self.client.exec_command(command)  # Повтор после переподключения

    def download_file(self, remote_path, local_path):
        """
        Скачивает файл с удалённого сервера по SFTP.

        :param remote_path: Путь к файлу на удалённом сервере.
        :param local_path: Локальный путь для сохранения файла.
        """
        with self.lock:  # Синхронизация для многопоточного доступа
            self._ensure_connected()
            sftp = None
            try:
                sftp = self.client.open_sftp()
                sftp.get(remote_path, local_path)
                log.debug(f"Файл скачан: {remote_path} -> {local_path}")
            except (SSHException, IOError) as e:
                # Если ошибка (например, соединение упало или файл не найден), переподключаемся и повторяем
                log.warning(f"Ошибка скачивания: {e}. Пытаемся переподключиться...")
                self._ensure_connected()
                sftp = self.client.open_sftp()
                sftp.get(remote_path, local_path)
                log.warning(f"Файл скачан после переподключения: {remote_path} -> {local_path}")
            finally:
                if sftp:
                    sftp.close()

    def download_folder(self, remote_path, local_path):
        """
        Рекурсивно скачивает папку с удалённого сервера по SFTP.

        :param remote_path: Путь к папке на удалённом сервере.
        :param local_path: Локальный путь для сохранения папки.
        """
        with self.lock:  # Синхронизация для многопоточного доступа
            self._ensure_connected()
            sftp = None
            try:
                sftp = self.client.open_sftp()

                # Создаем локальную папку, если она не существует
                os.makedirs(local_path, exist_ok=True)

                # Рекурсивная функция для обхода папки
                def _download_folder_recursive(remote_dir, local_dir):
                    log.debug(f"List dir: {remote_dir}")
                    for item in sftp.listdir_attr(remote_dir):
                        remote_item_path = "/".join([remote_dir, item.filename])
                        local_item_path = os.path.join(local_dir, item.filename)

                        if S_ISDIR(item.st_mode):  # Если это папка
                            os.makedirs(local_item_path, exist_ok=True)
                            _download_folder_recursive(remote_item_path, local_item_path)
                        else:  # Если это файл
                            sftp.get(remote_item_path, local_item_path)
                            print(f"Файл скачан: {remote_item_path} -> {local_item_path}")

                _download_folder_recursive(remote_path, local_path)
                log.info(f"Папка успешно скачана: {remote_path} -> {local_path}")
            finally:
                if sftp:
                    sftp.close()

    def upload_folder(self, local_path, remote_path):
        ''' Uploads the contents of the source directory to the target path. The
            target directory needs to exists. All subdirectories in source are
            created under target.
        '''
        self._ensure_connected()
        sftp = None
        try:
            sftp = self.client.open_sftp()

            def _mkdir_p(sftp_client, remote_directory):
                """Создать директорию рекурсивно (если не существует)."""
                dirs = []
                head = remote_directory
                while len(head) > 1:
                    dirs.append(head)
                    head, _ = os.path.split(head)
                dirs = dirs[::-1]
                for d in dirs:
                    try:
                        sftp_client.stat(d)
                    except FileNotFoundError:
                        sftp_client.mkdir(d)

            def _upload_dir(local_dir, remote_dir):
                _mkdir_p(sftp, remote_dir)
                for item in os.listdir(local_dir):
                    local_item = os.path.join(local_dir, item)
                    remote_item = "/".join([remote_dir, item])
                    if os.path.isdir(local_item):
                        _upload_dir(local_item, remote_item)
                    else:
                        sftp.put(local_item, remote_item)

            _upload_dir(local_path, remote_path)
        finally:
            if sftp:
                sftp.close()

    def close(self):
        """Закрывает соединение."""
        if self.client:
            self.client.close()
            print("Соединение закрыто")