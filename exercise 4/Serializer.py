class Message:

    def __init__(self, message_type, mwhs, admin):
        self.message_type = message_type
        self.mwhs = mwhs
        self.admin = admin

    @property
    def proposal(self):
        return {
            "message_type": self.message_type,
            "mwhs": self.mwhs,
            "admin": self.admin
        }

    def __asdict__(self):
        return {
            "message_type": self.message_type,
            "mwhs": self.mwhs,
            "admin": self.admin
        }

    @classmethod
    def __fromdict__(cls, attrs):
        return cls(**attrs)

    @classmethod
    def __serializer__(cls):
        return (cls, cls.__asdict__, cls.__fromdict__)

    