import os

from dotenv import load_dotenv

from persistent_ssh_client import PersistentSSHClient

if __name__ == "__main__":
    #if .env не загружаются
    load_dotenv(r"C:\Users\User\PycharmProjects\SberCyberHack\.env", override=True)
    ssh = PersistentSSHClient(
        host=os.getenv("SERVER_HOST"),
        port=os.getenv("SERVER_PORT"),
        username=os.getenv("SERVER_USERNAME"),
        password=os.getenv("SERVER_PWD"),
        reconnect_attempts=3,
        reconnect_delay=5  # Задержка между реконнектами секунд
    )

    # Выполнить команду и получить ответ
    stdin, stdout, stderr = ssh.exec_command("ls -l")
    print(f"Вывод: {stdout.read().decode()}")
    print(f"Ошибки: {stderr.read().decode()}")

    # Скачивание файла
    # ssh.download_file(remote_path="/remote/path/to/file.txt", local_path="./local_file.txt")

    # Пример параллельного использования
    # def download_in_thread(thread_id):
    #     ssh.download_file(remote_path=f"/remote/path/to/file{thread_id}.txt", local_path=f"./local_file{thread_id}.txt")
    #
    # threads = []
    # for i in range(3):  # 3 параллельных потока
    #     t = threading.Thread(target=download_in_thread, args=(i,))
    #     threads.append(t)
    #     t.start()
    #
    # for t in threads:
    #     t.join()

    # Обязательно закрыть коннект!
    ssh.close()