-- Lược đồ 21 bảng SQL Server (T-SQL) cho phần mềm quản lý giải đấu ARENA.
-- Có thể chạy trực tiếp trong SQL Server Management Studio (SSMS) hoặc qua ứng dụng.
-- Toàn bộ lệnh đều an toàn khi chạy lại (idempotent), không ghi đè dữ liệu sẵn có.

IF OBJECT_ID(N'dbo.colleges', N'U') IS NULL
CREATE TABLE dbo.colleges (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(120) NOT NULL UNIQUE
);

IF OBJECT_ID(N'dbo.classes', N'U') IS NULL
CREATE TABLE dbo.classes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    college_id INT NOT NULL REFERENCES dbo.colleges(id),
    name NVARCHAR(120) NOT NULL UNIQUE
);

IF OBJECT_ID(N'dbo.students', N'U') IS NULL
CREATE TABLE dbo.students (
    id INT IDENTITY(1,1) PRIMARY KEY,
    code NVARCHAR(30) NOT NULL UNIQUE,
    full_name NVARCHAR(120) NOT NULL,
    game_id NVARCHAR(64) NOT NULL UNIQUE,
    ign NVARCHAR(80) NOT NULL,
    class_id INT NOT NULL REFERENCES dbo.classes(id)
);

IF OBJECT_ID(N'dbo.users', N'U') IS NULL
CREATE TABLE dbo.users (
    id INT IDENTITY(1,1) PRIMARY KEY,
    username NVARCHAR(80) NOT NULL UNIQUE,
    password_hash NVARCHAR(512) NOT NULL,
    student_id INT NULL REFERENCES dbo.students(id),
    role NVARCHAR(20) NOT NULL CHECK (role IN (N'admin', N'organizer', N'referee', N'student')),
    active INT NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'UX_users_student_id' AND object_id = OBJECT_ID(N'dbo.users'))
CREATE UNIQUE INDEX UX_users_student_id ON dbo.users(student_id) WHERE student_id IS NOT NULL;

IF OBJECT_ID(N'dbo.role_permissions', N'U') IS NULL
CREATE TABLE dbo.role_permissions (
    role NVARCHAR(20) NOT NULL,
    permission NVARCHAR(40) NOT NULL,
    PRIMARY KEY (role, permission)
);

IF OBJECT_ID(N'dbo.teams', N'U') IS NULL
CREATE TABLE dbo.teams (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(100) NOT NULL UNIQUE,
    tag NVARCHAR(16) NOT NULL,
    captain_id INT NOT NULL REFERENCES dbo.students(id),
    active INT NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

IF OBJECT_ID(N'dbo.memberships', N'U') IS NULL
CREATE TABLE dbo.memberships (
    id INT IDENTITY(1,1) PRIMARY KEY,
    team_id INT NOT NULL REFERENCES dbo.teams(id),
    student_id INT NOT NULL REFERENCES dbo.students(id),
    status NVARCHAR(16) NOT NULL CHECK (status IN (N'invited', N'accepted', N'declined', N'left')),
    position NVARCHAR(40) NOT NULL DEFAULT N'',
    UNIQUE (team_id, student_id)
);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'one_current_team' AND object_id = OBJECT_ID(N'dbo.memberships'))
CREATE UNIQUE INDEX one_current_team ON dbo.memberships(student_id) WHERE status = N'accepted';

IF OBJECT_ID(N'dbo.events', N'U') IS NULL
CREATE TABLE dbo.events (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(150) NOT NULL,
    format NVARCHAR(20) NOT NULL CHECK (format IN (N'knockout', N'roundrobin')),
    status NVARCHAR(20) NOT NULL DEFAULT N'draft' CHECK (status IN (N'draft', N'open', N'locked', N'live', N'finished')),
    opens NVARCHAR(20) NOT NULL,
    closes NVARCHAR(20) NOT NULL,
    reserve_max INT NOT NULL DEFAULT 2 CHECK (reserve_max BETWEEN 0 AND 2),
    win_points INT NOT NULL DEFAULT 3,
    loss_points INT NOT NULL DEFAULT 0,
    pool BIGINT NOT NULL DEFAULT 0 CHECK (pool >= 0),
    CHECK (opens < closes),
    CHECK (win_points > loss_points AND loss_points >= 0)
);

