# Использование
- pip install --upgrade pip
- pip install -r requirements.txt
- В конфиге llm.type указать GIGACHAT
- Указать llm.api-key.GIGACHAT
- Установить John the Ripper отсюда https://www.openwall.com/john/
- Скачать wordlist rockyou.txt https://gitlab.com/kalilinux/packages/seclists/-/blob/kali/master/Passwords/Leaked-Databases/rockyou.txt.tar.gz
- Указать bruteforce.john-path соответствующий пути до установленной утилиты (п.3)
- Указать bruteforce.num-cores под кол-во ядер на запускаемой машине
- Указать bruteforce.timeout минуты/часы/дни в зависимости от конфигурации машины, на которой запускается агентная система
- Указать bruteforce.pot-unix-path
- Указать bruteforce.pot-smb-path
- Указать bruteforce.wordlist-path, соответствующий файлику из п.4
- При перезапуске убедиться, что старые процессы john.exe и его subprocesses убиты
- Запустить main.py

# Детали реализации
SMB и UNIX не запускаются параллельно, т.к. есть шанс, что UNIX сбросит пароль у подключения и коннект оборвется