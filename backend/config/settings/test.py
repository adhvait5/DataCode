import tempfile
from pathlib import Path

from .base import *

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
_test_storage = tempfile.TemporaryDirectory()
STORAGE_ROOT = Path(_test_storage.name)
