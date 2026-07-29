from command import Command


class Controller:
    """
    Translates commands into browser and playback actions.

    Navigation mode:
        Encoder rotation moves through the browser.
    Volume mode:
        Encoder rotation changes volume.
    """

    NAVIGATION_MODE = "navigation"
    VOLUME_MODE = "volume"

    VOLUME_STEP = 5
    PODCAST_SEEK_SECONDS = 30

    def __init__(self, browser, player):
        self.browser = browser
        self.player = player

        self.mode = self.NAVIGATION_MODE
        self.message = ""

    def handle(self, command):
        self.message = ""

        if command == Command.UP:
            if self.isVolumeMode():
                self.player.changeVolume(
                    self.VOLUME_STEP
                )
            else:
                self.browser.moveUp()

            return

        if command == Command.DOWN:
            if self.isVolumeMode():
                self.player.changeVolume(
                    -self.VOLUME_STEP
                )
            else:
                self.browser.moveDown()

            return

        if command == Command.SELECT:
            if self.isVolumeMode():
                self.exitVolumeMode()
            else:
                self.select()

            return

        if command == Command.ENTER_VOLUME_MODE:
            self.enterVolumeMode()
            return

        if command == Command.EXIT_VOLUME_MODE:
            self.exitVolumeMode()
            return

        if command == Command.BACK:
            self.browser.back()
            return

        if command == Command.PAGE_DOWN:
            self.pageDown()
            return

        if command == Command.PLAY_PAUSE:
            self.player.pause()
            return

        if command == Command.RESTART_HIGHLIGHTED_PODCAST:
            self.restartHighlightedPodcast()
            return

        if command == Command.TRANSPORT_BACK:
            self.player.previous()
            return

        if command == Command.TRANSPORT_FORWARD:
            self.player.next()
            return

        if command == Command.REWIND_REPEAT:
            if self.player.isPodcastPlaying():
                self.player.seekRelative(
                    -self.PODCAST_SEEK_SECONDS
                )

            return

        if command == Command.FAST_FORWARD_REPEAT:
            if self.player.isPodcastPlaying():
                self.player.seekRelative(
                    self.PODCAST_SEEK_SECONDS
                )

            return

        if command == Command.VOLUME_UP:
            self.player.changeVolume(
                self.VOLUME_STEP
            )
            return

        if command == Command.VOLUME_DOWN:
            self.player.changeVolume(
                -self.VOLUME_STEP
            )
            return

        if command == Command.TOGGLE_MUTE:
            muted = self.player.toggleMute()
            return

        if command == Command.TOGGLE_SHUFFLE:
            self.player.toggleShuffle()
            if self.player.isPodcastPlaying():
                self.message = (
                    "Shuffle is disabled for podcasts"
                )
            return

    def isVolumeMode(self):
        return self.mode == self.VOLUME_MODE

    #     Long Press Encoder to swap to volume mode. Defined in input.py
    def enterVolumeMode(self):
        self.mode = self.VOLUME_MODE

    def exitVolumeMode(self):
        self.mode = self.NAVIGATION_MODE

    def pageDown(self):
        """
        Advance by approximately one visible page.

        Browser movement remains responsible for end-of-list behavior.
        """
        rows = max(
            1,
            getattr(
                self.browser,
                "visibleRows",
                1,
            ),
        )

        for _ in range(rows):
            self.browser.moveDown()

    def select(self):
        item = self.browser.enter()

        if item is None:
            return

        kind = item.get("kind")

        if kind == "song":
            self.playMusicSelection(item)
            return

        if kind == "podcast":
            self.playPodcastSelection(item)
            return

        if kind == "setting":
            self.handleSetting(item)

    def restartHighlightedPodcast(self):
        """
        Start the highlighted podcast from 0:00.

        Holding Play while another kind of item is selected does
        nothing to the current playback.
        """
        item = self.browser.currentSelection()

        if item is None:
            self.message = "No podcast selected"
            return

        if item.get("kind") != "podcast":
            self.message = (
                "Highlight a podcast episode to restart it"
            )
            return

        self.playPodcastSelection(
            item,
            fromBeginning=True,
        )

        self.message = "Podcast restarted"

    def playMusicSelection(self, selectedSong):
        playlistName = selectedSong.get("playlist")
        playlistIndex = selectedSong.get(
            "playlistIndex"
        )

        if playlistName is not None:
            self.player.playPlaylist(
                playlistName,
                playlistIndex or 0,
            )
            return

        songs = [
            item
            for item in self.browser.currentItems()
            if item.get("kind") == "song"
        ]

        if not songs:
            return

        try:
            startIndex = songs.index(
                selectedSong
            )
        except ValueError:
            startIndex = 0

        self.player.playSongs(
            songs,
            startIndex,
        )

    def playPodcastSelection(
        self,
        selectedEpisode,
        fromBeginning=False,
    ):
        episodes = [
            item
            for item in self.browser.currentItems()
            if item.get("kind") == "podcast"
        ]

        if not episodes:
            return

        try:
            startIndex = episodes.index(
                selectedEpisode
            )
        except ValueError:
            startIndex = 0

        self.player.playPodcastEpisodes(
            episodes,
            startIndex,
            resume=not fromBeginning,
        )

    def handleSetting(self, item):
        setting = item.get(
            "setting",
            "unknown",
        )

        self.message = (
            f"{setting} is not implemented yet"
        )