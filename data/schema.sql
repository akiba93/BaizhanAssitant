-- 百战技能数据库 schema
CREATE TABLE IF NOT EXISTS characters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    server TEXT,
    region TEXT,
    essence REAL,  -- 精力
    stamina REAL,  -- 耐力
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_dps INTEGER DEFAULT 0,  -- 是否输出
    is_n INTEGER DEFAULT 0,  -- 是否奶
    owner TEXT DEFAULT '',  -- 账号主人
    is_CD INTEGER DEFAULT 0,  -- 本周是否已打过(0=未打, 1=已打)
    UNIQUE(name, server)
);

CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    character_id INTEGER NOT NULL,
    skill_name TEXT NOT NULL,
    skill_level INTEGER NOT NULL,  -- 8, 9, 10
    attribute_type TEXT,  -- 红破/黄破/蓝破/绿破/紫破/白破/黑破
    is_common BOOLEAN DEFAULT 0,  -- 是否为常用技能
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (character_id) REFERENCES characters(id) ON DELETE CASCADE,
    UNIQUE(character_id, skill_name)
);

-- BOSS掉落表（来源JX3BOX）
CREATE TABLE IF NOT EXISTS boss_drops (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name TEXT NOT NULL,
    boss_name TEXT NOT NULL,
    color TEXT,  -- 红色/黄色/蓝色/绿色/紫色/黑色/无颜色
    cooldown TEXT,  -- 调息时间
    effect TEXT,  -- 效果描述
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(skill_name, boss_name)
);

CREATE INDEX IF NOT EXISTS idx_skills_character ON skills(character_id);
CREATE INDEX IF NOT EXISTS idx_skills_level ON skills(skill_level);
CREATE INDEX IF NOT EXISTS idx_skills_attribute ON skills(attribute_type);
CREATE INDEX IF NOT EXISTS idx_boss_drops_skill ON boss_drops(skill_name);
CREATE INDEX IF NOT EXISTS idx_boss_drops_boss ON boss_drops(boss_name);
