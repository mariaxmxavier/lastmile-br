"""Shared process lock for the Assistant TinyDB document file."""

import threading

DOCUMENT_STORE_LOCK = threading.RLock()
