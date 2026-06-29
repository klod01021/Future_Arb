from enum import Enum


class InstrumentType(str, Enum):
    INDEX = "index"
    SINGLE_STOCK = "single_stock"


class ArbSignal(str, Enum):
    NONE = "none"
    WATCH = "watch"
    ACTION = "action"
