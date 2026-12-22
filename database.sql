CREATE TABLE IF NOT EXISTS owners (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    farm_name VARCHAR(100) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cattle (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cattle_code VARCHAR(30) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(50) DEFAULT 'Sapi Potong',
    location VARCHAR(100) NOT NULL,
    status VARCHAR(30) DEFAULT 'Normal',
    temperature DECIMAL(5,2) DEFAULT 38.00,
    pulse INT DEFAULT 70,
    collar_status VARCHAR(20) DEFAULT 'Online',
    last_update DATETIME DEFAULT CURRENT_TIMESTAMP,
    owner_id INTEGER,
    FOREIGN KEY (owner_id) REFERENCES owners(id)
);

CREATE TABLE IF NOT EXISTS collar_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cattle_id INTEGER NOT NULL,
    temperature DECIMAL(5,2) NOT NULL,
    pulse INT NOT NULL,
    battery_level INT DEFAULT 100,
    signal_strength INT DEFAULT 80,
    recorded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cattle_id) REFERENCES cattle(id)
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cattle_id INTEGER NOT NULL,
    alert_type VARCHAR(50) NOT NULL,
    level VARCHAR(20) DEFAULT 'warning',
    message TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cattle_id) REFERENCES cattle(id)
);

CREATE TABLE IF NOT EXISTS system_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL,
    temp_low_limit DECIMAL(5,2) DEFAULT 36.5,
    temp_high_limit DECIMAL(5,2) DEFAULT 39.5,
    sms_alert BOOLEAN DEFAULT 1,
    whatsapp_alert BOOLEAN DEFAULT 1,
    sensor_temp BOOLEAN DEFAULT 1,
    sensor_pulse BOOLEAN DEFAULT 1,
    gps_tracking BOOLEAN DEFAULT 1,
    auto_sync BOOLEAN DEFAULT 1,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES owners(id)
);

CREATE TABLE IF NOT EXISTS sensor_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cattle_id INTEGER NOT NULL,
    temperature DECIMAL(5,2) NOT NULL,
    pulse INT NOT NULL,
    battery_level INT DEFAULT 100,
    signal_strength INT DEFAULT 80,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cattle_id) REFERENCES cattle(id)
);

CREATE TABLE IF NOT EXISTS iot_devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL,
    device_id VARCHAR(50) NOT NULL UNIQUE,
    device_name VARCHAR(100) NOT NULL,
    api_key VARCHAR(255) NOT NULL,
    status VARCHAR(20) DEFAULT 'Offline',
    last_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES owners(id)
);

INSERT INTO owners (username, password_hash, full_name, farm_name)
VALUES (
    'pemilikkandang',
    'KandangA01',
    'Pemilik Kandang',
    'Kandang Sapi Makmur'
)
ON CONFLICT(username) DO NOTHING;
