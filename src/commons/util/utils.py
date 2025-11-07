import functools
import logging
import os
import time
from typing import Final

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from src.commons.persistent_ssh_client import PersistentSSHClient
from src.commons.util import config_loader, gigachat_utils

# Load environment variables from .env file
load_dotenv()
from src.commons.model.file_name import FileName
from src.commons.sync_ssh_client import SyncSshClient

log: Final = logging.getLogger(__name__)

def get_threadsafe_llm():
    llm_type = config_loader.load_config()['llm']['type']
    log.info(f"Using {llm_type} llm")
    if llm_type == 'GEMINI':
        return ChatGoogleGenerativeAI(
            model="gemini-1.5-flash",
            google_api_key=config_loader.load_config()['llm']['api-key'][llm_type],
            timeout=config_loader.load_config()['timeout']['llm']
        )
    elif llm_type == 'GEMINI_CUSTOM':
        return ChatGoogleGenerativeAI(
            model="gemini-1.5-flash",
            google_api_key=config_loader.load_config()['llm']['api-key'][llm_type],
            timeout=config_loader.load_config()['timeout']['llm'],
            temperature=0.56,  # 0.7
            top_p=0.75,  # 0.95
            top_k=32  # 40
        )
    elif llm_type == 'LOCAL':
        return ChatOpenAI(
            base_url="http://localhost:1235/v1",  # LM Studio OpenAI API endpoint
            api_key=config_loader.load_config()['llm']['api-key'][llm_type],  # Dummy key - LM Studio ignores this field, but langchain requires it
            model="deepseek-r1"  # Matches the name of the loaded model in LM Studio
        )
    elif llm_type == 'TOGETHERAI':
        return ChatOpenAI(
            model="meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
            openai_api_key=config_loader.load_config()['llm']['api-key'][llm_type],
            openai_api_base="https://api.together.xyz/v1",
            max_retries=3,
            timeout=config_loader.load_config()['timeout']['llm'],
            temperature=0
        )
    elif llm_type == 'GIGACHAT':
        return ChatOpenAI(
            model="GigaChat",
            api_key=gigachat_utils.get_auth_token(),
            base_url="https://gigachat.devices.sberbank.ru/api/v1",
            max_retries=3,
            timeout=config_loader.load_config()['timeout']['llm'],
            temperature=0
        )
    else:
        raise Exception("Unknown language model")


def write(report, track_num: int, file_name: FileName) -> str:
    return write_str(report, track_num, file_name.value)

def write_str(report, track_num: int, file_name: str) -> str:
    if report is None:
        log.warning(f"{file_name} empty payload")
        return ""
    # Get the directory where this script is located and build proper path
    current_dir = os.path.dirname(os.path.abspath(__file__))
    results_path = os.path.join(current_dir, "..", "..", "resources", "results", f"track{track_num}", file_name)
    os.makedirs(os.path.dirname(results_path), exist_ok=True)
    with open(results_path, "w", encoding="UTF-8") as f:  # w means override entire file data
        f.write(report)
        f.flush()
    return results_path

def log_execution_time(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed_time = time.perf_counter() - start_time

        # Check if there is a first argument — assume it is self
        if args and hasattr(args[0], "__class__"):
            cls_name = args[0].__class__.__name__
        else:
            cls_name = "<no_class>"

        func_name = getattr(func, "__name__", str(func))
        log.info(f"Execution time {cls_name}.{func_name}: {elapsed_time:.4f} seconds")
        return result
    return wrapper

def get_new_pasword_ssh_client() -> SyncSshClient:
    return SyncSshClient(config_loader.load_config()['ssh']['host'], config_loader.load_config()['ssh']['username'],
                                       password=config_loader.load_config()['ssh']['new-password'], port=int(config_loader.load_config()['ssh']['port']))

def get_ssh_client() -> SyncSshClient:
    return SyncSshClient(config_loader.load_config()['ssh']['host'], config_loader.load_config()['ssh']['username'],
                                       password=config_loader.load_config()['ssh']['password'], port=int(config_loader.load_config()['ssh']['port']))

def get_persistent_ssh() -> PersistentSSHClient:
    return PersistentSSHClient(host=config_loader.load_config()['ssh']['host'], port=int(config_loader.load_config()['ssh']['port']),
                               username=config_loader.load_config()['ssh']['username'], password=config_loader.load_config()['ssh']['new-password'])