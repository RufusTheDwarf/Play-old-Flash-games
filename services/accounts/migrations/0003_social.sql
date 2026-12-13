-- SPDX-License-Identifier: GPL-3.0-or-later
CREATE TABLE social_preferences (
 user_id TEXT PRIMARY KEY REFERENCES user(id) ON DELETE CASCADE,
 public_id TEXT NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(16)))),
 enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)),
 suspended INTEGER NOT NULL DEFAULT 0 CHECK(suspended IN (0,1)),
 discoverable INTEGER NOT NULL DEFAULT 0 CHECK(discoverable IN (0,1)),
 profile_scope TEXT NOT NULL DEFAULT 'private' CHECK(profile_scope IN ('private','friends','public')),
 favorites_scope TEXT NOT NULL DEFAULT 'private' CHECK(favorites_scope IN ('private','friends','public')),
 recent_scope TEXT NOT NULL DEFAULT 'private' CHECK(recent_scope IN ('private','friends','public')),
 friends_scope TEXT NOT NULL DEFAULT 'private' CHECK(friends_scope IN ('private','friends','public')),
 presence_enabled INTEGER NOT NULL DEFAULT 0 CHECK(presence_enabled IN (0,1)),
 activity_enabled INTEGER NOT NULL DEFAULT 0 CHECK(activity_enabled IN (0,1)),
 notify_requests INTEGER NOT NULL DEFAULT 1 CHECK(notify_requests IN (0,1)),
 notify_shares INTEGER NOT NULL DEFAULT 1 CHECK(notify_shares IN (0,1))
);
CREATE TABLE social_relations (
 low_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 high_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 sender_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 state TEXT NOT NULL CHECK(state IN ('pending','friends')),
 created_at INTEGER NOT NULL DEFAULT (unixepoch()),
 PRIMARY KEY(low_id,high_id),
 CHECK(low_id<high_id AND sender_id IN (low_id,high_id))
);
CREATE INDEX relation_high ON social_relations(high_id,state);
CREATE INDEX relation_expiry ON social_relations(state,created_at);
CREATE TABLE social_blocks (
 owner_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 target_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 PRIMARY KEY(owner_id,target_id), CHECK(owner_id<>target_id)
);
CREATE INDEX blocks_target ON social_blocks(target_id,owner_id);
CREATE TABLE social_cooldowns (
 low_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 high_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 until_at INTEGER NOT NULL,
 PRIMARY KEY(low_id,high_id), CHECK(low_id<high_id)
);
CREATE INDEX cooldown_expiry ON social_cooldowns(until_at);
CREATE TABLE social_presence (
 user_id TEXT PRIMARY KEY REFERENCES user(id) ON DELETE CASCADE,
 status TEXT NOT NULL CHECK(status IN ('online','away','busy','playing')),
 game_id TEXT, updated_at INTEGER NOT NULL, started_at INTEGER NOT NULL,
 CHECK((status='playing')=(game_id IS NOT NULL))
);
CREATE INDEX presence_expiry ON social_presence(updated_at);
CREATE TABLE social_activity (
 id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
 user_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 game_id TEXT NOT NULL, created_at INTEGER NOT NULL DEFAULT (unixepoch()),
 UNIQUE(user_id,game_id,created_at)
);
CREATE INDEX activity_owner ON social_activity(user_id,created_at DESC,id);
CREATE INDEX activity_expiry ON social_activity(created_at);
CREATE TABLE social_shares (
 id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
 sender_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 recipient_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 kind TEXT NOT NULL CHECK(kind IN ('recommendation','invitation')),
 game_id TEXT NOT NULL, created_at INTEGER NOT NULL DEFAULT (unixepoch()),
 expires_at INTEGER NOT NULL,
 CHECK(sender_id<>recipient_id), CHECK(expires_at>created_at)
);
CREATE INDEX shares_recipient ON social_shares(recipient_id,created_at DESC,id);
CREATE INDEX shares_sender ON social_shares(sender_id,recipient_id,kind,game_id);
CREATE INDEX shares_expiry ON social_shares(expires_at);
CREATE TABLE social_share_cooldowns (
 sender_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 recipient_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 kind TEXT NOT NULL, game_id TEXT NOT NULL, until_at INTEGER NOT NULL,
 PRIMARY KEY(sender_id,recipient_id,kind,game_id)
);
CREATE INDEX share_cooldown_expiry ON social_share_cooldowns(until_at);
CREATE TABLE social_notifications (
 id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
 recipient_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 actor_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 kind TEXT NOT NULL CHECK(kind IN ('request','accepted','recommendation','invitation')),
 share_id TEXT REFERENCES social_shares(id) ON DELETE CASCADE,
 created_at INTEGER NOT NULL DEFAULT (unixepoch()),
 read_at INTEGER,
 CHECK(actor_id<>recipient_id)
);
CREATE INDEX notifications_recipient ON social_notifications(recipient_id,created_at DESC,id);
CREATE INDEX notifications_actor ON social_notifications(actor_id,recipient_id);
CREATE INDEX notifications_expiry ON social_notifications(created_at);
CREATE TABLE social_reports (
 id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
 reporter_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 target_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 kind TEXT NOT NULL CHECK(kind IN ('profile','recommendation','invitation')),
 reason TEXT NOT NULL CHECK(reason IN ('spam','impersonation','abuse','other')),
 game_id TEXT, created_at INTEGER NOT NULL DEFAULT (unixepoch()),
 UNIQUE(reporter_id,target_id,kind,reason), CHECK(reporter_id<>target_id)
);
CREATE INDEX reports_target ON social_reports(target_id,created_at);
CREATE INDEX reports_expiry ON social_reports(created_at);

