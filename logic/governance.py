import random

class Governance:
    """
    Handles permission checks based on User roles.
    """
    
    @staticmethod
    def can_modify_settings(user):
        """
        Checks if the user has Admin privileges.
        user: User model instance
        """
        if not user:
            return False
        return user.role == 'Admin'

    @staticmethod
    def can_ban_member(user):
        return user.role == 'Admin'

    def check_governance_approval(self, action_type, context_id):
        """
        Mock governance check.
        In a real app, this would query the DB for active governance votes.
        Returns True if >50% approval.
        """
        print(f"Initiating Governance Check for action: {action_type} on ID: {context_id}")
        
        # Mocking a vote result
        # Simulate fetching active members and their votes
        active_members_count = 10 
        yes_votes = random.randint(0, 10)
        
        approval_rate = yes_votes / active_members_count
        print(f"Vote Result: {yes_votes}/{active_members_count} ({approval_rate*100}%)")
        
        if approval_rate > 0.5:
            return True
        else:
            return False
