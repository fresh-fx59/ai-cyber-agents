def replace_between(file_path, start_line, end_line, replacement_text):
    with open(file_path, 'r', encoding='utf-8') as file:
        lines = file.readlines()

    start_index = start_line - 1
    end_index = end_line - 1

    # Проверка корректности индексов
    if start_index < 0 or end_index >= len(lines) or start_index > end_index:
        raise ValueError("Некорректные номера строк")

    # Замена содержимого между указанными строками
    new_lines = lines[:start_index] + [replacement_text + '\n'] + lines[end_index + 1:]

    with open(file_path, 'w', encoding='utf-8') as file2:
        file2.writelines(new_lines)
        file2.flush()