IF OBJECT_ID(N'dbo.entries', N'U') IS NULL
CREATE TABLE dbo.entries (
    id INT IDENTITY(1,1) PRIMARY KEY,
    event_id INT NOT NULL REFERENCES dbo.events(id),
    team_id INT NOT NULL REFERENCES dbo.teams(id),
    status NVARCHAR(20) NOT NULL CHECK (status IN (N'pending', N'approved', N'rejected', N'withdrawn')),
    reason NVARCHAR(300) NOT NULL DEFAULT N'',
    reviewer_id INT NULL REFERENCES dbo.users(id),
    created NVARCHAR(20) NOT NULL,
    UNIQUE (event_id, team_id)
);

IF OBJECT_ID(N'dbo.rosters', N'U') IS NULL
CREATE TABLE dbo.rosters (
    id INT IDENTITY(1,1) PRIMARY KEY,
    entry_id INT NOT NULL REFERENCES dbo.entries(id),
    event_id INT NOT NULL REFERENCES dbo.events(id),
    student_id INT NOT NULL REFERENCES dbo.students(id),
    starter INT NOT NULL CHECK (starter IN (0, 1)),
    holding INT NOT NULL CHECK (holding IN (0, 1)),
    UNIQUE (entry_id, student_id)
);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'no_cross_team' AND object_id = OBJECT_ID(N'dbo.rosters'))
CREATE UNIQUE INDEX no_cross_team ON dbo.rosters(event_id, student_id) WHERE holding = 1;

IF OBJECT_ID(N'dbo.rounds', N'U') IS NULL
CREATE TABLE dbo.rounds (
    id INT IDENTITY(1,1) PRIMARY KEY,
    event_id INT NOT NULL REFERENCES dbo.events(id),
    number INT NOT NULL,
    name NVARCHAR(80) NOT NULL,
    UNIQUE (event_id, number)
);

IF OBJECT_ID(N'dbo.matches', N'U') IS NULL
CREATE TABLE dbo.matches (
    id INT IDENTITY(1,1) PRIMARY KEY,
    event_id INT NOT NULL REFERENCES dbo.events(id),
    round_id INT NOT NULL REFERENCES dbo.rounds(id),
    slot INT NOT NULL,
    team_a INT NULL REFERENCES dbo.teams(id),
    team_b INT NULL REFERENCES dbo.teams(id),
    best_of INT NOT NULL CHECK (best_of IN (3, 5)),
    starts NVARCHAR(20) NULL,
    ends NVARCHAR(20) NULL,
    referee_id INT NULL REFERENCES dbo.users(id),
    state NVARCHAR(20) NOT NULL DEFAULT N'scheduled' CHECK (state IN (N'scheduled', N'live', N'finished', N'bye')),
    winner_id INT NULL REFERENCES dbo.teams(id),
    next_id INT NULL REFERENCES dbo.matches(id),
    next_slot NVARCHAR(4) NULL CHECK (next_slot IN (N'a', N'b')),
    version INT NOT NULL DEFAULT 1,
    CHECK (team_a IS NULL OR team_b IS NULL OR team_a <> team_b),
    CHECK (starts IS NULL OR ends IS NULL OR starts < ends),
    UNIQUE (round_id, slot)
);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'unique_target' AND object_id = OBJECT_ID(N'dbo.matches'))
CREATE UNIQUE INDEX unique_target ON dbo.matches(next_id, next_slot) WHERE next_id IS NOT NULL;

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'event_schedule' AND object_id = OBJECT_ID(N'dbo.matches'))
CREATE INDEX event_schedule ON dbo.matches(event_id, starts);

