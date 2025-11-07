import json
import logging
import os
import subprocess
from typing import Final

from src.commons.util import utils

log: Final = logging.getLogger(__name__)

def extract(file_path, start_line, end_line):
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            lines = file.readlines()

        # Проверка корректности диапазона строк
        if start_line < 1 or end_line > len(lines) or start_line > end_line:
            raise ValueError("Некорректный диапазон строк")

        selected_lines = lines[start_line - 1:end_line]

        return ''.join(selected_lines)

    except FileNotFoundError:
        return f"Ошибка: Файл не найден по пути {file_path}"
    except Exception as e:
        return f"Ошибка при обработке файла: {str(e)}"


def scan_file(file_path):
    if not os.path.exists(file_path):
        print(f"Ошибка: Путь '{file_path}' не существует.")
        return None
    command = [
        'semgrep', 'scan',
        '--config', 'auto',  # Конфиг правил
        '--json',  # Вывод в JSON
        '--verbose',  # Детальный вывод в консоль (прогресс, логи)
        '--jobs=4',  # количество воркеров
        # выводить fixed_lines ака предложение по фиксу в результат(без использования фикса автоматически)
        '--autofix',
        '--dryrun',
        file_path  # Путь для сканирования
    ]

    try:
        result = subprocess.run(
            command,
            encoding='utf-8',
            capture_output=True,  # Захватываем stdout и stderr
            text=True,  # В строковом формате
            check=True  # Выбросит исключение при ошибке
        )

        if result.returncode == 0:
            findings = json.loads(result.stdout)
            log.info(f"Найдено проблем всех уровней критичности: {len(findings['results'])}")
            critical_counter = 0
            for finding in findings['results']:
                severity = finding['extra']['severity']
                if severity == 'ERROR' or severity == 'WARNING' or severity == 'CRITICAL':
                    critical_counter += 1
            log.info(f"Найдено {critical_counter} проблем уровня критичности ERROR, WARNING, CRITICAL")
            for finding in findings['results']:
                severity = finding['extra']['severity']
                if severity == 'ERROR' or severity == 'WARNING' or severity == 'CRITICAL':
                    path_to_file = finding['path']
                    return {
                        'check_id': finding['check_id'],
                        'path': finding['path'],
                        'start_line': finding['start']['line'],
                        'end_line': finding['end']['line'],
                        'message': finding['extra']['message'],
                        'severity': finding['extra']['severity'],
                        'code': extract(path_to_file, finding['start']['line'], finding['end']['line'])
                    }
        else:
            print(f"Ошибка: {result.stderr}")
        return None
    except subprocess.CalledProcessError as e:
        print(f"Ошибка выполнения Semgrep: {e}")
        print(f"Stderr: {e.stderr}")
        return None
    except json.JSONDecodeError:
        print("Ошибка парсинга JSON из вывода Semgrep.")
        return None
    except KeyError as e:
        print(f"Ошибка в структуре JSON от Semgrep: Отсутствует ключ {e}.")
        return None


def scan_with_semgrep(project_path, config='auto') -> set[str]:
    log.info("Start scanning folders with semgrep")
    """
    Сканирует указанный путь проекта с помощью Semgrep.

    :param project_path: Путь к директории или файлу для сканирования (абсолютный или относительный).
    :param output_json_file: Имя файла для сохранения JSON-результатов.
    :param simple_output_json_file: Имя файла для сохранения упрощенных JSON-результатов.
    :param config: Конфигурация правил (например, 'auto', 'p/python' или путь к YAML-файлу).
    :return: Путь к сохранённому JSON-файлу или None при ошибке.
    """
    if not os.path.exists(project_path):
        print(f"Ошибка: Путь '{project_path}' не существует.")
        return None

    # Формируем команду Semgrep. https://semgrep.dev/docs/cli-reference
    command = [
        'semgrep', 'scan',
        '--config', config,  # Конфиг правил
        '--json',  # Вывод в JSON
        '--verbose',  # Детальный вывод в консоль (прогресс, логи)
        '--jobs=4',  # количество воркеров
        # выводить fixed_lines ака предложение по фиксу в результат(без использования фикса автоматически)
        '--autofix',
        '--dryrun',
        project_path  # Путь для сканирования
    ]

    try:
        result = subprocess.run(
            command,
            encoding='utf-8',
            capture_output=True,  # Захватываем stdout и stderr
            text=True,  # В строковом формате
            check=True  # Выбросит исключение при ошибке
        )

        problematic_files = set()
        # Вытигиваем только полезную инфу(остальное есть в полном файле)
        if result.returncode == 0:
            findings = json.loads(result.stdout)
            print(f"Найдено проблем: {len(findings['results'])}")
            for finding in findings['results']:
                message = finding['extra']['message']
                severity = finding['extra']['severity']
                print(
                    f"Severity: {severity}, Файл: {finding['path']}, Строка: {finding['start']['line']}, Правило: {finding['check_id']}, Message: {message}")
                if severity == 'ERROR' or severity == 'WARNING' or severity == 'CRITICAL':
                    problematic_files.add(finding['path'])
                    custom_json = {
                        'results': [
                            {
                                'check_id': finding['check_id'],
                                'path': finding['path'],
                                'line': finding['start']['line'],
                                'message': finding['extra']['message'],
                                'severity': finding['extra']['severity'],
                                'fixed_lines': finding['extra'].get('fixed_lines', None)
                            }
                            for finding in findings['results']
                        ]
                    }

                    utils.write_str(str(custom_json), 3, __name__ + ".json")
        else:
            print(f"Ошибка: {result.stderr}")
        return problematic_files

    except subprocess.CalledProcessError as e:
        print(f"Ошибка выполнения Semgrep: {e}")
        print(f"Stderr: {e.stderr}")
        return None
    except json.JSONDecodeError:
        print("Ошибка парсинга JSON из вывода Semgrep.")
        return None
    except KeyError as e:
        print(f"Ошибка в структуре JSON от Semgrep: Отсутствует ключ {e}.")
        return None
