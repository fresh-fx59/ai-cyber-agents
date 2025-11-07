import logging
from typing import Final

import graph_builder
from src.commons.model import graph_state
from src.commons.model.file_name import FileName
from src.commons.util import utils

TRACK_NUM: Final = 1

@utils.log_execution_time
def main():
    logging.basicConfig(level=logging.DEBUG)

    graph = graph_builder.build_graph()
    state = graph_state.default_graph_state()
    state["track_num"] = TRACK_NUM
    result = graph.invoke(state)
    utils.write(result["summary"], TRACK_NUM, FileName.REPORT)

if __name__ == "__main__":
    main()