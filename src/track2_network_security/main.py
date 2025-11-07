import logging
from typing import Final

from src.commons.model import graph_state
from src.commons.model.file_name import FileName
from src.commons.util import utils
from src.track2_network_security import graph_builder

TRACK_NUM: Final = 2

# @utils.log_execution_time
def main():
    logging.basicConfig(level=logging.INFO)
    logging.info("Track2 started")

    graph = graph_builder.build_graph()
    state = graph_state.default_graph_state()
    state["track_num"] = TRACK_NUM
    result = graph.invoke(state)

    utils.write(result["summary"], TRACK_NUM, FileName.REPORT)

    logging.info(f"📄 Reports saved to track{TRACK_NUM}_* files")


if __name__ == "__main__":
    main()
