CREATE OR REPLACE FUNCTION update_counter_summary()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'INSERT') THEN
        IF (NEW.status = 'valid') THEN
            INSERT INTO counter_summaries (counter_id, user_id, total_value)
            VALUES (NEW.counter_id, NEW.user_id, NEW.value)
            ON CONFLICT (counter_id, user_id) 
            DO UPDATE SET total_value = counter_summaries.total_value + NEW.value;
        END IF;
        RETURN NEW;
    ELSIF (TG_OP = 'DELETE') THEN
        IF (OLD.status = 'valid') THEN
            UPDATE counter_summaries
            SET total_value = total_value - OLD.value
            WHERE counter_id = OLD.counter_id AND user_id = OLD.user_id;
        END IF;
        RETURN OLD;
    ELSIF (TG_OP = 'UPDATE') THEN
        -- Subtract OLD count if it was valid
        IF (OLD.status = 'valid') THEN
            UPDATE counter_summaries
            SET total_value = total_value - OLD.value
            WHERE counter_id = OLD.counter_id AND user_id = OLD.user_id;
        END IF;
        
        -- Add NEW count if it is valid
        IF (NEW.status = 'valid') THEN
            INSERT INTO counter_summaries (counter_id, user_id, total_value)
            VALUES (NEW.counter_id, NEW.user_id, NEW.value)
            ON CONFLICT (counter_id, user_id) 
            DO UPDATE SET total_value = counter_summaries.total_value + NEW.value;
        END IF;
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;
