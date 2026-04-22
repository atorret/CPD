-- dml.sql
-- Data Manipulation Language: Sample Values

-- Insert Users (Password hashes are mocks)
-- Insert Users (Password hashes are mocks)
INSERT INTO users (username, password_hash, role) VALUES 
('Arnau', 'mock_hash_123', 'Admin'),
('TestUser', 'mock_hash_456', 'User'),
('GymBro_1', 'mock_hash_789', 'User')
ON CONFLICT (username) DO NOTHING;

-- Insert Counters
INSERT INTO counters (name, type, config_json) VALUES 
('Daily Pushups', 'int', '{"min": 10, "reward_multiplier": 1.5}'),
('Water Intake (L)', 'float', '{"target": 3.0}'),
('Reading (Pages)', 'int', '{}');

-- Insert Log Entries
INSERT INTO log_entries (counter_id, user_id, value, status) VALUES
(1, 1, 50, 'valid'),
(2, 1, 1.5, 'pending');

-- Insert Votes
INSERT INTO votes (log_entry_id, user_id, vote_value) VALUES
(2, 2, TRUE);