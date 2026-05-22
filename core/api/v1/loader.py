import os
from django.conf import settings

# Base directory of this file
ROMPTS_DIR = os.path.join(settings.BASE_DIR, 'core', 'prompts')


def _load(filename: str) -> str:
    path = os.path.join(ROMPTS_DIR, filename)
    with open(path, 'r', encoding='utf-8') as f:
        return f.read().strip()


# Load once at import time — no repeated disk reads
ARTIST_PERSONA      = _load("core_system_prompt.txt")
TABLES_TEXT         = _load("database_query_schema.txt")
CLASSIFIER_SYSTEM   = _load("routing_classifier_prompt.txt")