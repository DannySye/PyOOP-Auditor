from abc import ABC, abstractmethod


class BaseWorker(ABC):
    @abstractmethod
    def process(self, payload, mode):
        pass

    @abstractmethod
    def flush(self):
        pass


class MixinAlpha:
    def helper_a(self):
        return 1


class MixinBeta:
    def helper_b(self):
        return 2


class LevelOne(BaseWorker):
    def process(self, payload, mode):
        return payload

    def flush(self):
        return None


class LevelTwo(LevelOne):
    pass


class LevelThree(LevelTwo):
    pass


class LevelFour(LevelThree):
    pass


class GodAntiPatternWorker(LevelFour, MixinAlpha, MixinBeta):
    def __init__(self):
        self.db_connection = None
        self.cache = {}
        self.users = []
        self.config = {}
        self.state = "dirty"
        self.counter = 0

    def process(self):
        try:
            self.counter += 1
        except:
            pass

    def run_risky(self):
        try:
            return int(self.state)
        except Exception:
            pass


class IncompleteWorker(BaseWorker):
    def process(self, payload, mode):
        return payload
