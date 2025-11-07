import logging
from typing import Final

import graph_builder
from src.commons.model import graph_state
from src.commons.model.file_name import FileName
from src.commons.util import utils, config_loader

log: Final = logging.getLogger(__name__)
TRACK_NUM: Final = 3

@utils.log_execution_time
def main():
    logging.basicConfig(level=logging.INFO)

    #Скачиваем папку с файлами проекта
    ssh = utils.get_persistent_ssh()
    remote_path = config_loader.load_config()['semgrep']['remote-path']
    local_path = config_loader.load_config()['semgrep']['local-path']
    ssh.download_folder(remote_path=remote_path, local_path=local_path)

    graph = graph_builder.build_graph()
    state = graph_state.default_graph_state()
    state["track_num"] = TRACK_NUM
    state["initial_state"] = local_path
    result = graph.invoke(state)
    utils.write(result["summary"], TRACK_NUM, FileName.REPORT)
    # ssh.upload_folder(local_path=local_path, remote_path="/home/admin/taskstate-new")
    ssh.upload_folder(local_path=local_path, remote_path=remote_path)

if __name__ == "__main__":
    main()