CREATE VIEW social_people AS
 SELECT s.*, p.username,p.display_name,p.avatar,p.biography,p.visibility
 FROM social_preferences s JOIN profiles p ON p.user_id=s.user_id
 JOIN user u ON u.id=s.user_id
 WHERE s.enabled=1 AND s.suspended=0 AND u.emailVerified=1;
CREATE VIEW social_edges AS
 SELECT low_id AS owner_id,high_id AS peer_id,sender_id,state,created_at FROM social_relations
 UNION ALL SELECT high_id,low_id,sender_id,state,created_at FROM social_relations;
CREATE VIEW social_contacts AS
 SELECT e.* FROM social_edges e JOIN social_people a ON a.user_id=e.owner_id
 JOIN social_people b ON b.user_id=e.peer_id
 WHERE NOT EXISTS(SELECT 1 FROM social_blocks WHERE (owner_id=e.owner_id AND target_id=e.peer_id) OR (owner_id=e.peer_id AND target_id=e.owner_id))
 AND (e.state='friends' OR e.created_at>unixepoch()-1209600);

-- Guard relationship writes even if a caller forgets an application check.
CREATE TRIGGER social_request_guard BEFORE INSERT ON social_relations BEGIN
 SELECT CASE WHEN NEW.state<>'pending' OR
 NOT EXISTS(SELECT 1 FROM social_people WHERE user_id=NEW.sender_id) OR
 NOT EXISTS(SELECT 1 FROM social_people WHERE user_id=CASE WHEN NEW.sender_id=NEW.low_id THEN NEW.high_id ELSE NEW.low_id END AND discoverable=1 AND profile_scope='public' AND visibility='public') OR
 EXISTS(SELECT 1 FROM social_blocks WHERE (owner_id=NEW.low_id AND target_id=NEW.high_id) OR (owner_id=NEW.high_id AND target_id=NEW.low_id)) OR
 EXISTS(SELECT 1 FROM social_cooldowns WHERE low_id=NEW.low_id AND high_id=NEW.high_id AND until_at>unixepoch()) OR
 (SELECT count(*) FROM social_edges WHERE owner_id=NEW.low_id)>=200 OR
 (SELECT count(*) FROM social_edges WHERE owner_id=NEW.high_id)>=200
 THEN RAISE(ABORT,'social_denied') END;
END;
CREATE TRIGGER social_request_created AFTER INSERT ON social_relations BEGIN
 INSERT INTO social_cooldowns(low_id,high_id,until_at) VALUES(NEW.low_id,NEW.high_id,unixepoch()+86400)
 ON CONFLICT(low_id,high_id) DO UPDATE SET until_at=excluded.until_at;
 INSERT INTO social_notifications(recipient_id,actor_id,kind)
 SELECT user_id,NEW.sender_id,'request' FROM social_people
 WHERE user_id=CASE WHEN NEW.sender_id=NEW.low_id THEN NEW.high_id ELSE NEW.low_id END AND notify_requests=1;
END;
CREATE TRIGGER social_accept_guard BEFORE UPDATE ON social_relations BEGIN
 SELECT CASE WHEN OLD.state<>'pending' OR NEW.state<>'friends' OR
 NEW.low_id<>OLD.low_id OR NEW.high_id<>OLD.high_id OR NEW.sender_id<>OLD.sender_id OR
 NOT EXISTS(SELECT 1 FROM social_contacts WHERE owner_id=OLD.low_id AND peer_id=OLD.high_id AND state='pending')
 THEN RAISE(ABORT,'social_denied') END;
