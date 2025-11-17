class Deduplicator:
    def __init__(self):
        self.seen = set()

    def is_duplicate(self, notification_id: str):
        if notification_id in self.seen:
            return True
        self.seen.add(notification_id)
        return False

    def clear(self):
        self.seen.clear()
