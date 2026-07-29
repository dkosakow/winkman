from enum import Enum, auto


class Command(Enum):
    UP = auto()
    DOWN = auto()

    SELECT = auto()
    BACK = auto()
    PAGE_DOWN = auto()

    ENTER_VOLUME_MODE = auto()
    EXIT_VOLUME_MODE = auto()

    PLAY_PAUSE = auto()
    RESTART_HIGHLIGHTED_PODCAST = auto()

    TRANSPORT_BACK = auto()
    TRANSPORT_FORWARD = auto()
    REWIND_REPEAT = auto()
    FAST_FORWARD_REPEAT = auto()

    VOLUME_UP = auto()
    VOLUME_DOWN = auto()
    TOGGLE_MUTE = auto()

    TOGGLE_SHUFFLE = auto()

    QUIT = auto()