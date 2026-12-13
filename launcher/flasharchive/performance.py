# SPDX-License-Identifier: GPL-3.0-or-later
"""Local playback overrides. An empty profile preserves Ruffle's preferences."""

import re
import sys
from collections import OrderedDict

OPTIONS = {
    'graphics': ('ruffle', 'default', 'vulkan', 'dx12', 'gl'),
    'power': ('ruffle', 'low', 'high'),
    'quality': ('ruffle', 'low', 'medium', 'high'),
}
VERIFIED_ENGINE = 'v0.8.0'
GAME_ID = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')


def valid_game_id(value):
    return isinstance(value, str) and len(value) <= 200 and GAME_ID.fullmatch(value) is not None


def normalize_profile(raw):
    if not isinstance(raw, dict):
        return {}
    return {key: value for key, allowed in OPTIONS.items()
            if isinstance(value := raw.get(key), str) and value in allowed}


def normalize_settings(raw):
    raw = raw if isinstance(raw, dict) else {}
    games = raw.get('games')
    games = games if isinstance(games, dict) else {}
    return {
        'default': normalize_profile(raw.get('default')),
        'games': {key: profile for key, value in games.items()
                  if valid_game_id(key) and (profile := normalize_profile(value))},
    }


def effective_profile(raw, game_id):
    settings = normalize_settings(raw)
    return {**settings['default'], **settings['games'].get(game_id, {})}


def set_profile(raw, game_id, profile):
    settings = normalize_settings(raw)
    profile = normalize_profile(profile)
    if game_id is None:
        settings['default'] = profile
    elif not valid_game_id(game_id):
        raise ValueError('Invalid game profile identifier')
    elif profile:
        settings['games'][game_id] = profile
    else:
        settings['games'].pop(game_id, None)
    return settings


def launch_args(profile, engine_tag):
    """Use only options verified against the pinned engine source."""
    values = normalize_profile(profile)
    overrides = {key: value for key, value in values.items() if value != 'ruffle'}
    if not overrides:
        return []
    if engine_tag != VERIFIED_ENGINE:
        raise ValueError('Graphics overrides are verified only for Ruffle v0.8.0. '
                         'Use Ruffle preferences or activate the verified engine.')
    if overrides.get('graphics') == 'dx12' and sys.platform != 'win32':
        raise ValueError('Direct3D 12 is available only on Windows in this launcher.')
    return [part for key, value in overrides.items() for part in ('--' + key, value)]


class RecentMisses:
    """Bound the negative artwork cache while retaining recent failures."""

    def __init__(self, capacity=1024):
        if capacity < 1:
            raise ValueError('Expected a positive cache capacity')
        self.capacity = capacity
        self.entries = OrderedDict()

    def __contains__(self, key):
        if key not in self.entries:
            return False
        self.entries.move_to_end(key)
        return True

    def add(self, key):
        self.entries[key] = None
        self.entries.move_to_end(key)
        if len(self.entries) > self.capacity:
            self.entries.popitem(last=False)

    def clear(self):
        self.entries.clear()

    def __len__(self):
        return len(self.entries)
