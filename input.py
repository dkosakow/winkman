import threading
from typing import Callable, Optional

from gpiozero import Button, RotaryEncoder

from command import Command


class Input:
    HOLD_TIME = 0.7
    HOLD_REPEAT_INTERVAL = 1.0
    DOUBLE_PRESS_TIME = 0.30
    BOUNCE_TIME = 0.03

    # BCM GPIO assignments
    ENCODER_A_GPIO = 23
    ENCODER_B_GPIO = 27
    ENCODER_BUTTON_GPIO = 22

    BACK_BUTTON_GPIO = 5
    PLAY_BUTTON_GPIO = 6
    FORWARD_BUTTON_GPIO = 13

    def __init__(
        self,
        controller,
        on_change: Optional[Callable[[], None]] = None,
    ):
        self.controller = controller
        self.on_change = on_change

        self.backWasHeld = False
        self.playWasHeld = False
        self.forwardWasHeld = False
        self.encoderWasHeld = False

        self.backClickTimer = None
        self.playClickTimer = None

        self.backRepeatTimer = None
        self.forwardRepeatTimer = None

        # ------------------------------------------------------------
        # Rotary encoder
        #
        # Encoder A was moved from GPIO17 to GPIO23 because GPIO17 is
        # now used by the Waveshare display reset line.
        # ------------------------------------------------------------

        self.encoder = RotaryEncoder(
            self.ENCODER_A_GPIO,
            self.ENCODER_B_GPIO,
            wrap=True,
        )

        self.encoderButton = Button(
            self.ENCODER_BUTTON_GPIO,
            pull_up=True,
            bounce_time=self.BOUNCE_TIME,
            hold_time=self.HOLD_TIME,
            hold_repeat=False,
        )

        # ------------------------------------------------------------
        # Physical buttons
        # ------------------------------------------------------------

        self.backButton = Button(
            self.BACK_BUTTON_GPIO,
            pull_up=True,
            bounce_time=self.BOUNCE_TIME,
            hold_time=self.HOLD_TIME,
            hold_repeat=False,
        )

        self.playButton = Button(
            self.PLAY_BUTTON_GPIO,
            pull_up=True,
            bounce_time=self.BOUNCE_TIME,
            hold_time=self.HOLD_TIME,
            hold_repeat=False,
        )

        self.forwardButton = Button(
            self.FORWARD_BUTTON_GPIO,
            pull_up=True,
            bounce_time=self.BOUNCE_TIME,
            hold_time=self.HOLD_TIME,
            hold_repeat=False,
        )

        # Encoder callbacks
        self.encoder.when_rotated_clockwise = self.encoderCW
        self.encoder.when_rotated_counter_clockwise = self.encoderCCW

        self.encoderButton.when_pressed = self.encoderPressed
        self.encoderButton.when_held = self.encoderHeld
        self.encoderButton.when_released = self.encoderReleased

        # Back callbacks
        self.backButton.when_pressed = self.backPressed
        self.backButton.when_held = self.backHeld
        self.backButton.when_released = self.backReleased

        # Play callbacks
        self.playButton.when_pressed = self.playPressed
        self.playButton.when_held = self.playHeld
        self.playButton.when_released = self.playReleased

        # Forward callbacks
        self.forwardButton.when_pressed = self.forwardPressed
        self.forwardButton.when_held = self.forwardHeld
        self.forwardButton.when_released = self.forwardReleased

    # ================================================================
    # Command dispatch
    # ================================================================

    def sendCommand(self, command):
        """
        Send a command to the controller and request a display redraw.

        GPIO Zero callbacks may run outside the main application loop.
        The redraw callback should therefore only signal that a redraw
        is needed; main.py performs the actual e-ink update.
        """
        self.controller.handle(command)

        if self.on_change is not None:
            self.on_change()

    # ================================================================
    # Rotary encoder
    # ================================================================

    def encoderCW(self):
        self.sendCommand(Command.DOWN)

    def encoderCCW(self):
        self.sendCommand(Command.UP)

    def encoderPressed(self):
        self.encoderWasHeld = False

    def encoderHeld(self):
        self.encoderWasHeld = True

        self.sendCommand(
            Command.ENTER_VOLUME_MODE
        )

    def encoderReleased(self):
        if not self.encoderWasHeld:
            self.sendCommand(
                Command.SELECT
            )

    # ================================================================
    # Back button
    # ================================================================

    def backPressed(self):
        self.backWasHeld = False

    def backHeld(self):
        self.backWasHeld = True

        self.cancelTimer("backClickTimer")

        self.sendCommand(
            Command.TRANSPORT_BACK
        )

        self.scheduleBackRepeat()

    def backReleased(self):
        self.cancelTimer("backRepeatTimer")

        if self.backWasHeld:
            return

        if self.timerIsActive(self.backClickTimer):
            self.cancelTimer("backClickTimer")

            self.sendCommand(
                Command.TOGGLE_MUTE
            )
            return

        self.backClickTimer = self.startTimer(
            self.DOUBLE_PRESS_TIME,
            self.sendBackShortPress,
        )

    def sendBackShortPress(self):
        self.backClickTimer = None

        self.sendCommand(
            Command.BACK
        )

    def scheduleBackRepeat(self):
        self.cancelTimer("backRepeatTimer")

        self.backRepeatTimer = self.startTimer(
            self.HOLD_REPEAT_INTERVAL,
            self.repeatBack,
        )

    def repeatBack(self):
        self.backRepeatTimer = None

        if not self.backButton.is_pressed:
            return

        self.sendCommand(
            Command.REWIND_REPEAT
        )

        self.scheduleBackRepeat()

    # ================================================================
    # Play button
    # ================================================================

    def playPressed(self):
        self.playWasHeld = False

    def playHeld(self):
        self.playWasHeld = True

        self.cancelTimer("playClickTimer")

        self.sendCommand(
            Command.RESTART_HIGHLIGHTED_PODCAST
        )

    def playReleased(self):
        if self.playWasHeld:
            return

        if self.timerIsActive(self.playClickTimer):
            self.cancelTimer("playClickTimer")

            self.sendCommand(
                Command.TOGGLE_SHUFFLE
            )
            return

        self.playClickTimer = self.startTimer(
            self.DOUBLE_PRESS_TIME,
            self.sendPlayShortPress,
        )

    def sendPlayShortPress(self):
        self.playClickTimer = None

        self.sendCommand(
            Command.PLAY_PAUSE
        )

    # ================================================================
    # Forward button
    # ================================================================

    def forwardPressed(self):
        self.forwardWasHeld = False

    def forwardHeld(self):
        self.forwardWasHeld = True

        self.sendCommand(
            Command.TRANSPORT_FORWARD
        )

        self.scheduleForwardRepeat()

    def forwardReleased(self):
        self.cancelTimer("forwardRepeatTimer")

        if not self.forwardWasHeld:
            self.sendCommand(
                Command.PAGE_DOWN
            )

    def scheduleForwardRepeat(self):
        self.cancelTimer("forwardRepeatTimer")

        self.forwardRepeatTimer = self.startTimer(
            self.HOLD_REPEAT_INTERVAL,
            self.repeatForward,
        )

    def repeatForward(self):
        self.forwardRepeatTimer = None

        if not self.forwardButton.is_pressed:
            return

        self.sendCommand(
            Command.FAST_FORWARD_REPEAT
        )

        self.scheduleForwardRepeat()

    # ================================================================
    # Timer helpers
    # ================================================================

    def startTimer(self, delay, callback):
        timer = threading.Timer(
            delay,
            callback,
        )

        timer.daemon = True
        timer.start()

        return timer

    def timerIsActive(self, timer):
        return (
            timer is not None
            and timer.is_alive()
        )

    def cancelTimer(self, attributeName):
        timer = getattr(
            self,
            attributeName,
            None,
        )

        if timer is not None:
            timer.cancel()

        setattr(
            self,
            attributeName,
            None,
        )

    # ================================================================
    # Shutdown
    # ================================================================

    def close(self):
        """
        Stop timers and release all GPIO resources.
        """
        for attributeName in (
            "backClickTimer",
            "playClickTimer",
            "backRepeatTimer",
            "forwardRepeatTimer",
        ):
            self.cancelTimer(attributeName)

        self.encoder.close()
        self.encoderButton.close()

        self.backButton.close()
        self.playButton.close()
        self.forwardButton.close()