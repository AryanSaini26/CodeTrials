class User:
    id: int
    email: str


class Document:
    id: int
    owner_id: int  # ownership field
    title: str


class Payment:
    id: int
    amount: int


class WidgetThing:
    id: int
