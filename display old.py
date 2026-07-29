import os


class Display:
    """
    Temporary terminal renderer.
    """

    def draw(
        self,
        browser,
        state,
        controller,
    ):
        self.clearTerminal()

        self.drawHeader(state)
        self.drawDivider()
        self.drawBrowser(browser)
        self.drawDivider()
        self.drawFooter(
            state,
            controller,
        )
        self.drawMessage(controller)
        self.drawControls()

    def clearTerminal(self):
        os.system("clear")

    def drawHeader(self, state):
        title = state.songTitle or "Nothing Playing"
        artist = state.songArtist or ""

        print(f"{state.playIcon} {title}")

        if artist:
            print(f"  {artist}")
        else:
            print()

        if state.duration > 0:
            print(
                f"  {state.formattedElapsed()} / "
                f"{state.formattedDuration()}"
            )

    def drawDivider(self):
        print("-" * 40)

    def drawBrowser(self, browser):
        title = browser.currentTitle()
        items = browser.visibleItems()
        selected = browser.selectedVisibleIndex()

        print(f"[{title}]")
        print()

        if not items:
            print("  Empty")
            self.printBlankRows(
                browser.visibleRows - 1
            )
            print()
            return

        for visibleIndex, item in enumerate(items):
            marker = (
                ">"
                if visibleIndex == selected
                else " "
            )

            icon = self.itemIcon(item)
            name = item.get(
                "name",
                "Unnamed",
            )

            print(f"{marker} {icon} {name}")

        missingRows = (
            browser.visibleRows - len(items)
        )

        self.printBlankRows(missingRows)

        if browser.pageCount() > 1:
            print(
                f"  Page {browser.pageNumber()}/"
                f"{browser.pageCount()}  "
                f"Item {browser.selectedIndex() + 1}/"
                f"{len(browser.currentItems())}"
            )
        else:
            print()

    def itemIcon(self, item):
        kind = item.get("kind")

        icons = {
            "musicRoot": "♫",
            "podcastsRoot": "◉",
            "allSongsRoot": "♪",
            "musicFoldersRoot": "▸",
            "playlistsRoot": "≡",
            "artistsRoot": "♫",
            "albumsRoot": "▣",
            "settingsRoot": "⚙",
            "directory": "▸",
            "playlist": "≡",
            "song": "♪",
            "podcast": "◉",
            "setting": "•",
            "artist": "♫",
            "album": "▣",
        }

        return icons.get(kind, " ")

    def drawFooter(
        self,
        state,
        controller,
    ):
        bluetoothState = (
            "■"
            if state.bluetoothConnected
            else "□"
        )

        shuffleState = (
            "■"
            if state.shuffleEnabled
            else "□"
        )

        volumeLabel = (
            "[VOL]"
            if controller.isVolumeMode()
            else "VOL"
        )

        volumeBar = (
            "XXXXXX"
            if state.volume == 0
            else state.volumeBar()
        )

        print(
            f"BAT {state.batteryBar()} | "
            f"{volumeLabel} {volumeBar} | "
            f"{bluetoothState}ᛒ | "
            f"{shuffleState}⤨"
        )

    def drawMessage(self, controller):
        if controller.message:
            print(f" {controller.message}")

    def drawControls(self):
        print()
        print(
            "w/s rotate   e encoder press   v encoder hold"
        )
        print(
            "b back   p play/pause   f page down"
        )
        print(
            "j back transport   k forward transport"
        )
        print(
            "m mute   r shuffle   x restart podcast"
        )
        print(
            "+/- volume   q quit"
        )

    def printBlankRows(self, count):
        for _ in range(max(0, count)):
            print()