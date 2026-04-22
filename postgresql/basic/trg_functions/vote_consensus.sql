CREATE OR REPLACE FUNCTION check_vote_consensus()
RETURNS TRIGGER AS $$
DECLARE
    v_yes INT;
    v_no INT;
    new_status VARCHAR(20);
BEGIN
    SELECT 
        COUNT(*) FILTER (WHERE vote_value = TRUE),
        COUNT(*) FILTER (WHERE vote_value = FALSE)
    INTO v_yes, v_no
    FROM votes
    WHERE log_entry_id = NEW.log_entry_id OR log_entry_id = OLD.log_entry_id;

    IF v_yes > v_no THEN
        new_status := 'valid';
    ELSIF v_no > v_yes THEN
        new_status := 'rejected';
    ELSE
        new_status := 'pending';
    END IF;

    UPDATE log_entries
    SET status = new_status
    WHERE id = COALESCE(NEW.log_entry_id, OLD.log_entry_id);
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_vote_consensus ON votes;
CREATE TRIGGER trg_vote_consensus
AFTER INSERT OR UPDATE OR DELETE ON votes
FOR EACH ROW EXECUTE FUNCTION check_vote_consensus();
