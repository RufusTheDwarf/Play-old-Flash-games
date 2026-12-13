-- SPDX-License-Identifier: GPL-3.0-or-later
CREATE TABLE profiles (
 user_id TEXT PRIMARY KEY REFERENCES user(id) ON DELETE CASCADE,
 username TEXT UNIQUE COLLATE NOCASE NOT NULL,
 display_name TEXT NOT NULL CHECK(length(display_name) BETWEEN 1 AND 60),
 biography TEXT NOT NULL DEFAULT '' CHECK(length(biography)<=280),
 avatar TEXT NOT NULL DEFAULT 'orange' CHECK(avatar IN ('orange','blue','violet')),
 visibility TEXT NOT NULL DEFAULT 'private' CHECK(visibility IN ('private','public'))
);
CREATE TABLE libraries (
 user_id TEXT PRIMARY KEY REFERENCES user(id) ON DELETE CASCADE,
 revision INTEGER NOT NULL DEFAULT 0 CHECK(revision>=0),
 data TEXT NOT NULL CHECK(json_valid(data) AND length(data)<=65536)
);
CREATE TABLE rate_windows (
 key TEXT PRIMARY KEY, window INTEGER NOT NULL, hits INTEGER NOT NULL
);
CREATE INDEX rate_window_expiry ON rate_windows(window);
