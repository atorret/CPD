from datetime import datetime, timedelta
from abc import ABC, abstractmethod

class ValidationStrategy(ABC):
    @abstractmethod
    def process(self, valid: bool, value: float) -> dict:
        """
        Process the validation result and return the effect.
        Args:
            valid (bool): Whether the entry was voted valid.
            value (float): The value of the log entry.
        Returns:
            dict: Instructions for updating the counter (e.g., {'add_value': 10}).
        """
        pass

class WeightedRewardStrategy(ValidationStrategy):
    def __init__(self, multiplier=2.0):
        self.multiplier = multiplier

    def process(self, valid: bool, value: float) -> dict:
        if valid:
            return {'add_value': value * self.multiplier, 'status': 'valid'}
        else:
            return {'add_value': value * 1.0, 'status': 'invalid'} # Penalty or fallback

class StrictModeStrategy(ValidationStrategy):
    def process(self, valid: bool, value: float) -> dict:
        if valid:
            return {'add_value': value, 'status': 'valid'}
        else:
            return {'add_value': 0, 'status': 'invalid'}

class DualLedgerStrategy(ValidationStrategy):
    def process(self, valid: bool, value: float) -> dict:
        if valid:
            return {'add_verified': value, 'add_raw': value, 'status': 'valid'}
        else:
            return {'add_verified': 0, 'add_raw': value, 'status': 'invalid'}

class ValidationProcessor:
    def __init__(self, strategy: ValidationStrategy):
        self.strategy = strategy

    def process_entry(self, log_entry, votes, time_limit_hours=24):
        """
        Determines the outcome of a log entry based on votes and time.
        """
        now = datetime.utcnow()
        time_elapsed = now - log_entry.timestamp
        
        # Count votes
        yes_votes = sum(1 for v in votes if v.vote_value)
        no_votes = sum(1 for v in votes if not v.vote_value)
        total_votes = yes_votes + no_votes

        is_valid = False
        is_finalized = False
        
        # Logic: If majority YES, valid. If majority NO, invalid.
        # This is a simplified logic. Real app might have thresholds.
        if total_votes > 0:
            if yes_votes > no_votes:
                is_valid = True
                is_finalized = True
            elif no_votes >= yes_votes:
                is_valid = False
                is_finalized = True
        
        # Timeout Logic
        if not is_finalized and time_elapsed > timedelta(hours=time_limit_hours):
            # Default action on timeout: Approve (can be configurable)
            is_valid = True 
            is_finalized = True
            print(f"Entry {log_entry.id} timed out. Defaulting to Valid.")

        if is_finalized:
            result = self.strategy.process(is_valid, log_entry.value)
            return result
        
        return {'status': 'pending'}
