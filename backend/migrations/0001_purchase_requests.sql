PRAGMA foreign_keys = ON;

-- Identity records are populated only by the future trusted authentication layer.
-- Never accept buyer_id, seller_id, or shop ownership from an untrusted browser.
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  phone_e164_encrypted TEXT,
  phone_lookup_hash TEXT UNIQUE,
  display_name TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('seller', 'worker', 'user')),
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'deleted')),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS shops (
  id TEXT PRIMARY KEY,
  owner_user_id TEXT NOT NULL REFERENCES users(id),
  name TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paused', 'suspended')),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS purchase_requests (
  id TEXT PRIMARY KEY,
  shop_id TEXT NOT NULL REFERENCES shops(id),
  buyer_user_id TEXT NOT NULL REFERENCES users(id),
  seller_user_id TEXT NOT NULL REFERENCES users(id),
  buyer_name_snapshot TEXT NOT NULL,
  buyer_phone_encrypted TEXT NOT NULL,
  buyer_phone_key_version TEXT NOT NULL,
  privacy_consent_at TEXT NOT NULL,
  privacy_notice_version TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'new'
    CHECK (status IN ('new', 'viewed', 'contacted', 'closed', 'withdrawn')),
  buyer_note TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS purchase_request_items (
  id TEXT PRIMARY KEY,
  request_id TEXT NOT NULL REFERENCES purchase_requests(id) ON DELETE CASCADE,
  product_id TEXT,
  product_name_snapshot TEXT NOT NULL,
  unit_snapshot TEXT,
  quantity REAL NOT NULL CHECK (quantity > 0),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS seller_notifications (
  id TEXT PRIMARY KEY,
  seller_user_id TEXT NOT NULL REFERENCES users(id),
  request_id TEXT NOT NULL REFERENCES purchase_requests(id) ON DELETE CASCADE,
  kind TEXT NOT NULL DEFAULT 'purchase_request',
  read_at TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (seller_user_id, request_id, kind)
);

CREATE INDEX IF NOT EXISTS idx_requests_seller_created
  ON purchase_requests(seller_user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_requests_buyer_created
  ON purchase_requests(buyer_user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_request_items_request
  ON purchase_request_items(request_id);
CREATE INDEX IF NOT EXISTS idx_notifications_seller_unread
  ON seller_notifications(seller_user_id, read_at, created_at DESC);