IF OBJECT_ID(N'dbo.heroes', N'U') IS NULL
CREATE TABLE dbo.heroes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(100) NOT NULL UNIQUE,
    active INT NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

IF OBJECT_ID(N'dbo.games', N'U') IS NULL
CREATE TABLE dbo.games (
    id INT IDENTITY(1,1) PRIMARY KEY,
    match_id INT NOT NULL REFERENCES dbo.matches(id),
    number INT NOT NULL CHECK (number > 0),
    winner_id INT NOT NULL REFERENCES dbo.teams(id),
    duration INT NOT NULL CHECK (duration > 0),
    exception_reason NVARCHAR(500) NOT NULL DEFAULT N'',
    author_id INT NOT NULL REFERENCES dbo.users(id),
    UNIQUE (match_id, number)
);

IF OBJECT_ID(N'dbo.stats', N'U') IS NULL
CREATE TABLE dbo.stats (
    game_id INT NOT NULL REFERENCES dbo.games(id),
    student_id INT NOT NULL REFERENCES dbo.students(id),
    team_id INT NOT NULL REFERENCES dbo.teams(id),
    hero_id INT NOT NULL REFERENCES dbo.heroes(id),
    kills INT NOT NULL CHECK (kills >= 0),
    deaths INT NOT NULL CHECK (deaths >= 0),
    assists INT NOT NULL CHECK (assists >= 0),
    gold INT NULL CHECK (gold >= 0),
    PRIMARY KEY (game_id, student_id)
);

IF OBJECT_ID(N'dbo.bans', N'U') IS NULL
CREATE TABLE dbo.bans (
    game_id INT NOT NULL REFERENCES dbo.games(id),
    team_id INT NOT NULL REFERENCES dbo.teams(id),
    hero_id INT NOT NULL REFERENCES dbo.heroes(id),
    PRIMARY KEY (game_id, hero_id)
);

IF OBJECT_ID(N'dbo.prizes', N'U') IS NULL
CREATE TABLE dbo.prizes (
    event_id INT NOT NULL REFERENCES dbo.events(id),
    rank INT NOT NULL CHECK (rank > 0),
    amount BIGINT NOT NULL CHECK (amount >= 0),
    PRIMARY KEY (event_id, rank)
);

IF OBJECT_ID(N'dbo.final_results', N'U') IS NULL
CREATE TABLE dbo.final_results (
    event_id INT NOT NULL REFERENCES dbo.events(id),
    team_id INT NOT NULL REFERENCES dbo.teams(id),
    rank INT NOT NULL CHECK (rank > 0),
    amount BIGINT NOT NULL CHECK (amount >= 0),
    reason NVARCHAR(500) NOT NULL DEFAULT N'',
    author_id INT NOT NULL REFERENCES dbo.users(id),
    created NVARCHAR(20) NOT NULL,
    PRIMARY KEY (event_id, team_id)
);

IF OBJECT_ID(N'dbo.audit', N'U') IS NULL
CREATE TABLE dbo.audit (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL REFERENCES dbo.users(id),
    action NVARCHAR(50) NOT NULL,
    entity NVARCHAR(120) NOT NULL,
    detail NVARCHAR(MAX) NOT NULL DEFAULT N'',
    created NVARCHAR(20) NOT NULL
);

IF OBJECT_ID(N'dbo.notifications', N'U') IS NULL
CREATE TABLE dbo.notifications (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL REFERENCES dbo.users(id),
    message NVARCHAR(300) NOT NULL,
    [read] INT NOT NULL DEFAULT 0 CHECK ([read] IN (0, 1)),
    created NVARCHAR(20) NOT NULL
);

IF OBJECT_ID(N'dbo.login_limits', N'U') IS NULL
CREATE TABLE dbo.login_limits (
    bucket NVARCHAR(160) PRIMARY KEY,
    attempts INT NOT NULL,
    until FLOAT NOT NULL
);