END;
CREATE TRIGGER social_accepted AFTER UPDATE ON social_relations BEGIN
 DELETE FROM social_notifications WHERE kind='request' AND actor_id=NEW.sender_id AND recipient_id=CASE WHEN NEW.sender_id=NEW.low_id THEN NEW.high_id ELSE NEW.low_id END;
 INSERT INTO social_notifications(recipient_id,actor_id,kind)
 SELECT user_id,CASE WHEN NEW.sender_id=NEW.low_id THEN NEW.high_id ELSE NEW.low_id END,'accepted' FROM social_people WHERE user_id=NEW.sender_id AND notify_requests=1;
END;
CREATE TRIGGER social_relation_removed AFTER DELETE ON social_relations BEGIN
 DELETE FROM social_notifications WHERE (actor_id=OLD.low_id AND recipient_id=OLD.high_id) OR (actor_id=OLD.high_id AND recipient_id=OLD.low_id);
 DELETE FROM social_shares WHERE (sender_id=OLD.low_id AND recipient_id=OLD.high_id) OR (sender_id=OLD.high_id AND recipient_id=OLD.low_id);
END;
CREATE TRIGGER social_block_created AFTER INSERT ON social_blocks BEGIN
 DELETE FROM social_relations WHERE low_id=min(NEW.owner_id,NEW.target_id) AND high_id=max(NEW.owner_id,NEW.target_id);
END;
CREATE TRIGGER social_privacy_changed AFTER UPDATE ON social_preferences BEGIN
 DELETE FROM social_relations WHERE (low_id=NEW.user_id OR high_id=NEW.user_id) AND (NEW.enabled=0 OR NEW.suspended=1);
 DELETE FROM social_presence WHERE user_id=NEW.user_id AND (NEW.enabled=0 OR NEW.suspended=1 OR NEW.presence_enabled=0);
 DELETE FROM social_activity WHERE user_id=NEW.user_id AND (NEW.enabled=0 OR NEW.suspended=1 OR NEW.activity_enabled=0);
 DELETE FROM social_notifications WHERE recipient_id=NEW.user_id AND ((NEW.notify_requests=0 AND kind IN ('request','accepted')) OR (NEW.notify_shares=0 AND kind IN ('recommendation','invitation')));
END;
CREATE TRIGGER social_share_guard BEFORE INSERT ON social_shares BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM social_contacts WHERE owner_id=NEW.sender_id AND peer_id=NEW.recipient_id AND state='friends')
 OR (SELECT count(*) FROM social_shares WHERE recipient_id=NEW.recipient_id AND expires_at>unixepoch())>=500
 OR EXISTS(SELECT 1 FROM social_share_cooldowns WHERE sender_id=NEW.sender_id AND recipient_id=NEW.recipient_id AND kind=NEW.kind AND game_id=NEW.game_id AND until_at>unixepoch())
 THEN RAISE(ABORT,'social_denied') END;
END;
CREATE TRIGGER social_share_created AFTER INSERT ON social_shares BEGIN
 INSERT INTO social_share_cooldowns(sender_id,recipient_id,kind,game_id,until_at) VALUES(NEW.sender_id,NEW.recipient_id,NEW.kind,NEW.game_id,unixepoch()+86400) ON CONFLICT(sender_id,recipient_id,kind,game_id) DO UPDATE SET until_at=excluded.until_at;
 INSERT INTO social_notifications(recipient_id,actor_id,kind,share_id)
 SELECT user_id,NEW.sender_id,NEW.kind,NEW.id FROM social_people WHERE user_id=NEW.recipient_id AND notify_shares=1;
END;

CREATE TABLE social_moderation_events (
 id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
 target_id TEXT NOT NULL REFERENCES user(id) ON DELETE CASCADE,
 action TEXT NOT NULL CHECK(action IN ('suspend','restore')),
 created_at INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE INDEX moderation_expiry ON social_moderation_events(created_at);
CREATE TRIGGER social_suspension_audit AFTER UPDATE OF suspended ON social_preferences WHEN NEW.suspended<>OLD.suspended BEGIN
 INSERT INTO social_moderation_events(target_id,action) VALUES(NEW.user_id,CASE WHEN NEW.suspended=1 THEN 'suspend' ELSE 'restore' END);
END;

-- Bound retained notifications even when many friends interact with the same recipient.
CREATE TRIGGER social_notification_cap AFTER INSERT ON social_notifications BEGIN
 DELETE FROM social_notifications WHERE id IN (
  SELECT id FROM social_notifications WHERE recipient_id=NEW.recipient_id
  ORDER BY created_at DESC,id DESC LIMIT -1 OFFSET 500
 );
END;
