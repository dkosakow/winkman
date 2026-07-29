import select
import sys
import termios
import threading
import time
import tty

from mpdClient import MPDConnection
from player import Player
from library import Library
from browser import Browser
from controller import Controller
from display import Display
from state import State
from input import Input
from command import Command


KEYBOARD_COMMANDS = {
    "w": Command.UP,
    "s": Command.DOWN,

    "e": Command.SELECT,
    "v": Command.ENTER_VOLUME_MODE,

    "\r": Command.PLAY_PAUSE,
    "\n": Command.PLAY_PAUSE,
    "p": Command.PLAY_PAUSE,

    "b": Command.BACK,
    "f": Command.PAGE_DOWN,

    "j": Command.TRANSPORT_BACK,
    "k": Command.TRANSPORT_FORWARD,

    "x": Command.RESTART_HIGHLIGHTED_PODCAST,

    "-": Command.VOLUME_DOWN,
    "+": Command.VOLUME_UP,
    "=": Command.VOLUME_UP,

    "m": Command.TOGGLE_MUTE,
    "r": Command.TOGGLE_SHUFFLE,
}


def readKeyboard():
    readable, _, _ = select.select(
        [sys.stdin],
        [],
        [],
        0,
    )

    if not readable:
        return None

    key = sys.stdin.read(1).lower()

    if key == "q":
        return Command.QUIT

    return KEYBOARD_COMMANDS.get(key)


def main():
    mpd = MPDConnection()

    player = None
    display = None
    gpioInput = None

    originalTerminalSettings = None

    # GPIO callbacks use this to request that the main thread redraw.
    redrawRequested = threading.Event()

    try:
        mpd.connect()

        player = Player(mpd)
        library = Library(mpd)

        if player.isPodcastPlaying():
            initialRootKind = "podcastsRoot"
        else:
            initialRootKind = "playlistsRoot"

        browser = Browser(
            library,
            initialRootKind=initialRootKind,
        )

        controller = Controller(
            browser,
            player,
        )

        state = State()
        display = Display()
        display.drawStartupAnimation()

        gpioInput = Input(
            controller,
            on_change=redrawRequested.set,
        )

        keyboardEnabled = sys.stdin.isatty()
        originalTerminalSettings = None

        if keyboardEnabled:
            originalTerminalSettings = termios.tcgetattr(
                sys.stdin
            )

            tty.setcbreak(
                sys.stdin.fileno()
            )

        # Request the first screen draw.
        redrawRequested.set()

        lastStateUpdate = 0.0
        stateUpdateInterval = 1.0

        while True:
            currentTime = time.monotonic()

            keyboardCommand = None
            if keyboardEnabled:
                keyboardCommand = readKeyboard()

            if keyboardCommand == Command.QUIT:
                break

            if keyboardCommand is not None:
                controller.handle(
                    keyboardCommand
                )

            player.updatePodcastProgress()

            if (
                currentTime
                - lastStateUpdate
                >= stateUpdateInterval
            ):
                state.update(player)
                lastStateUpdate = currentTime

            # Called regularly so timed UI behavior can advance.
            # display.draw() skips the physical e-ink update when
            # the rendered image is unchanged.
            display.draw(
                browser,
                state,
                controller,
            )

            time.sleep(0.20)

    except KeyboardInterrupt:
        pass

    finally:
        if player is not None:
            try:
                player.prepareForShutdown()
            except Exception as error:
                print(
                    f"\nCould not prepare playback for shutdown: {error}"
                )

        if display is not None:
            try:
                display.drawShutdownScreen()
            except Exception as error:
                print(
                    f"\nCould not draw shutdown screen: {error}"
                )

        if gpioInput is not None:
            try:
                gpioInput.close()
            except Exception as error:
                print(
                    f"\nCould not close GPIO input: {error}"
                )

        if display is not None:
            try:
                display.close()
            except Exception as error:
                print(
                    f"\nCould not close display: {error}"
                )

        if originalTerminalSettings is not None:
            try:
                if originalTerminalSettings is not None:
                    termios.tcsetattr(
                        sys.stdin,
                        termios.TCSADRAIN,
                        originalTerminalSettings,
                    )
            except termios.error:
                pass

        try:
            mpd.disconnect()
        except Exception:
            pass

        print("\nShutting down...")


if __name__ == "__main__":
    main()