-- ============================================================================
-- 《人间》P0 初始化 DDL · PostgreSQL 18
-- 与 apps/api/jiazu_api/models.py 严格对齐；变更必须同步两处。
-- 用法：psql "$DATABASE_URL" -f migrations/001_init.sql
-- ============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- 账号 / 魂
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS players (
    id          varchar(32) PRIMARY KEY,
    name        varchar(64) NOT NULL,
    device      varchar(16) NOT NULL DEFAULT 'web',
    locale      varchar(8)  NOT NULL DEFAULT 'zh',
    soul_id     varchar(32),
    recovery_hash varchar(64) UNIQUE,
    recovery_created_at timestamptz,
    created_at  timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT chk_players_locale CHECK (locale IN ('zh', 'en')),
    CONSTRAINT chk_players_device CHECK (device IN ('web', 'pwa', 'terminal', 'tablet', 'desktop', 'phone'))
);
CREATE INDEX IF NOT EXISTS ix_players_soul ON players (soul_id);

-- P0 商业化/安全：会话、订单、权益、兑换码、埋点
-- 安全：屏蔽与举报
CREATE TABLE IF NOT EXISTS user_blocks (
    id VARCHAR(32) PRIMARY KEY,
    blocker_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    blocked_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (blocker_character_id, blocked_character_id)
);
CREATE TABLE IF NOT EXISTS moderation_reports (
    id VARCHAR(32) PRIMARY KEY,
    reporter_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    target_character_id VARCHAR(32),
    category VARCHAR(24) NOT NULL DEFAULT 'other',
    text TEXT NOT NULL DEFAULT '',
    status VARCHAR(16) NOT NULL DEFAULT 'open',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_reports_status ON moderation_reports (status, created_at);

CREATE TABLE IF NOT EXISTS sessions (
    id VARCHAR(32) PRIMARY KEY,
    player_id VARCHAR(32) NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ,
    revoked BOOLEAN NOT NULL DEFAULT FALSE,
    user_agent VARCHAR(160) NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_sessions_player ON sessions (player_id, revoked);

CREATE TABLE IF NOT EXISTS shop_orders (
    id VARCHAR(32) PRIMARY KEY,
    player_id VARCHAR(32) NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    sku VARCHAR(32) NOT NULL,
    amount_cents INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(16) NOT NULL DEFAULT 'pending',
    contact VARCHAR(160) NOT NULL DEFAULT '',
    provider VARCHAR(24) NOT NULL DEFAULT 'manual',
    payment_ref VARCHAR(128) NOT NULL DEFAULT '',
    meta JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    paid_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_orders_player ON shop_orders (player_id, created_at);

CREATE TABLE IF NOT EXISTS entitlements (
    id VARCHAR(32) PRIMARY KEY,
    player_id VARCHAR(32) NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    kind VARCHAR(24) NOT NULL,
    value JSONB NOT NULL DEFAULT '{}'::jsonb,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    starts_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    ends_at TIMESTAMPTZ,
    source_order_id VARCHAR(32),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_entitlements_player ON entitlements (player_id, kind, active);

CREATE TABLE IF NOT EXISTS redeem_codes (
    id VARCHAR(32) PRIMARY KEY,
    code_hash VARCHAR(64) NOT NULL UNIQUE,
    sku VARCHAR(32) NOT NULL,
    max_uses INTEGER NOT NULL DEFAULT 1,
    used_count INTEGER NOT NULL DEFAULT 0,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS analytics_events (
    id VARCHAR(32) PRIMARY KEY,
    player_id VARCHAR(32),
    name VARCHAR(64) NOT NULL,
    props JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_analytics_name ON analytics_events (name, created_at);

CREATE TABLE IF NOT EXISTS souls (
    id                varchar(32) PRIMARY KEY,
    player_id         varchar(32) NOT NULL REFERENCES players (id) ON DELETE CASCADE,
    incarnation_count integer NOT NULL DEFAULT 0,
    innate_wisdom     boolean NOT NULL DEFAULT false,
    memory_retention  double precision NOT NULL DEFAULT 0.70,
    created_at        timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_souls_player UNIQUE (player_id),
    CONSTRAINT chk_souls_retention CHECK (memory_retention >= 0 AND memory_retention <= 1)
);

-- ---------------------------------------------------------------------------
-- 身份登记册（IDL）：四元组唯一 + 六态
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS identities (
    id             varchar(32) PRIMARY KEY,
    tier           varchar(16) NOT NULL DEFAULT 'crowned',
    surname        varchar(32) NOT NULL,
    clan_name      varchar(32) NOT NULL DEFAULT '',
    given_name     varchar(32) NOT NULL,
    full_name      varchar(64) NOT NULL,
    gender         varchar(8)  NOT NULL DEFAULT 'male',
    birth_gy       integer     NOT NULL DEFAULT 0,
    home_town      varchar(64) NOT NULL,
    father_name    varchar(64) NOT NULL DEFAULT '',
    quad_hash      varchar(64) NOT NULL,
    era_tag        varchar(16) NOT NULL DEFAULT 'pre_qin',
    state          varchar(16) NOT NULL DEFAULT 'available',
    pending_birth  boolean     NOT NULL DEFAULT false,
    source_kind    varchar(32) NOT NULL DEFAULT 'bronze_inscription',
    source_ref     varchar(128),
    created_at     timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_identities_quad_hash UNIQUE (quad_hash),
    CONSTRAINT chk_identities_tier CHECK (tier IN ('crowned', 'materialized', 'presumed', 'inferred', 'cohort')),
    CONSTRAINT chk_identities_state CHECK (state IN ('available', 'reserved', 'active', 'deceased', 'sealed', 'vetoed')),
    CONSTRAINT chk_identities_gender CHECK (gender IN ('male', 'female', 'unknown')),
    CONSTRAINT chk_identities_era CHECK (era_tag IN ('pre_qin', 'han_wei', 'tang_song', 'ming_qing', 'modern')),
    -- 先秦必须记氏（04.3），秦汉后姓=氏（姓氏合流，04.3.5）
    CONSTRAINT chk_identities_clan_name CHECK (era_tag <> 'pre_qin' OR length(clan_name) > 0),
    CONSTRAINT chk_identities_merged CHECK (era_tag = 'pre_qin' OR surname = clan_name),
    CONSTRAINT chk_identities_pending CHECK (NOT pending_birth OR state = 'active')
);
CREATE INDEX IF NOT EXISTS ix_identities_state ON identities (state, birth_gy);
CREATE INDEX IF NOT EXISTS ix_identities_name ON identities (full_name);
CREATE INDEX IF NOT EXISTS ix_identities_claim ON identities (state, era_tag, id);

-- ---------------------------------------------------------------------------
-- 认领（三态；部分唯一索引保证「一身份至多一条活认领」）
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS claims (
    id           varchar(32) PRIMARY KEY,
    identity_id  varchar(32) NOT NULL REFERENCES identities (id) ON DELETE RESTRICT,
    character_id varchar(32),
    player_id    varchar(32) NOT NULL REFERENCES players (id) ON DELETE CASCADE,
    claim_kind   varchar(16) NOT NULL DEFAULT 'player',
    state        varchar(16) NOT NULL DEFAULT 'reserved',
    reserved_at  timestamptz NOT NULL DEFAULT now(),
    activated_at timestamptz,
    sealed_at    timestamptz,
    fencing      integer NOT NULL DEFAULT 0,
    reason       varchar(128),
    CONSTRAINT chk_claims_state CHECK (state IN ('reserved', 'active', 'sealed')),
    CONSTRAINT chk_claims_kind CHECK (claim_kind IN ('player', 'npc_l1', 'npc_l2'))
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_claims_identity_live
    ON claims (identity_id) WHERE state IN ('reserved', 'active');
CREATE INDEX IF NOT EXISTS ix_claims_player ON claims (player_id, state);

-- ---------------------------------------------------------------------------
-- 人物 / 记忆
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS characters (
    id                 varchar(32) PRIMARY KEY,
    identity_id        varchar(32) NOT NULL REFERENCES identities (id) ON DELETE RESTRICT,
    soul_id            varchar(32) NOT NULL REFERENCES souls (id) ON DELETE CASCADE,
    player_id          varchar(32) REFERENCES players (id) ON DELETE CASCADE,
    season_id          varchar(32),
    incarnation_index  integer NOT NULL DEFAULT 1,
    name               varchar(64) NOT NULL,
    gender             varchar(8)  NOT NULL DEFAULT 'male',
    birth_gy           integer NOT NULL DEFAULT 0,
    birth_game_seconds BIGINT NOT NULL DEFAULT 0,
    death_game_seconds BIGINT,
    life_state         varchar(16) NOT NULL DEFAULT 'alive',
    age_gy             double precision NOT NULL DEFAULT 0,
    life_anchor_real_ts timestamptz,
    life_anchor_age_gy double precision,
    location_id        varchar(32) NOT NULL DEFAULT 'li_feng',
    household_id       varchar(32),
    family_id          varchar(32),
    zong_id            varchar(32),
    attributes         jsonb NOT NULL DEFAULT '{}'::jsonb,
    status_flags       jsonb NOT NULL DEFAULT '[]'::jsonb,
    is_first_life      boolean NOT NULL DEFAULT true,
    created_at         timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_characters_identity UNIQUE (identity_id),
    CONSTRAINT chk_characters_state CHECK (life_state IN ('unborn', 'alive', 'dying', 'dead', 'sealed')),
    CONSTRAINT chk_characters_gender CHECK (gender IN ('male', 'female', 'unknown'))
);
CREATE INDEX IF NOT EXISTS ix_characters_player ON characters (player_id, life_state);
CREATE INDEX IF NOT EXISTS ix_characters_soul ON characters (soul_id, incarnation_index);

CREATE TABLE IF NOT EXISTS memories (
    id           varchar(32) PRIMARY KEY,
    character_id varchar(32) NOT NULL REFERENCES characters (id) ON DELETE CASCADE,
    soul_id      varchar(32) REFERENCES souls (id) ON DELETE CASCADE,
    kind         varchar(16) NOT NULL DEFAULT 'this_life',
    summary      text NOT NULL,
    clarity      double precision NOT NULL DEFAULT 1.0,
    seal_state   varchar(16) NOT NULL DEFAULT 'fresh',
    game_seconds BIGINT NOT NULL DEFAULT 0,
    created_at   timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT chk_memories_kind CHECK (kind IN ('this_life', 'past_life', 'innate')),
    CONSTRAINT chk_memories_seal CHECK (seal_state IN ('fresh', 'faded', 'sealed')),
    CONSTRAINT chk_memories_clarity CHECK (clarity >= 0 AND clarity <= 1)
);
CREATE INDEX IF NOT EXISTS ix_memories_character ON memories (character_id, kind);

-- ---------------------------------------------------------------------------
-- 场景 / 事件 / LLM 记账
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scenes (
    id             varchar(32) PRIMARY KEY,
    character_id   varchar(32) NOT NULL REFERENCES characters (id) ON DELETE CASCADE,
    player_id      varchar(32) NOT NULL REFERENCES players (id) ON DELETE CASCADE,
    kind           varchar(24) NOT NULL DEFAULT 'daily',
    locale         varchar(8)  NOT NULL DEFAULT 'zh',
    game_seconds   BIGINT NOT NULL DEFAULT 0,
    place_label    varchar(96) NOT NULL DEFAULT '',
    command_text   text,
    client_command_id varchar(64),
    blocks         jsonb NOT NULL DEFAULT '[]'::jsonb,
    fact_pack_hash varchar(64),
    viewport_width integer NOT NULL DEFAULT 390,
    degraded       varchar(8),
    created_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_scenes_character ON scenes (character_id, game_seconds);

CREATE TABLE IF NOT EXISTS events (
    id           varchar(32) PRIMARY KEY,
    scene_id     varchar(32) REFERENCES scenes (id) ON DELETE CASCADE,
    character_id varchar(32),
    type         varchar(48) NOT NULL,
    payload      jsonb NOT NULL DEFAULT '{}'::jsonb,
    game_seconds BIGINT NOT NULL DEFAULT 0,
    created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_events_type ON events (type, game_seconds);

CREATE TABLE IF NOT EXISTS llm_calls (
    id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    scene_id          varchar(32),
    player_id         varchar(32),
    character_id      varchar(32),
    tier              varchar(4)  NOT NULL DEFAULT 'B',
    model             varchar(64) NOT NULL DEFAULT '',
    locale            varchar(8)  NOT NULL DEFAULT 'zh',
    purpose           varchar(32) NOT NULL DEFAULT 'scene_generate',
    prompt_tokens     integer NOT NULL DEFAULT 0,
    completion_tokens integer NOT NULL DEFAULT 0,
    cost_cny          double precision NOT NULL DEFAULT 0,
    latency_ms        integer NOT NULL DEFAULT 0,
    mock              boolean NOT NULL DEFAULT false,
    created_at        timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT chk_llm_tier CHECK (tier IN ('A', 'B', 'T', 'C', 'D', 'E'))
);
CREATE INDEX IF NOT EXISTS ix_llm_calls_player ON llm_calls (player_id, created_at DESC);

-- ---------------------------------------------------------------------------
-- 社交：榜文 / 信匣 / 关系
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS board_posts (
    id                   varchar(32) PRIMARY KEY,
    board_id             varchar(32) NOT NULL DEFAULT 'li_feng',
    location_id          varchar(32) NOT NULL DEFAULT 'li_feng',
    author_character_id  varchar(32),
    author_label         varchar(64) NOT NULL DEFAULT '无名氏',
    text                 text NOT NULL,
    game_seconds         BIGINT NOT NULL DEFAULT 0,
    expires_game_seconds BIGINT,
    tags                 jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_at           timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_board_location ON board_posts (location_id, game_seconds DESC);

CREATE TABLE IF NOT EXISTS letters (
    id                varchar(32) PRIMARY KEY,
    from_character_id varchar(32),
    to_character_id   varchar(32),
    sender_label      varchar(64) NOT NULL DEFAULT '',
    from_location_id  varchar(32),
    from_transit      boolean NOT NULL DEFAULT false,
    replied_to        varchar(32),
    body              text NOT NULL,
    locale            varchar(8) NOT NULL DEFAULT 'zh',
    game_seconds      BIGINT NOT NULL DEFAULT 0,
    read              boolean NOT NULL DEFAULT false,
    read_at           timestamptz,
    created_at        timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_letters_to ON letters (to_character_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_letters_from_to ON letters (from_character_id, to_character_id, game_seconds);

CREATE TABLE IF NOT EXISTS relations (
    id                varchar(32) PRIMARY KEY,
    from_character_id varchar(32) NOT NULL,
    to_character_id   varchar(32) NOT NULL,
    stage             varchar(16) NOT NULL DEFAULT 'stranger',
    strength          double precision NOT NULL DEFAULT 0,
    trust             double precision NOT NULL DEFAULT 0,
    enmity            double precision NOT NULL DEFAULT 0,
    obligation        double precision NOT NULL DEFAULT 0,
    last_contact_gs   BIGINT,
    history           jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_at        timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_relations_pair UNIQUE (from_character_id, to_character_id),
    CONSTRAINT chk_relations_stage CHECK (stage IN ('stranger', 'acquainted', 'familiar', 'bonded', 'spouse', 'proposed', 'declined', 'friend', 'enemy')),
    CONSTRAINT chk_relations_axes CHECK (
        strength BETWEEN 0 AND 1 AND trust BETWEEN 0 AND 1
        AND enmity BETWEEN 0 AND 1 AND obligation BETWEEN 0 AND 1
    )
);
CREATE INDEX IF NOT EXISTS ix_relations_to ON relations (to_character_id);

-- ---------------------------------------------------------------------------
-- 世界：卷
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS volumes (
    id               varchar(32) PRIMARY KEY,
    seq              integer NOT NULL,
    title_zh         varchar(64) NOT NULL,
    title_en         varchar(96) NOT NULL,
    start_game_year  integer NOT NULL,
    end_game_year    integer NOT NULL,
    state            varchar(24) NOT NULL DEFAULT 'live',
    era_label        varchar(32) NOT NULL DEFAULT '成康之治',
    created_at       timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_volumes_seq UNIQUE (seq),
    CONSTRAINT chk_volumes_state CHECK (state IN ('scheduled', 'live', 'fast_forwarding', 'settled', 'archived')),
    CONSTRAINT chk_volumes_year CHECK (end_game_year > start_game_year)
);

COMMIT;

-- ---------------------------------------------------------------------------
-- 说明
-- 1) 身份种子与默认卷由应用启动时 ensure_seed_data() 幂等灌入（也可用 scripts/seed.py）。
-- 2) P1 将追加：zong / families / households / lineage_edges / fame / clan_votes /
--    estate_ledger / volumes 快进表 / chronicle_events / texts（见 docs/08 §8.8）。
-- 3) 生产必须使用部分唯一索引 uq_claims_identity_live 保证 IDL 防重（D6 选型理由）。
-- ---------------------------------------------------------------------------

-- ---------------------------------------------------------------------------
-- P0.2：世界钟持久化 + 人物列传/死因（与 models.WorldState / Character 对齐）
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS world_state (
    id                  VARCHAR(16) PRIMARY KEY DEFAULT 'world',
    base_game_seconds   BIGINT NOT NULL DEFAULT 0,
    base_real_ts        TIMESTAMPTZ NOT NULL DEFAULT now(),
    clock_generation    INTEGER NOT NULL DEFAULT 1,
    volume_id           VARCHAR(32),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE characters ADD COLUMN IF NOT EXISTS biography TEXT;
ALTER TABLE characters ADD COLUMN IF NOT EXISTS death_cause VARCHAR(32);

-- ---------------------------------------------------------------------------
-- P0.3：时泡与时间债
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bubble_sessions (
    id                          VARCHAR(32) PRIMARY KEY,
    player_id                   VARCHAR(32) NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    character_id                VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    kind                        VARCHAR(24) NOT NULL DEFAULT 'scene',
    started_real_ts             TIMESTAMPTZ NOT NULL DEFAULT now(),
    ended_real_ts               TIMESTAMPTZ,
    world_game_seconds_at_start BIGINT NOT NULL DEFAULT 0,
    world_game_seconds_at_end   BIGINT,
    debt_game_seconds           BIGINT NOT NULL DEFAULT 0,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_bubble_session_player ON bubble_sessions (player_id, ended_real_ts);

-- ---------------------------------------------------------------------------
-- P1：家族四层（宗→族→家→人）+ 谱系边 + NPC 标记
-- ---------------------------------------------------------------------------
ALTER TABLE characters ADD COLUMN IF NOT EXISTS is_npc BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE characters ADD COLUMN IF NOT EXISTS spouse_character_id VARCHAR(32);
ALTER TABLE characters ALTER COLUMN soul_id DROP NOT NULL;

CREATE TABLE IF NOT EXISTS zong (
    id                   VARCHAR(32) PRIMARY KEY,
    code                 VARCHAR(48) NOT NULL UNIQUE,
    surname              VARCHAR(32) NOT NULL,
    clan_name            VARCHAR(32) NOT NULL DEFAULT '',
    name_zh              VARCHAR(64) NOT NULL,
    zong_rank            VARCHAR(16) NOT NULL DEFAULT 'shi',
    ancestor_identity_id VARCHAR(32),
    home_town            VARCHAR(64) NOT NULL DEFAULT '',
    status               VARCHAR(16) NOT NULL DEFAULT 'active',
    era_tag              VARCHAR(16) NOT NULL DEFAULT 'pre_qin',
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS clan_estates (
    id                   VARCHAR(32) PRIMARY KEY,
    zong_id              VARCHAR(32) NOT NULL UNIQUE REFERENCES zong(id) ON DELETE CASCADE,
    name_zh              VARCHAR(64) NOT NULL DEFAULT '义庄',
    land_mu              DOUBLE PRECISION NOT NULL DEFAULT 0,
    fund_bei             DOUBLE PRECISION NOT NULL DEFAULT 0,
    rules                JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS families (
    id                   VARCHAR(32) PRIMARY KEY,
    zong_id              VARCHAR(32) NOT NULL REFERENCES zong(id) ON DELETE CASCADE,
    name_zh              VARCHAR(64) NOT NULL,
    branch_rank          VARCHAR(16) NOT NULL DEFAULT 'xiaozong',
    ancestor_identity_id VARCHAR(32),
    status               VARCHAR(16) NOT NULL DEFAULT 'active',
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_families_name UNIQUE (zong_id, name_zh)
);

CREATE TABLE IF NOT EXISTS households (
    id                VARCHAR(32) PRIMARY KEY,
    family_id         VARCHAR(32) NOT NULL REFERENCES families(id) ON DELETE CASCADE,
    zong_id           VARCHAR(32) NOT NULL REFERENCES zong(id) ON DELETE CASCADE,
    head_character_id VARCHAR(32),
    location_id       VARCHAR(32) NOT NULL DEFAULT 'li_feng',
    register_kind     VARCHAR(16) NOT NULL DEFAULT 'civil',
    wealth_bei        DOUBLE PRECISION NOT NULL DEFAULT 0,
    steward_character_id VARCHAR(32),
    trust_policy      JSONB NOT NULL DEFAULT '{}'::jsonb,
    steward_last_gs   BIGINT NOT NULL DEFAULT 0,
    land_mu           DOUBLE PRECISION NOT NULL DEFAULT 5,
    grain_dou         DOUBLE PRECISION NOT NULL DEFAULT 10,
    debt_bei          DOUBLE PRECISION NOT NULL DEFAULT 0,
    credit_score      DOUBLE PRECISION NOT NULL DEFAULT 0.5,
    finance           JSONB NOT NULL DEFAULT '{}'::jsonb,
    status            VARCHAR(16) NOT NULL DEFAULT 'active',
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lineage_edges (
    id                  VARCHAR(32) PRIMARY KEY,
    parent_identity_id  VARCHAR(32) NOT NULL REFERENCES identities(id) ON DELETE CASCADE,
    child_identity_id   VARCHAR(32) NOT NULL REFERENCES identities(id) ON DELETE CASCADE,
    role                VARCHAR(16) NOT NULL DEFAULT 'father',
    certainty           VARCHAR(16) NOT NULL DEFAULT 'certain',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_lineage_child ON lineage_edges (child_identity_id, role);

-- ---------------------------------------------------------------------------
-- P2.1：世界同步帧（多人同场景）
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sync_frames (
    id                        VARCHAR(32) PRIMARY KEY,
    location_id               VARCHAR(32) NOT NULL,
    kind                      VARCHAR(24) NOT NULL DEFAULT 'meet',
    state                     VARCHAR(16) NOT NULL DEFAULT 'open',
    created_by_character_id   VARCHAR(32) NOT NULL,
    created_game_seconds      BIGINT NOT NULL DEFAULT 0,
    deadline_game_seconds     BIGINT NOT NULL DEFAULT 0,
    max_participants          INTEGER NOT NULL DEFAULT 6,
    title                     VARCHAR(64) NOT NULL DEFAULT '同席',
    created_at                TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_sync_frames_place ON sync_frames (location_id, state);

CREATE TABLE IF NOT EXISTS sync_participants (
    id                   VARCHAR(32) PRIMARY KEY,
    frame_id             VARCHAR(32) NOT NULL REFERENCES sync_frames(id) ON DELETE CASCADE,
    character_id         VARCHAR(32) NOT NULL,
    name                 VARCHAR(64) NOT NULL DEFAULT '',
    joined_game_seconds  BIGINT NOT NULL DEFAULT 0,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_sync_participant UNIQUE (frame_id, character_id)
);

CREATE TABLE IF NOT EXISTS sync_messages (
    id           VARCHAR(32) PRIMARY KEY,
    frame_id     VARCHAR(32) NOT NULL REFERENCES sync_frames(id) ON DELETE CASCADE,
    character_id VARCHAR(32) NOT NULL,
    name         VARCHAR(64) NOT NULL DEFAULT '',
    text         TEXT NOT NULL,
    game_seconds BIGINT NOT NULL DEFAULT 0,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_sync_messages_frame ON sync_messages (frame_id, game_seconds);

-- P2.2：同席场景文本（Narrator 生成的开场）
ALTER TABLE sync_frames ADD COLUMN IF NOT EXISTS scene_text TEXT;
ALTER TABLE sync_frames ADD COLUMN IF NOT EXISTS scene_fact_hash VARCHAR(64);
ALTER TABLE sync_frames ADD COLUMN IF NOT EXISTS scene_version INTEGER NOT NULL DEFAULT 1;

-- P2.4：同席动作（敬酒/争执/结盟）
ALTER TABLE sync_messages ADD COLUMN IF NOT EXISTS kind VARCHAR(16) NOT NULL DEFAULT 'chat';
ALTER TABLE sync_messages ADD COLUMN IF NOT EXISTS action VARCHAR(16);

-- ---------------------------------------------------------------------------
-- P2.5：家族盟约（两宗结盟，由同席结盟动作形成）
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS alliances (
    id                     VARCHAR(32) PRIMARY KEY,
    zong_id_a              VARCHAR(32) NOT NULL REFERENCES zong(id) ON DELETE CASCADE,
    zong_id_b              VARCHAR(32) NOT NULL REFERENCES zong(id) ON DELETE CASCADE,
    kind                   VARCHAR(16) NOT NULL DEFAULT 'meng',
    state                  VARCHAR(16) NOT NULL DEFAULT 'active',
    terms                  JSONB NOT NULL DEFAULT '{}'::jsonb,
    formed_game_seconds    BIGINT NOT NULL DEFAULT 0,
    ended_game_seconds     BIGINT,
    created_by_character_id VARCHAR(32),
    created_at             TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_alliances_pair UNIQUE (zong_id_a, zong_id_b, kind)
);

-- ---------------------------------------------------------------------------
-- P1.47：宿忆因果谱
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS karma_threads (
    id                    VARCHAR(32) PRIMARY KEY,
    soul_id               VARCHAR(32) NOT NULL REFERENCES souls(id) ON DELETE CASCADE,
    from_character_id     VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    to_character_id       VARCHAR(32),
    to_identity_id        VARCHAR(32),
    kind                  VARCHAR(16) NOT NULL DEFAULT 'tie',
    summary               TEXT NOT NULL DEFAULT '',
    state                 VARCHAR(16) NOT NULL DEFAULT 'open',
    weight                DOUBLE PRECISION NOT NULL DEFAULT 0.5,
    created_game_seconds  BIGINT NOT NULL DEFAULT 0,
    settled_game_seconds  BIGINT,
    meta                  JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_karma_soul ON karma_threads (soul_id, state);

-- P1.45：天下大事（世界级，按世界年影响不同处境的角色）
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS world_events (
    id             VARCHAR(32) PRIMARY KEY,
    game_year      INTEGER NOT NULL,
    end_game_year  INTEGER NOT NULL DEFAULT 0,
    kind           VARCHAR(24) NOT NULL DEFAULT 'event',
    scope          VARCHAR(24) NOT NULL DEFAULT 'all',
    title_zh       VARCHAR(96) NOT NULL DEFAULT '',
    title_en       VARCHAR(96) NOT NULL DEFAULT '',
    summary_zh     TEXT NOT NULL DEFAULT '',
    summary_en     TEXT NOT NULL DEFAULT '',
    severity       DOUBLE PRECISION NOT NULL DEFAULT 0.3,
    effects        JSONB NOT NULL DEFAULT '{}'::jsonb,
    source_ref     VARCHAR(160),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_world_events_year ON world_events (game_year);

-- P1.11：刚性史实事件（史实人物必然卒年等）
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scripted_events (
    id          VARCHAR(32) PRIMARY KEY,
    identity_id VARCHAR(32) REFERENCES identities(id) ON DELETE CASCADE,
    era_tag     VARCHAR(16) NOT NULL DEFAULT 'pre_qin',
    game_year   INTEGER NOT NULL,
    kind        VARCHAR(16) NOT NULL DEFAULT 'death',
    title_zh    VARCHAR(64) NOT NULL DEFAULT '',
    title_en    VARCHAR(64) NOT NULL DEFAULT '',
    source_ref  VARCHAR(128),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_scripted_events_identity ON scripted_events (identity_id, kind);

-- ---------------------------------------------------------------------------
-- P2.18：随身物品（行囊/赠物）
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS items (
    id           VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    name_zh      VARCHAR(64) NOT NULL,
    name_en      VARCHAR(64) NOT NULL DEFAULT '',
    kind         VARCHAR(16) NOT NULL DEFAULT 'misc',
    qty          INTEGER NOT NULL DEFAULT 1,
    era_tag      VARCHAR(16) NOT NULL DEFAULT 'pre_qin',
    source       VARCHAR(32) NOT NULL DEFAULT 'starter',
    condition    DOUBLE PRECISION NOT NULL DEFAULT 1,
    provenance   VARCHAR(128) NOT NULL DEFAULT 'starter',
    story        TEXT NOT NULL DEFAULT '',
    meta         JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_items_character ON items (character_id);

-- ---------------------------------------------------------------------------
-- P3.1：独立人格（1:1 角色；全局指纹唯一，30k 在线也不重复）
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS personas (
    id           VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    fingerprint  VARCHAR(64) NOT NULL,
    seed         BIGINT NOT NULL DEFAULT 0,
    profile      JSONB NOT NULL DEFAULT '{}'::jsonb,
    era_tag      VARCHAR(16) NOT NULL DEFAULT 'pre_qin',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_personas_character UNIQUE (character_id),
    CONSTRAINT uq_personas_fingerprint UNIQUE (fingerprint)
);

-- 千人千面叙事系统
CREATE TABLE IF NOT EXISTS character_dna (
    id VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL UNIQUE REFERENCES characters(id) ON DELETE CASCADE,
    origin VARCHAR(120) NOT NULL DEFAULT '',
    body JSONB NOT NULL DEFAULT '{}'::jsonb,
    temperament JSONB NOT NULL DEFAULT '{}'::jsonb,
    talents JSONB NOT NULL DEFAULT '{}'::jsonb,
    secret JSONB NOT NULL DEFAULT '{}'::jsonb,
    omen VARCHAR(120) NOT NULL DEFAULT '',
    first_impression VARCHAR(160) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS drama_threads (
    id VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    domain VARCHAR(24) NOT NULL DEFAULT 'human_nature',
    title VARCHAR(120) NOT NULL DEFAULT '',
    stakes VARCHAR(240) NOT NULL DEFAULT '',
    actors JSONB NOT NULL DEFAULT '[]'::jsonb,
    clock VARCHAR(80) NOT NULL DEFAULT '',
    clues JSONB NOT NULL DEFAULT '[]'::jsonb,
    outcomes JSONB NOT NULL DEFAULT '[]'::jsonb,
    status VARCHAR(16) NOT NULL DEFAULT 'active',
    step INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_threads_character_status ON drama_threads (character_id, status);
CREATE TABLE IF NOT EXISTS scene_contracts (
    id VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    scene_id VARCHAR(32),
    thread_id VARCHAR(32),
    question VARCHAR(240) NOT NULL DEFAULT '',
    domain JSONB NOT NULL DEFAULT '[]'::jsonb,
    stakes VARCHAR(240) NOT NULL DEFAULT '',
    present JSONB NOT NULL DEFAULT '[]'::jsonb,
    forbidden JSONB NOT NULL DEFAULT '[]'::jsonb,
    choices JSONB NOT NULL DEFAULT '[]'::jsonb,
    hook VARCHAR(240) NOT NULL DEFAULT '',
    resolved BOOLEAN NOT NULL DEFAULT false,
    chosen VARCHAR(32),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_contracts_character_created ON scene_contracts (character_id, created_at);
CREATE TABLE IF NOT EXISTS choice_records (
    id VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    contract_id VARCHAR(32),
    choice_id VARCHAR(32) NOT NULL DEFAULT '',
    choice_label VARCHAR(80) NOT NULL DEFAULT '',
    domain VARCHAR(24) NOT NULL DEFAULT '',
    effects JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS relationship_ledger (
    id VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    counterparty_name VARCHAR(80) NOT NULL DEFAULT '',
    counterparty_character_id VARCHAR(32),
    direction VARCHAR(16) NOT NULL DEFAULT 'owed',
    kind VARCHAR(24) NOT NULL DEFAULT 'favor',
    amount DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    due_label VARCHAR(80) NOT NULL DEFAULT '',
    status VARCHAR(16) NOT NULL DEFAULT 'open',
    note VARCHAR(240) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS promises (
    id VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    text VARCHAR(300) NOT NULL,
    thread_id VARCHAR(32),
    status VARCHAR(16) NOT NULL DEFAULT 'open',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS world_ripples (
    id VARCHAR(32) PRIMARY KEY,
    actor_character_id VARCHAR(32),
    place_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
    action VARCHAR(120) NOT NULL DEFAULT '',
    visibility VARCHAR(16) NOT NULL DEFAULT 'rumor',
    effects JSONB NOT NULL DEFAULT '{}'::jsonb,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS chronicle_entries (
    id VARCHAR(32) PRIMARY KEY,
    scope VARCHAR(16) NOT NULL DEFAULT 'locality',
    place_id VARCHAR(32),
    character_id VARCHAR(32),
    title VARCHAR(120) NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    game_year INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS motif_fingerprints (
    id VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL UNIQUE,
    motifs JSONB NOT NULL DEFAULT '[]'::jsonb,
    recent_domains JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS life_volumes (
    id VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    season_id VARCHAR(32),
    volume_index INTEGER NOT NULL DEFAULT 1,
    theme VARCHAR(120) NOT NULL DEFAULT '',
    status VARCHAR(16) NOT NULL DEFAULT 'open',
    summary TEXT NOT NULL DEFAULT '',
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    ended_at TIMESTAMPTZ,
    UNIQUE (character_id, volume_index)
);

CREATE TABLE IF NOT EXISTS social_contracts (
    id VARCHAR(32) PRIMARY KEY,
    proposer_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    counterparty_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    place_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
    kind VARCHAR(24) NOT NULL DEFAULT 'favor',
    terms VARCHAR(300) NOT NULL DEFAULT '',
    status VARCHAR(16) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_contracts_counterparty_status ON social_contracts (counterparty_character_id, status);

CREATE TABLE IF NOT EXISTS heirlooms (
    id VARCHAR(32) PRIMARY KEY,
    soul_id VARCHAR(32) NOT NULL,
    from_character_id VARCHAR(32),
    from_name VARCHAR(80) NOT NULL DEFAULT '',
    item_name VARCHAR(80) NOT NULL DEFAULT '',
    kind VARCHAR(16) NOT NULL DEFAULT 'keepsake',
    story TEXT NOT NULL DEFAULT '',
    status VARCHAR(16) NOT NULL DEFAULT 'waiting',
    claimed_by_character_id VARCHAR(32),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS omens (
    id VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    text VARCHAR(240) NOT NULL,
    source VARCHAR(80) NOT NULL DEFAULT '祖灵',
    status VARCHAR(16) NOT NULL DEFAULT 'unread',
    interpretation VARCHAR(80) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS cult_memberships (
    id VARCHAR(32) PRIMARY KEY,
    character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    cult_id VARCHAR(32) NOT NULL,
    rank VARCHAR(16) NOT NULL DEFAULT 'lay',
    offer_count INTEGER NOT NULL DEFAULT 0,
    favor INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(16) NOT NULL DEFAULT 'member',
    joined_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (character_id, cult_id)
);

CREATE TABLE IF NOT EXISTS community_events (
    id VARCHAR(32) PRIMARY KEY,
    place_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
    kind VARCHAR(24) NOT NULL DEFAULT 'crisis',
    title VARCHAR(120) NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    status VARCHAR(16) NOT NULL DEFAULT 'open',
    contributions JSONB NOT NULL DEFAULT '{}'::jsonb,
    result TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 人物库平台资产（v0.2.4）
CREATE TABLE IF NOT EXISTS source_catalog (
  source_id VARCHAR(64) PRIMARY KEY,
  source_type VARCHAR(32) NOT NULL DEFAULT 'text',
  title VARCHAR(256) NOT NULL,
  volume VARCHAR(128),
  entry VARCHAR(256),
  url VARCHAR(512),
  database_id VARCHAR(128),
  license_note VARCHAR(256),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS person_record (
  person_id VARCHAR(64) PRIMARY KEY,
  name VARCHAR(96) NOT NULL,
  alias JSONB NOT NULL DEFAULT '[]',
  gender VARCHAR(16) NOT NULL DEFAULT 'unknown',
  birth_year INTEGER,
  death_year INTEGER,
  active_period VARCHAR(128) NOT NULL,
  native_place VARCHAR(128),
  residence JSONB NOT NULL DEFAULT '[]',
  social_status VARCHAR(64) NOT NULL,
  occupation JSONB NOT NULL DEFAULT '[]',
  kinship JSONB NOT NULL DEFAULT '{}',
  marriage JSONB NOT NULL DEFAULT '[]',
  career JSONB NOT NULL DEFAULT '[]',
  works JSONB NOT NULL DEFAULT '[]',
  social_network JSONB NOT NULL DEFAULT '[]',
  events JSONB NOT NULL DEFAULT '[]',
  biography_text TEXT NOT NULL,
  source_level VARCHAR(2) NOT NULL,
  source_refs JSONB NOT NULL DEFAULT '[]',
  reconstruction_basis JSONB NOT NULL DEFAULT '{}',
  confidence_score DOUBLE PRECISION NOT NULL DEFAULT 1.0,
  stage_primary VARCHAR(32) NOT NULL,
  stage_related JSONB NOT NULL DEFAULT '[]',
  version INTEGER NOT NULL DEFAULT 1,
  revision_history JSONB NOT NULL DEFAULT '[]',
  meta JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_person_stage_level ON person_record (stage_primary, source_level);
CREATE INDEX IF NOT EXISTS ix_person_name ON person_record (name);
CREATE INDEX IF NOT EXISTS ix_person_place ON person_record (native_place);

CREATE TABLE IF NOT EXISTS stage_person_index (
  stage_code VARCHAR(32) NOT NULL,
  person_id VARCHAR(64) NOT NULL,
  relation_type VARCHAR(16) NOT NULL DEFAULT 'primary',
  a_count INTEGER NOT NULL DEFAULT 0,
  b_count INTEGER NOT NULL DEFAULT 0,
  c_count INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (stage_code, person_id)
);
CREATE INDEX IF NOT EXISTS ix_stage_person_person ON stage_person_index (person_id);

CREATE TABLE IF NOT EXISTS background_person (
  person_id VARCHAR(64) PRIMARY KEY,
  stage_code VARCHAR(32) NOT NULL,
  label VARCHAR(96) NOT NULL,
  gender VARCHAR(16) NOT NULL DEFAULT 'unknown',
  social_status VARCHAR(64) NOT NULL,
  age_min INTEGER,
  age_max INTEGER,
  household_type VARCHAR(64),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 上一纪元预热平台资产
CREATE TABLE IF NOT EXISTS epoch (
  id VARCHAR(32) PRIMARY KEY,
  name VARCHAR(96) NOT NULL,
  kind VARCHAR(16) NOT NULL DEFAULT 'previous',
  status VARCHAR(16) NOT NULL DEFAULT 'ending',
  countdown_ends_at TIMESTAMPTZ,
  world_start_year INTEGER NOT NULL DEFAULT 0,
  world_end_year INTEGER NOT NULL DEFAULT 2995,
  meta JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS epoch_stage (
  id VARCHAR(40) PRIMARY KEY,
  epoch_id VARCHAR(32) NOT NULL,
  code VARCHAR(24) NOT NULL,
  dynasty VARCHAR(32) NOT NULL,
  stage VARCHAR(64) NOT NULL,
  start_year INTEGER NOT NULL,
  end_year INTEGER NOT NULL,
  pressure VARCHAR(64),
  summary TEXT,
  deep BOOLEAN NOT NULL DEFAULT false,
  meta JSONB NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_epoch_stage_code ON epoch_stage (epoch_id, code);

CREATE TABLE IF NOT EXISTS epoch_family (
  id VARCHAR(40) PRIMARY KEY,
  epoch_id VARCHAR(32) NOT NULL,
  line_name VARCHAR(96) NOT NULL,
  main_stage VARCHAR(24),
  meta JSONB NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS epoch_person (
  id VARCHAR(48) PRIMARY KEY,
  epoch_id VARCHAR(32) NOT NULL,
  family_id VARCHAR(40),
  name VARCHAR(96) NOT NULL,
  birth_year INTEGER,
  death_year INTEGER,
  stage_code VARCHAR(24),
  role VARCHAR(96),
  bio TEXT,
  meta JSONB NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS epoch_artifact (
  id VARCHAR(48) PRIMARY KEY,
  epoch_id VARCHAR(32) NOT NULL,
  stage_code VARCHAR(24),
  family_id VARCHAR(40),
  carrier VARCHAR(24) NOT NULL DEFAULT 'rubbing',
  title VARCHAR(128) NOT NULL,
  body TEXT NOT NULL,
  visibility VARCHAR(16) NOT NULL DEFAULT 'public',
  residue_candidate BOOLEAN NOT NULL DEFAULT false,
  source VARCHAR(256),
  meta JSONB NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS epoch_event (
  id VARCHAR(48) PRIMARY KEY,
  epoch_id VARCHAR(32) NOT NULL,
  stage_code VARCHAR(24),
  game_year INTEGER,
  season VARCHAR(16),
  title VARCHAR(128) NOT NULL,
  body TEXT,
  kind VARCHAR(32) NOT NULL DEFAULT 'ending',
  meta JSONB NOT NULL DEFAULT '{}'
);

-- 可注册账号
CREATE TABLE IF NOT EXISTS player_account (
  player_id VARCHAR(32) PRIMARY KEY,
  username VARCHAR(32) NOT NULL UNIQUE,
  password_hash VARCHAR(256) NOT NULL,
  email VARCHAR(160) UNIQUE,
  phone VARCHAR(32) UNIQUE,
  memory_code VARCHAR(160),
  status VARCHAR(16) NOT NULL DEFAULT 'active',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_player_account_email ON player_account (email);
CREATE INDEX IF NOT EXISTS ix_player_account_phone ON player_account (phone);

CREATE TABLE IF NOT EXISTS translation_cache (
  cache_key VARCHAR(64) PRIMARY KEY,
  target_lang VARCHAR(8) NOT NULL,
  source_text TEXT NOT NULL,
  translated_text TEXT NOT NULL,
  provider VARCHAR(32) NOT NULL DEFAULT 'deepseek',
  hits INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS private_world (
  player_id VARCHAR(32) PRIMARY KEY,
  start_dynasty VARCHAR(32) NOT NULL,
  start_gy INTEGER NOT NULL,
  current_gy INTEGER NOT NULL,
  end_gy INTEGER NOT NULL DEFAULT 2995,
  state VARCHAR(16) NOT NULL DEFAULT 'active',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 一命一史：纪元 / 因果账本 / 生命档案
CREATE TABLE IF NOT EXISTS seasons (
  id VARCHAR(32) PRIMARY KEY,
  "index" INTEGER NOT NULL UNIQUE,
  code VARCHAR(48) NOT NULL UNIQUE,
  title_zh VARCHAR(96) NOT NULL DEFAULT '',
  title_en VARCHAR(128) NOT NULL DEFAULT '',
  era_tag VARCHAR(16) NOT NULL DEFAULT 'pre_qin',
  start_game_year INTEGER NOT NULL DEFAULT 0,
  end_game_year INTEGER NOT NULL DEFAULT 0,
  start_real_ts TIMESTAMPTZ NOT NULL DEFAULT now(),
  end_real_ts TIMESTAMPTZ NOT NULL DEFAULT now(),
  state VARCHAR(16) NOT NULL DEFAULT 'active',
  config JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_seasons_state ON seasons (state, "index");

CREATE TABLE IF NOT EXISTS season_reset_logs (
  id VARCHAR(32) PRIMARY KEY,
  status VARCHAR(16) NOT NULL DEFAULT 'applied',
  archive_season_id VARCHAR(32),
  new_season_id VARCHAR(32),
  previous JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  rolled_back_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS world_contacts (
  id VARCHAR(32) PRIMARY KEY,
  character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  target_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  note VARCHAR(120) NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_world_contact_pair UNIQUE (character_id, target_character_id)
);
CREATE INDEX IF NOT EXISTS ix_world_contacts_owner ON world_contacts (character_id, created_at);

CREATE TABLE IF NOT EXISTS world_presence (
  id VARCHAR(32) PRIMARY KEY,
  character_id VARCHAR(32) NOT NULL UNIQUE REFERENCES characters(id) ON DELETE CASCADE,
  player_id VARCHAR(32) NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  location_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  module_id VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  activity VARCHAR(32) NOT NULL DEFAULT '行路',
  online BOOLEAN NOT NULL DEFAULT true,
  party_id VARCHAR(32),
  last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  entered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  meta JSONB NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_world_presence_region ON world_presence (location_id, online, last_seen_at);

CREATE TABLE IF NOT EXISTS world_chat_messages (
  id VARCHAR(32) PRIMARY KEY,
  channel VARCHAR(16) NOT NULL DEFAULT 'local',
  module_id VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  location_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  party_id VARCHAR(32),
  character_id VARCHAR(32),
  speaker_name VARCHAR(64) NOT NULL DEFAULT '',
  text VARCHAR(500) NOT NULL DEFAULT '',
  game_seconds BIGINT NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  meta JSONB NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_world_chat_room ON world_chat_messages (channel, module_id, location_id, created_at);
CREATE INDEX IF NOT EXISTS ix_world_chat_party ON world_chat_messages (party_id, created_at);

CREATE TABLE IF NOT EXISTS parties (
  id VARCHAR(32) PRIMARY KEY,
  season_id VARCHAR(32),
  leader_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  name VARCHAR(64) NOT NULL DEFAULT '同行',
  purpose VARCHAR(160) NOT NULL DEFAULT '结伴行路',
  location_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  module_id VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  max_members INTEGER NOT NULL DEFAULT 8,
  state VARCHAR(16) NOT NULL DEFAULT 'open',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  meta JSONB NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_parties_location ON parties (module_id, location_id, state);
CREATE INDEX IF NOT EXISTS ix_parties_leader ON parties (leader_character_id, state);

CREATE TABLE IF NOT EXISTS party_members (
  id VARCHAR(32) PRIMARY KEY,
  party_id VARCHAR(32) NOT NULL REFERENCES parties(id) ON DELETE CASCADE,
  character_id VARCHAR(32) NOT NULL UNIQUE REFERENCES characters(id) ON DELETE CASCADE,
  role VARCHAR(16) NOT NULL DEFAULT 'member',
  state VARCHAR(16) NOT NULL DEFAULT 'active',
  joined_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_party_members_party ON party_members (party_id, state);

CREATE TABLE IF NOT EXISTS world_associations (
  id VARCHAR(32) PRIMARY KEY,
  season_id VARCHAR(32),
  module_id VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  region_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  name VARCHAR(64) NOT NULL DEFAULT '里社',
  kind VARCHAR(24) NOT NULL DEFAULT 'she',
  purpose VARCHAR(160) NOT NULL DEFAULT '互助与公事',
  leader_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  max_members INTEGER NOT NULL DEFAULT 30,
  treasury_bei DOUBLE PRECISION NOT NULL DEFAULT 0,
  treasury_grain DOUBLE PRECISION NOT NULL DEFAULT 0,
  state VARCHAR(16) NOT NULL DEFAULT 'open',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  meta JSONB NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_world_associations_place ON world_associations (module_id, region_id, state);
CREATE INDEX IF NOT EXISTS ix_world_associations_leader ON world_associations (leader_character_id, state);

CREATE TABLE IF NOT EXISTS world_association_members (
  id VARCHAR(32) PRIMARY KEY,
  association_id VARCHAR(32) NOT NULL REFERENCES world_associations(id) ON DELETE CASCADE,
  character_id VARCHAR(32) NOT NULL UNIQUE REFERENCES characters(id) ON DELETE CASCADE,
  role VARCHAR(16) NOT NULL DEFAULT 'member',
  contribution_bei DOUBLE PRECISION NOT NULL DEFAULT 0,
  state VARCHAR(16) NOT NULL DEFAULT 'active',
  joined_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_world_assoc_members_assoc ON world_association_members (association_id, state);

CREATE TABLE IF NOT EXISTS season_world_events (
  id VARCHAR(32) PRIMARY KEY,
  season_id VARCHAR(32) NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
  window_index INTEGER NOT NULL DEFAULT 1,
  module_id VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  region_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  kind VARCHAR(24) NOT NULL DEFAULT 'spring_plough',
  title VARCHAR(120) NOT NULL DEFAULT '',
  body TEXT NOT NULL DEFAULT '',
  choices JSONB NOT NULL DEFAULT '[]',
  status VARCHAR(16) NOT NULL DEFAULT 'open',
  contributions JSONB NOT NULL DEFAULT '{}',
  result TEXT NOT NULL DEFAULT '',
  starts_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  ends_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  resolved_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_season_world_event_window UNIQUE (season_id, window_index)
);
CREATE INDEX IF NOT EXISTS ix_season_world_event_status ON season_world_events (season_id, status, ends_at);

CREATE TABLE IF NOT EXISTS world_tasks (
  id VARCHAR(32) PRIMARY KEY,
  module_id VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  region_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  kind VARCHAR(24) NOT NULL DEFAULT 'corvee',
  title VARCHAR(120) NOT NULL DEFAULT '',
  body TEXT NOT NULL DEFAULT '',
  target_region_id VARCHAR(32),
  objectives JSONB NOT NULL DEFAULT '[]',
  chain_key VARCHAR(64),
  chain_step INTEGER NOT NULL DEFAULT 0,
  parent_task_id VARCHAR(32),
  reward_bei DOUBLE PRECISION NOT NULL DEFAULT 0,
  reward_grain DOUBLE PRECISION NOT NULL DEFAULT 0,
  status VARCHAR(16) NOT NULL DEFAULT 'open',
  claimed_by_character_id VARCHAR(32),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ,
  meta JSONB NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_world_tasks_place ON world_tasks (module_id, region_id, status, created_at);
CREATE INDEX IF NOT EXISTS ix_world_tasks_claimer ON world_tasks (claimed_by_character_id, status);

CREATE TABLE IF NOT EXISTS world_trade_listings (
  id VARCHAR(32) PRIMARY KEY,
  module_id VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  region_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  seller_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  buyer_character_id VARCHAR(32),
  target_character_id VARCHAR(32),
  item_id VARCHAR(32) NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  item_name VARCHAR(80) NOT NULL DEFAULT '',
  price_bei DOUBLE PRECISION NOT NULL DEFAULT 1,
  state VARCHAR(16) NOT NULL DEFAULT 'open',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  sold_at TIMESTAMPTZ,
  meta JSONB NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_world_trade_place ON world_trade_listings (module_id, region_id, state, created_at);
CREATE INDEX IF NOT EXISTS ix_world_trade_seller ON world_trade_listings (seller_character_id, state);
CREATE INDEX IF NOT EXISTS ix_world_trade_item ON world_trade_listings (item_id, state);

CREATE TABLE IF NOT EXISTS world_association_projects (
  id VARCHAR(32) PRIMARY KEY,
  association_id VARCHAR(32) NOT NULL REFERENCES world_associations(id) ON DELETE CASCADE,
  module_id VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  region_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  kind VARCHAR(24) NOT NULL DEFAULT 'road',
  title VARCHAR(120) NOT NULL DEFAULT '',
  body TEXT NOT NULL DEFAULT '',
  target_bei DOUBLE PRECISION NOT NULL DEFAULT 5,
  contributed_bei DOUBLE PRECISION NOT NULL DEFAULT 0,
  status VARCHAR(16) NOT NULL DEFAULT 'open',
  created_by_character_id VARCHAR(32),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ,
  meta JSONB NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_world_assoc_projects_assoc ON world_association_projects (association_id, status, created_at);
CREATE INDEX IF NOT EXISTS ix_world_assoc_projects_place ON world_association_projects (module_id, region_id, status);

CREATE TABLE IF NOT EXISTS world_association_posts (
  id VARCHAR(32) PRIMARY KEY,
  association_id VARCHAR(32) NOT NULL REFERENCES world_associations(id) ON DELETE CASCADE,
  character_id VARCHAR(32),
  author_name VARCHAR(64) NOT NULL DEFAULT '',
  text VARCHAR(500) NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_world_assoc_posts_assoc ON world_association_posts (association_id, created_at);

CREATE TABLE IF NOT EXISTS world_discoveries (
  id VARCHAR(32) PRIMARY KEY,
  character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  module_id VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  region_id VARCHAR(32) NOT NULL,
  discovered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_world_discovery UNIQUE (character_id, region_id)
);
CREATE INDEX IF NOT EXISTS ix_world_discoveries_character ON world_discoveries (character_id, module_id);

CREATE TABLE IF NOT EXISTS party_invites (
  id VARCHAR(32) PRIMARY KEY,
  party_id VARCHAR(32) NOT NULL REFERENCES parties(id) ON DELETE CASCADE,
  inviter_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  invitee_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  status VARCHAR(16) NOT NULL DEFAULT 'pending',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  responded_at TIMESTAMPTZ,
  meta JSONB NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_party_invites_invitee ON party_invites (invitee_character_id, status, created_at);
CREATE INDEX IF NOT EXISTS ix_party_invites_party ON party_invites (party_id, status);

CREATE TABLE IF NOT EXISTS world_region_states (
  id VARCHAR(32) PRIMARY KEY,
  season_id VARCHAR(32),
  module_id VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  region_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  era_tag VARCHAR(16) NOT NULL DEFAULT 'pre_qin',
  prosperity DOUBLE PRECISION NOT NULL DEFAULT 0.5,
  security DOUBLE PRECISION NOT NULL DEFAULT 0.5,
  mood DOUBLE PRECISION NOT NULL DEFAULT 0.5,
  population INTEGER NOT NULL DEFAULT 0,
  resources JSONB NOT NULL DEFAULT '{}',
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_region_state_season UNIQUE (season_id, region_id)
);
CREATE INDEX IF NOT EXISTS ix_region_states_module ON world_region_states (module_id, region_id);

CREATE TABLE IF NOT EXISTS season_windows (
  id VARCHAR(32) PRIMARY KEY,
  season_id VARCHAR(32) NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
  window_index INTEGER NOT NULL,
  start_real_ts TIMESTAMPTZ NOT NULL,
  end_real_ts TIMESTAMPTZ NOT NULL,
  start_game_year INTEGER NOT NULL DEFAULT 0,
  end_game_year INTEGER NOT NULL DEFAULT 0,
  state VARCHAR(16) NOT NULL DEFAULT 'pending',
  meta JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_season_window UNIQUE (season_id, window_index)
);
CREATE INDEX IF NOT EXISTS ix_season_windows_state ON season_windows (season_id, state);
CREATE TABLE IF NOT EXISTS season_characters (
  id VARCHAR(32) PRIMARY KEY,
  season_id VARCHAR(32) NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
  character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  player_id VARCHAR(32) NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  soul_id VARCHAR(32),
  mode VARCHAR(16) NOT NULL DEFAULT 'season',
  one_life BOOLEAN NOT NULL DEFAULT true,
  ended_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_season_character UNIQUE (character_id)
);
CREATE INDEX IF NOT EXISTS ix_season_player ON season_characters (season_id, player_id);

CREATE TABLE IF NOT EXISTS life_consequences (
  id VARCHAR(32) PRIMARY KEY,
  character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  season_id VARCHAR(32) REFERENCES seasons(id) ON DELETE SET NULL,
  source_kind VARCHAR(32) NOT NULL DEFAULT 'action',
  source_id VARCHAR(64),
  code VARCHAR(48) NOT NULL DEFAULT 'life.mark',
  domain VARCHAR(24) NOT NULL DEFAULT 'inner',
  summary_zh VARCHAR(320) NOT NULL DEFAULT '',
  summary_en VARCHAR(360) NOT NULL DEFAULT '',
  severity DOUBLE PRECISION NOT NULL DEFAULT 0.1,
  status VARCHAR(16) NOT NULL DEFAULT 'pending',
  due_game_seconds BIGINT,
  resolved_game_seconds BIGINT,
  effects JSONB NOT NULL DEFAULT '{}',
  parent_id VARCHAR(32),
  meta JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_consequence_character_status ON life_consequences (character_id, status, due_game_seconds);
CREATE INDEX IF NOT EXISTS ix_consequence_due ON life_consequences (status, due_game_seconds);

CREATE TABLE IF NOT EXISTS life_archives (
  id VARCHAR(32) PRIMARY KEY,
  character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  player_id VARCHAR(32) REFERENCES players(id) ON DELETE SET NULL,
  season_id VARCHAR(32) REFERENCES seasons(id) ON DELETE SET NULL,
  soul_id VARCHAR(32),
  name_zh VARCHAR(64) NOT NULL DEFAULT '',
  name_en VARCHAR(64) NOT NULL DEFAULT '',
  birth_gy INTEGER NOT NULL DEFAULT 0,
  death_gy INTEGER NOT NULL DEFAULT 0,
  death_cause VARCHAR(32) NOT NULL DEFAULT '',
  title_zh VARCHAR(120) NOT NULL DEFAULT '',
  title_en VARCHAR(140) NOT NULL DEFAULT '',
  epitaph_zh TEXT NOT NULL DEFAULT '',
  epitaph_en TEXT NOT NULL DEFAULT '',
  biography_zh TEXT NOT NULL DEFAULT '',
  biography_en TEXT NOT NULL DEFAULT '',
  key_events JSONB NOT NULL DEFAULT '[]',
  family JSONB NOT NULL DEFAULT '{}',
  legacy JSONB NOT NULL DEFAULT '{}',
  visibility VARCHAR(16) NOT NULL DEFAULT 'public',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_life_archive_character UNIQUE (character_id)
);
CREATE INDEX IF NOT EXISTS ix_life_archive_season ON life_archives (season_id, created_at);
CREATE INDEX IF NOT EXISTS ix_life_archive_name ON life_archives (name_zh);

CREATE TABLE IF NOT EXISTS life_marks (
  id VARCHAR(32) PRIMARY KEY,
  character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  consequence_id VARCHAR(32),
  kind VARCHAR(32) NOT NULL DEFAULT 'mark',
  title VARCHAR(120) NOT NULL DEFAULT '',
  text TEXT NOT NULL DEFAULT '',
  game_seconds BIGINT NOT NULL DEFAULT 0,
  meta JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_life_marks_character ON life_marks (character_id, game_seconds);


CREATE TABLE IF NOT EXISTS ritual_instances (
  id VARCHAR(32) PRIMARY KEY,
  host_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  subject_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  ritual_key VARCHAR(48) NOT NULL,
  kind VARCHAR(16) NOT NULL DEFAULT 'growth',
  title_zh VARCHAR(96) NOT NULL DEFAULT '',
  title_en VARCHAR(120) NOT NULL DEFAULT '',
  state VARCHAR(16) NOT NULL DEFAULT 'in_progress',
  step_index INTEGER NOT NULL DEFAULT 0,
  steps_completed JSONB NOT NULL DEFAULT '[]',
  due_game_seconds BIGINT,
  started_game_seconds BIGINT NOT NULL DEFAULT 0,
  completed_game_seconds BIGINT,
  meta JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_rituals_subject ON ritual_instances (subject_character_id, ritual_key);
CREATE INDEX IF NOT EXISTS ix_rituals_host ON ritual_instances (host_character_id, state);


CREATE TABLE IF NOT EXISTS ritual_participants (
  id VARCHAR(32) PRIMARY KEY,
  ritual_id VARCHAR(32) NOT NULL REFERENCES ritual_instances(id) ON DELETE CASCADE,
  character_id VARCHAR(32) REFERENCES characters(id) ON DELETE CASCADE,
  role VARCHAR(24) NOT NULL,
  name VARCHAR(64) NOT NULL DEFAULT '',
  required BOOLEAN NOT NULL DEFAULT true,
  state VARCHAR(16) NOT NULL DEFAULT 'auto',
  invited_game_seconds BIGINT NOT NULL DEFAULT 0,
  responded_game_seconds BIGINT,
  meta JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_ritual_participants_char ON ritual_participants (character_id, state);
CREATE INDEX IF NOT EXISTS ix_ritual_participants_ritual ON ritual_participants (ritual_id);


CREATE TABLE IF NOT EXISTS pregnancies (
  id VARCHAR(32) PRIMARY KEY,
  household_id VARCHAR(32) NOT NULL REFERENCES households(id) ON DELETE CASCADE,
  mother_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  father_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  initiated_by_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  state VARCHAR(16) NOT NULL DEFAULT 'pregnant',
  conceived_game_seconds BIGINT NOT NULL DEFAULT 0,
  birth_game_seconds BIGINT,
  child_character_id VARCHAR(32),
  meta JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_pregnancies_household ON pregnancies (household_id, state);
CREATE INDEX IF NOT EXISTS ix_pregnancies_mother ON pregnancies (mother_character_id, state);

CREATE TABLE IF NOT EXISTS birth_offers (
  id VARCHAR(32) PRIMARY KEY,
  invite_code VARCHAR(32) UNIQUE,
  visibility VARCHAR(12) NOT NULL DEFAULT 'open',
  status VARCHAR(12) NOT NULL DEFAULT 'open',
  father_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  mother_character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  household_id VARCHAR(32) NOT NULL REFERENCES households(id) ON DELETE CASCADE,
  family_id VARCHAR(32) NOT NULL REFERENCES families(id) ON DELETE CASCADE,
  zong_id VARCHAR(32) NOT NULL REFERENCES zong(id) ON DELETE CASCADE,
  location_id VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  home_town VARCHAR(64) NOT NULL DEFAULT '',
  surname VARCHAR(32) NOT NULL DEFAULT '',
  clan_name VARCHAR(64) NOT NULL DEFAULT '',
  expires_at TIMESTAMPTZ,
  claimed_player_id VARCHAR(32) REFERENCES players(id) ON DELETE SET NULL,
  claimed_character_id VARCHAR(32) UNIQUE,
  gender VARCHAR(8),
  given_name VARCHAR(32),
  full_name VARCHAR(64),
  birth_gy INTEGER,
  birth_game_seconds BIGINT,
  meta JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_birth_offers_pool ON birth_offers (visibility, status, expires_at);
CREATE INDEX IF NOT EXISTS ix_birth_offers_household ON birth_offers (household_id, status);
CREATE INDEX IF NOT EXISTS ix_birth_offers_player ON birth_offers (claimed_player_id);

CREATE TABLE IF NOT EXISTS honor_records (
  id VARCHAR(32) PRIMARY KEY,
  character_id VARCHAR(32) NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
  identity_id VARCHAR(32),
  scope VARCHAR(16) NOT NULL DEFAULT 'personal',
  code VARCHAR(48) NOT NULL DEFAULT '',
  title VARCHAR(48) NOT NULL DEFAULT '',
  text TEXT NOT NULL DEFAULT '',
  place_id VARCHAR(32),
  source_kind VARCHAR(24) NOT NULL DEFAULT '',
  source_id VARCHAR(64) NOT NULL DEFAULT '',
  cost TEXT NOT NULL DEFAULT '',
  witness VARCHAR(80) NOT NULL DEFAULT '',
  consequence_ref VARCHAR(64),
  game_seconds BIGINT NOT NULL DEFAULT 0,
  era_tag VARCHAR(16) NOT NULL DEFAULT 'pre_qin',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_honor_source UNIQUE (character_id, source_kind, source_id, code)
);
CREATE INDEX IF NOT EXISTS ix_honor_char ON honor_records (character_id, game_seconds);
CREATE INDEX IF NOT EXISTS ix_honor_place ON honor_records (place_id, scope);

CREATE TABLE IF NOT EXISTS history_reviews (
  id VARCHAR(32) PRIMARY KEY,
  reviewer_name VARCHAR(80) NOT NULL DEFAULT '',
  reviewer_org VARCHAR(120) NOT NULL DEFAULT '',
  scope VARCHAR(32) NOT NULL DEFAULT 'openworld_151',
  status VARCHAR(16) NOT NULL DEFAULT 'signed',
  notes TEXT NOT NULL DEFAULT '',
  caveats_ack BOOLEAN NOT NULL DEFAULT FALSE,
  signed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_history_reviews_signed ON history_reviews (status, signed_at);
