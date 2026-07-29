from __future__ import annotations

import threading
import time
from pathlib import Path

from PIL import (
    Image,
    ImageChops,
    ImageDraw,
    ImageFont,
)

from eink.waveshare_epd import epd2in13_V4

FONT_PATH = Path(
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
)

BOLD_FONT_PATH = Path(
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
)


class EInkDisplay:
    """
    Waveshare 2.13-inch V4 e-paper display for WinkMan.

    The first rendered frame establishes the partial-refresh base image.
    Later changed frames use partial refreshes.

    Identical frames are ignored.
    """

    HEADER_BOTTOM = 37
    FOOTER_HEIGHT = 24

    MENU_X = 5
    MENU_Y = 42
    MENU_ROW_SPACING = 21

    BATTERY_X = 3
    SPEAKER_X = 40
    BT_X = 72
    SHUFFLE_X = 93

    FULL_REFRESH_INTERVAL = 30

    # Selected-item pagination.
    HOVER_DELAY = 3.0
    HOVER_PAGE_INTERVAL = 1.6

    def __init__(
        self,
        clearOnStart=True,
    ):
        self.epd = epd2in13_V4.EPD()

        self.lock = threading.Lock()
        self.closed = False

        self.previousImage = None
        self.partialRefreshCount = 0

        # Hover/paginated-label state.
        self.hoverSelectionKey = None
        self.hoverStartedAt = time.monotonic()

        self.headerTitleFont = ImageFont.truetype(
            str(BOLD_FONT_PATH),
            13,
        )

        self.headerInfoFont = ImageFont.truetype(
            str(FONT_PATH),
            11,
        )

        self.bodyFont = ImageFont.truetype(
            str(FONT_PATH),
            15,
        )

        self.footerFont = ImageFont.truetype(
            str(FONT_PATH),
            12,
        )

        self.footerBoldFont = ImageFont.truetype(
            str(BOLD_FONT_PATH),
            11,
        )

        self.faceFont = ImageFont.truetype(
            str(FONT_PATH),
            40,
        )

        result = self.epd.init()

        if result == -1:
            raise RuntimeError(
                "Could not initialize the e-paper display."
            )

        if clearOnStart:
            self.epd.Clear(0xFF)

    # ================================================================
    # Interface
    # ================================================================
    def draw(
        self,
        browser,
        state,
        controller,
        force=False,
    ):
        with self.lock:
            if self.closed:
                return False

            image = self.makeImage(
                browser,
                state,
                controller,
            )

            if (
                not force
                and self.previousImage is not None
                and self.imagesAreEqual(
                    image,
                    self.previousImage,
                )
            ):
                return False

            imageBuffer = self.epd.getbuffer(
                image
            )

            needsBaseRefresh = (
                self.previousImage is None
                or self.partialRefreshCount
                >= self.FULL_REFRESH_INTERVAL
            )

            if needsBaseRefresh:
                self.epd.displayPartBaseImage(
                    imageBuffer
                )

                self.partialRefreshCount = 0

            else:
                changedBounds = self.changedBounds(
                    self.previousImage,
                    image,
                )

                self.displayChangedRegion(
                    image,
                    imageBuffer,
                    changedBounds,
                )

                self.partialRefreshCount += 1

            self.previousImage = image.copy()

            return True


    def drawStartupAnimation(self):
        """Wake WinkMan with a small bounce and a final wink."""
        frames = [
            self.makeFaceImage(
                eyeStyle="sleeping",
                verticalOffset=4,
            ),
            self.makeFaceImage(
                eyeStyle="open",
                verticalOffset=0,
            ),
            self.makeFaceImage(
                eyeStyle="open",
                verticalOffset=-3,
            ),
            self.makeFaceImage(
                eyeStyle="wink",
                verticalOffset=0,
            ),
        ]

        frameDelays = (0.18, 0.14, 0.14, 0.32)

        with self.lock:
            if self.closed:
                return

            for index, (image, delay) in enumerate(
                zip(frames, frameDelays)
            ):
                imageBuffer = self.epd.getbuffer(image)

                if index == 0:
                    self.epd.displayPartBaseImage(imageBuffer)
                else:
                    self.epd.displayPartial(imageBuffer)

                self.previousImage = image.copy()
                time.sleep(delay)

            # The interface establishes a clean base.
            self.previousImage = None
            self.partialRefreshCount = 0

    def drawShutdownScreen(
        self,
        message="",
    ):
        with self.lock:
            if self.closed:
                return

            image = self.makeFaceImage(
                eyeStyle="sleeping",
                verticalOffset=2,
                message=message,
            )

            # A base refresh leaves a sleepy face visible after
            # the panel is put to sleep or power is removed.
            self.epd.displayPartBaseImage(
                self.epd.getbuffer(image)
            )

            self.previousImage = image.copy()
            self.partialRefreshCount = 0

    def makeFaceImage(
        self,
        eyeStyle,
        verticalOffset=0,
        message="",
    ):
        image = Image.new(
            "1",
            (self.epd.width, self.epd.height),
            255,
        )
        draw = ImageDraw.Draw(image)

        centerX = image.width // 2
        centerY = image.height // 2 + verticalOffset
        eyeY = centerY - 18
        mouthY = centerY + 18
        eyeSpacing = 32
        eyeRadius = 8

        if eyeStyle == "sleeping":
            for eyeX in (centerX - eyeSpacing, centerX + eyeSpacing):
                draw.arc(
                    (eyeX - 10, eyeY - 2, eyeX + 10, eyeY + 10),
                    start=195,
                    end=345,
                    fill=0,
                    width=3,
                )
        else:
            draw.ellipse(
                (
                    centerX - eyeSpacing - eyeRadius,
                    eyeY - eyeRadius,
                    centerX - eyeSpacing + eyeRadius,
                    eyeY + eyeRadius,
                ),
                outline=0,
                width=3,
            )

            if eyeStyle == "wink":
                winkX = centerX + eyeSpacing
                draw.line(
                    (winkX + 8, eyeY - 8, winkX - 4, eyeY),
                    fill=0,
                    width=3,
                )
                draw.line(
                    (winkX - 4, eyeY, winkX + 8, eyeY + 8),
                    fill=0,
                    width=3,
                )
            else:
                draw.ellipse(
                    (
                        centerX + eyeSpacing - eyeRadius,
                        eyeY - eyeRadius,
                        centerX + eyeSpacing + eyeRadius,
                        eyeY + eyeRadius,
                    ),
                    outline=0,
                    width=3,
                )

        draw.arc(
            (centerX - 15, mouthY - 8, centerX + 15, mouthY + 12),
            start=20,
            end=160,
            fill=0,
            width=3,
        )

        if message:
            message = self.ellipsizeText(
                draw=draw,
                text=message,
                font=self.bodyFont,
                maximumWidth=image.width - 12,
            )
            textWidth = self.textWidth(draw, message, self.bodyFont)
            draw.text(
                ((image.width - textWidth) // 2, image.height - 30),
                message,
                font=self.bodyFont,
                fill=0,
            )

        return image

    def clear(self):
        with self.lock:
            if self.closed:
                return

            self.epd.Clear(0xFF)

            self.previousImage = None
            self.partialRefreshCount = 0

    def close(self):
        with self.lock:
            if self.closed:
                return

            try:
                self.epd.sleep()
            finally:
                self.closed = True

    def __enter__(self):
        return self

    def __exit__(
        self,
        exceptionType,
        exceptionValue,
        traceback,
    ):
        self.close()

    # ================================================================
    # Eink Image composition
    # ================================================================
    def makeImage(
        self,
        browser,
        state,
        controller,
    ):
        image = Image.new(
            "1",
            (
                self.epd.width,
                self.epd.height,
            ),
            255,
        )

        draw = ImageDraw.Draw(
            image
        )

        self.drawOuterBorder(
            draw,
            image,
        )

        self.drawHeader(
            draw,
            image,
            state,
        )

        self.drawBrowser(
            draw,
            image,
            browser,
        )

        self.drawFooter(
            draw,
            image,
            state,
            controller,
        )

        return image

    # ================================================================
    # Border
    # ================================================================

    def drawOuterBorder(
        self,
        draw,
        image,
    ):
        draw.rectangle(
            (
                0,
                0,
                image.width - 1,
                image.height - 1,
            ),
            outline=0,
            width=1,
        )

    # ================================================================
    # Functional playback header
    # ================================================================
    def drawHeader(
        self,
        draw,
        image,
        state,
    ):
        title = (
            state.songTitle
            or "Nothing Playing"
        )

        titleWidth = image.width - 10

        title = self.ellipsizeText(
            draw=draw,
            text=title,
            font=self.headerTitleFont,
            maximumWidth=titleWidth,
        )

        draw.text(
            (5, 2),
            title,
            font=self.headerTitleFont,
            fill=0,
        )

        elapsed = state.formattedElapsed()
        duration = state.formattedDuration()

        if state.duration > 0:
            timeText = (
                f"{state.playIcon} "
                f"{elapsed}/{duration}"
            )
        else:
            timeText = (
                f"{state.playIcon} "
                f"{elapsed}"
            )

        draw.text(
            (5, 20),
            timeText,
            font=self.headerInfoFont,
            fill=0,
        )

        draw.line(
            (
                0,
                self.HEADER_BOTTOM,
                image.width - 1,
                self.HEADER_BOTTOM,
            ),
            fill=0,
            width=1,
        )

    # ================================================================
    # Browser
    # ================================================================
    def drawBrowser(
        self,
        draw,
        image,
        browser,
    ):
        items = browser.visibleItems()

        selectedVisibleIndex = (
            browser.selectedVisibleIndex()
        )

        selectedAbsoluteIndex = (
            browser.selectedIndex()
        )

        footerTop = (
            image.height
            - self.FOOTER_HEIGHT
        )

        currentSelectionKey = (
            len(browser.frames),
            browser.currentTitle(),
            selectedAbsoluteIndex,
        )

        self.updateHoverSelection(
            currentSelectionKey
        )

        y = self.MENU_Y

        for visibleIndex, item in enumerate(
            items
        ):
            if (
                y + self.MENU_ROW_SPACING
                > footerTop
            ):
                break

            fullLabel = self.itemLabel(
                item
            )

            isSelected = (
                visibleIndex
                == selectedVisibleIndex
            )

            if isSelected:
                visibleLabel = (
                    self.selectedLabelPage(
                        draw=draw,
                        label=fullLabel,
                        maximumWidth=(
                            image.width
                            - (self.MENU_X * 2)
                        ),
                    )
                )
            else:
                visibleLabel = self.ellipsizeText(
                    draw=draw,
                    text=fullLabel,
                    font=self.bodyFont,
                    maximumWidth=(
                        image.width
                        - (self.MENU_X * 2)
                    ),
                )

            draw.text(
                (
                    self.MENU_X,
                    y,
                ),
                visibleLabel,
                font=self.bodyFont,
                fill=0,
            )

            if isSelected:
                self.drawUnderline(
                    draw=draw,
                    x=self.MENU_X,
                    y=y,
                    text=visibleLabel,
                    font=self.bodyFont,
                    maximumRight=(
                        image.width - 5
                    ),
                )

            y += self.MENU_ROW_SPACING

        pageCount = browser.pageCount()

        if pageCount > 1:
            pageText = (
                f"{browser.pageNumber()}"
                f"/{pageCount}"
            )

            pageBox = draw.textbbox(
                (0, 0),
                pageText,
                font=self.footerFont,
            )

            pageWidth = (
                pageBox[2]
                - pageBox[0]
            )

            draw.text(
                (
                    image.width
                    - pageWidth
                    - 5,
                    footerTop - 17,
                ),
                pageText,
                font=self.footerFont,
                fill=0,
            )

    def updateHoverSelection(
        self,
        selectionKey,
    ):
        if selectionKey == self.hoverSelectionKey:
            return

        self.hoverSelectionKey = selectionKey
        self.hoverStartedAt = time.monotonic()

    def selectedLabelPage(
        self,
        draw,
        label,
        maximumWidth,
    ):
        """
        Show the first fitting text page immediately.

        If the label has multiple pages, wait HOVER_DELAY seconds before
        cycling through them.
        """
        pages = self.splitTextIntoPages(
            draw=draw,
            text=label,
            font=self.bodyFont,
            maximumWidth=maximumWidth,
        )

        if not pages:
            return ""

        if len(pages) == 1:
            return pages[0]

        elapsedHoverTime = (
            time.monotonic()
            - self.hoverStartedAt
        )

        if elapsedHoverTime < self.HOVER_DELAY:
            return pages[0]

        cyclingTime = (
            elapsedHoverTime
            - self.HOVER_DELAY
        )

        pageIndex = (
            int(
                cyclingTime
                // self.HOVER_PAGE_INTERVAL
            )
            % len(pages)
        )

        return pages[pageIndex]

    def splitTextIntoPages(
        self,
        draw,
        text,
        font,
        maximumWidth,
    ):
        """
        Divide text into independent display-width pages.

        Word boundaries are preferred. A single word that is too wide is
        divided by character.
        """
        text = str(text).strip()

        if not text:
            return [""]

        words = text.split()
        pages = []
        currentPage = ""

        for word in words:
            candidate = (
                word
                if not currentPage
                else f"{currentPage} {word}"
            )

            if (
                self.textWidth(
                    draw,
                    candidate,
                    font,
                )
                <= maximumWidth
            ):
                currentPage = candidate
                continue

            if currentPage:
                pages.append(
                    currentPage
                )
                currentPage = ""

            if (
                self.textWidth(
                    draw,
                    word,
                    font,
                )
                <= maximumWidth
            ):
                currentPage = word
                continue

            wordPieces = self.splitLongWord(
                draw=draw,
                word=word,
                font=font,
                maximumWidth=maximumWidth,
            )

            if wordPieces:
                pages.extend(
                    wordPieces[:-1]
                )

                currentPage = (
                    wordPieces[-1]
                )

        if currentPage:
            pages.append(
                currentPage
            )

        return pages or [""]

    def splitLongWord(
        self,
        draw,
        word,
        font,
        maximumWidth,
    ):
        pieces = []
        currentPiece = ""

        for character in word:
            candidate = (
                currentPiece
                + character
            )

            if (
                currentPiece
                and self.textWidth(
                    draw,
                    candidate,
                    font,
                )
                > maximumWidth
            ):
                pieces.append(
                    currentPiece
                )

                currentPiece = character

            else:
                currentPiece = candidate

        if currentPiece:
            pieces.append(
                currentPiece
            )

        return pieces

    # ================================================================
    # Footer
    # ================================================================
    def drawFooter(
        self,
        draw,
        image,
        state,
        controller,
    ):
        footerTop = (
            image.height
            - self.FOOTER_HEIGHT
        )

        footerY = footerTop + 5

        draw.line(
            (
                0,
                footerTop,
                image.width - 1,
                footerTop,
            ),
            fill=0,
            width=1,
        )

        batteryBars = self.normalizedBatteryBars(
            state.batteryLevel
        )

        volumeLevel = self.normalizedVolume(
            state.volume
        )

        batteryText = (
            "["
            + "|" * batteryBars
            + " " * (
                5 - batteryBars
            )
            + "]"
        )

        draw.text(
            (
                self.BATTERY_X,
                footerY,
            ),
            batteryText,
            font=self.footerFont,
            fill=0,
        )

        volumeModeActive = bool(
            controller is not None
            and controller.isVolumeMode()
        )

        volumeLeft = self.SPEAKER_X - 2
        volumeTop = footerTop + 2
        volumeRight = self.BT_X - 3
        volumeBottom = image.height - 3

        if volumeModeActive:
            draw.rectangle(
                (
                    volumeLeft,
                    volumeTop,
                    volumeRight,
                    volumeBottom,
                ),
                fill=0,
            )

        volumeInk = 255 if volumeModeActive else 0

        self.drawSpeaker(
            draw=draw,
            x=self.SPEAKER_X,
            y=footerTop + 5,
            volume=volumeLevel,
            fill=volumeInk,
        )

        draw.text(
            (
                self.SPEAKER_X + 18,
                footerY,
            ),
            str(volumeLevel),
            font=self.footerFont,
            fill=volumeInk,
        )

        self.drawBluetooth(
            draw=draw,
            x=self.BT_X,
            y=footerY,
            enabled=state.bluetoothEnabled,
            searching=state.bluetoothSearching,
            connected=state.bluetoothConnected,
        )

        if state.shuffleEnabled:
            draw.text(
                (
                    self.SHUFFLE_X,
                    footerY,
                ),
                "Shf",
                font=self.footerBoldFont,
                fill=0,
            )

    # ================================================================
    # Footer graphics
    # ================================================================
    def drawSpeaker(
        self,
        draw,
        x,
        y,
        volume,
        fill=0,
    ):
        draw.rectangle(
            (
                x,
                y + 3,
                x + 3,
                y + 9,
            ),
            fill=fill,
        )

        draw.polygon(
            [
                (
                    x + 4,
                    y + 3,
                ),
                (
                    x + 9,
                    y,
                ),
                (
                    x + 9,
                    y + 12,
                ),
                (
                    x + 4,
                    y + 9,
                ),
            ],
            fill=fill,
        )

        if volume > 0:
            draw.arc(
                (
                    x + 7,
                    y + 2,
                    x + 14,
                    y + 10,
                ),
                start=295,
                end=65,
                fill=fill,
                width=1,
            )

        if volume >= 5:
            draw.arc(
                (
                    x + 8,
                    y,
                    x + 17,
                    y + 12,
                ),
                start=295,
                end=65,
                fill=fill,
                width=1,
            )

        if volume == 0:
            draw.line(
                (
                    x + 11,
                    y + 1,
                    x + 17,
                    y + 11,
                ),
                fill=fill,
                width=1,
            )

    def drawBluetooth(
        self,
        draw,
        x,
        y,
        enabled,
        searching,
        connected,
    ):
        if not enabled:
            return

        if not searching and not connected:
            return

        text = "BT"

        textBox = draw.textbbox(
            (
                x,
                y,
            ),
            text,
            font=self.footerBoldFont,
        )

        if searching:
            paddingX = 2
            paddingY = 1

            draw.rectangle(
                (
                    textBox[0] - paddingX,
                    textBox[1] - paddingY,
                    textBox[2] + paddingX,
                    textBox[3] + paddingY,
                ),
                fill=0,
            )

            draw.text(
                (
                    x,
                    y,
                ),
                text,
                font=self.footerBoldFont,
                fill=255,
            )

            return

        draw.text(
            (
                x,
                y,
            ),
            text,
            font=self.footerBoldFont,
            fill=0,
        )

    # ================================================================
    # Text helpers
    # ================================================================
    @staticmethod
    def itemLabel(item):
        if isinstance(item, str):
            return item

        if isinstance(item, dict):
            return str(
                item.get(
                    "name",
                    item.get(
                        "title",
                        "",
                    ),
                )
            )

        return str(item)

    def ellipsizeText(
        self,
        draw,
        text,
        font,
        maximumWidth,
    ):
        text = str(text)

        if (
            self.textWidth(
                draw,
                text,
                font,
            )
            <= maximumWidth
        ):
            return text

        ellipsis = "…"
        shortenedText = text

        while shortenedText:
            candidate = (
                shortenedText
                + ellipsis
            )

            if (
                self.textWidth(
                    draw,
                    candidate,
                    font,
                )
                <= maximumWidth
            ):
                return candidate

            shortenedText = (
                shortenedText[:-1]
            )

        return ellipsis

    @staticmethod
    def textWidth(
        draw,
        text,
        font,
    ):
        box = draw.textbbox(
            (0, 0),
            text,
            font=font,
        )

        return (
            box[2]
            - box[0]
        )

    @staticmethod
    def drawUnderline(
        draw,
        x,
        y,
        text,
        font,
        maximumRight,
    ):
        box = draw.textbbox(
            (x, y),
            text,
            font=font,
        )

        underlineY = box[3]

        draw.line(
            (
                box[0],
                underlineY,
                min(
                    box[2],
                    maximumRight,
                ),
                underlineY,
            ),
            fill=0,
            width=1,
        )

    # ================================================================
    # Normalization
    # ================================================================
    @staticmethod
    def normalizedVolume(
        volumePercent,
    ):
        try:
            volumePercent = int(
                volumePercent
            )
        except (TypeError, ValueError):
            volumePercent = 0

        volumePercent = max(
            0,
            min(
                100,
                volumePercent,
            ),
        )

        if volumePercent == 0:
            return 0

        return min(
            9,
            max(
                1,
                (
                    volumePercent + 5
                ) // 10,
            ),
        )

    @staticmethod
    def normalizedBatteryBars(
        batteryPercent,
    ):
        if batteryPercent is None:
            return 0

        try:
            batteryPercent = int(
                batteryPercent
            )
        except (TypeError, ValueError):
            return 0

        batteryPercent = max(
            0,
            min(
                100,
                batteryPercent,
            ),
        )

        if batteryPercent == 0:
            return 0

        return min(
            5,
            max(
                1,
                (
                    batteryPercent + 10
                ) // 20,
            ),
        )

    # ================================================================
    # Partial-refresh helpers
    # ================================================================
    def displayChangedRegion(
        self,
        image,
        fullImageBuffer,
        changedBounds,
    ):
        """
        Refresh only the changed rectangle when the installed driver
        exposes a windowed-refresh helper. The stock Waveshare V4
        driver exposes only full-frame displayPartial(), so that remains
        the safe fallback while still using the panel's partial waveform.
        """
        windowMethod = getattr(
            self.epd,
            "displayPartialWindow",
            None,
        )

        if windowMethod is None or changedBounds is None:
            self.epd.displayPartial(fullImageBuffer)
            return

        left, top, right, bottom = self.byteAlignedBounds(
            changedBounds,
            image.size,
        )
        croppedImage = image.crop((left, top, right, bottom))
        croppedBuffer = self.epd.getbuffer(croppedImage)

        # Driver forks use a few different argument orders. Support the
        # common variants and fall back without risking a broken screen.
        try:
            windowMethod(
                croppedBuffer,
                left,
                top,
                right - 1,
                bottom - 1,
            )
            return
        except TypeError:
            pass

        try:
            windowMethod(
                left,
                top,
                right - 1,
                bottom - 1,
                croppedBuffer,
            )
            return
        except TypeError:
            self.epd.displayPartial(fullImageBuffer)

    @staticmethod
    def changedBounds(previousImage, image):
        difference = ImageChops.difference(
            previousImage,
            image,
        )
        return difference.getbbox()

    @staticmethod
    def byteAlignedBounds(bounds, imageSize):
        left, top, right, bottom = bounds
        width, height = imageSize

        left = max(0, (left // 8) * 8)
        right = min(width, ((right + 7) // 8) * 8)
        top = max(0, top)
        bottom = min(height, bottom)

        return left, top, right, bottom

    # ================================================================
    # Image comparison
    # ================================================================

    @staticmethod
    def imagesAreEqual(
        firstImage,
        secondImage,
    ):
        if (
            firstImage.size
            != secondImage.size
        ):
            return False

        difference = ImageChops.difference(
            firstImage,
            secondImage,
        )

        return (
            difference.getbbox()
            is None
        )


Display = EInkDisplay