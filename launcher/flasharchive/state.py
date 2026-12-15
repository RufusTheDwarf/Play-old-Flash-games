# SPDX-License-Identifier: GPL-3.0-or-later
"""Per-user configuration and recoverable JSON writes."""

import json
import logging
import os
import tempfile
from pathlib import Path
from uuid import uuid4

from .storage import check_length
from .i18n import DEFAULT_LANGUAGE, normalize_language

LOG = logging.getLogger(__name__)
DEFAULTS = {
    'language': DEFAULT_LANGUAGE,
    'check_launcher': True,
    'check_ruffle': True,
    'prereleases': False,
    'auto_install': False,
    'interval_hours': 6,
    'catalog_refresh_minutes': 5,
    'favorites': [],
}


def atomic_json(path: Path, data) -> None:
    check_length(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    temp = Path(name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return default
    except (OSError, ValueError):
        LOG.warning('Could not load %s', path.name)
        return default


def load_settings(path: Path) -> tuple[dict, str]:
    warning = ''
    try:
        raw = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(raw, dict):
            raise ValueError('Settings must be a JSON object')
    except FileNotFoundError:
        raw = {}
    except ValueError:
        backup = path.with_name(f'settings.corrupt-{uuid4().hex}.json')
        path.replace(backup)
        raw = {}
        warning = f'Settings were unreadable. Original saved as {backup.name}.'
        LOG.warning('Unreadable settings backed up')
    result = dict(raw)
    for key, default in DEFAULTS.items():
        value = raw.get(key)
        if key in ('check_launcher', 'check_ruffle') and value is None:
            value = raw.get('auto_check')
        result[key] = value if type(value) is type(default) else default
    result['language'] = normalize_language(result['language'])
    result['interval_hours'] = max(1, min(result['interval_hours'], 48))
    result['catalog_refresh_minutes'] = max(0, min(result['catalog_refresh_minutes'], 60))
    if 0 < result['catalog_refresh_minutes'] < 5:
        result['catalog_refresh_minutes'] = 5
    result['favorites'] = sorted({value for value in result['favorites'] if isinstance(value, str)})
    return result, warning
