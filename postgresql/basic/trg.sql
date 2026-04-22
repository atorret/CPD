-- trg.sql
-- Trigger Definitions

DROP TRIGGER IF EXISTS trg_update_users_timestamp ON users;
CREATE TRIGGER trg_update_users_timestamp
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE PROCEDURE update_timestamp();

DROP TRIGGER IF EXISTS trg_update_counters_timestamp ON counters;
CREATE TRIGGER trg_update_counters_timestamp
    BEFORE UPDATE ON counters
    FOR EACH ROW
    EXECUTE PROCEDURE update_timestamp();

DROP TRIGGER IF EXISTS trg_update_logs_timestamp ON log_entries;
CREATE TRIGGER trg_update_logs_timestamp
    BEFORE UPDATE ON log_entries
    FOR EACH ROW
    EXECUTE PROCEDURE update_timestamp();

DROP TRIGGER IF EXISTS trg_check_non_negative_total ON log_entries;
CREATE TRIGGER trg_check_non_negative_total
BEFORE INSERT ON log_entries
FOR EACH ROW
EXECUTE FUNCTION check_non_negative_total();

DROP TRIGGER IF EXISTS trg_update_summary ON log_entries;
CREATE TRIGGER trg_update_summary
AFTER INSERT OR UPDATE OR DELETE ON log_entries
FOR EACH ROW EXECUTE FUNCTION update_counter_summary();

DROP TRIGGER IF EXISTS trg_vote_consensus ON votes;
CREATE TRIGGER trg_vote_consensus
AFTER INSERT OR UPDATE OR DELETE ON votes
FOR EACH ROW EXECUTE FUNCTION check_vote_consensus();

