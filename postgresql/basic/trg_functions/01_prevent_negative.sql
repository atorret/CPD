CREATE OR REPLACE FUNCTION check_non_negative_total()
RETURNS TRIGGER AS $$
DECLARE
    current_total NUMERIC;
BEGIN
    -- Calculate current total for the counter
    SELECT COALESCE(SUM(value), 0) INTO current_total
    FROM log_entries
    WHERE counter_id = NEW.counter_id;

    -- Check if new total would be negative
    IF current_total + NEW.value < 0 THEN
        RAISE EXCEPTION 'Counter total cannot be negative (Current: %, Change: %)', current_total, NEW.value;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;