class InMemoryDB:
    def __init__(self):
        self.store = {}
    def save(self, nid, data):
        self.store[nid] = data
    def get(self, nid):
        return self.store.get(nid)
