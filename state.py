class State:
    """
    Snapshot of information needed by the display.

    Player information is refreshed by update(player).

    Battery and Bluetooth information may later be refreshed by their
    own hardware/service adapters.
    """

    PODCAST_ROOT = "podcasts"

    def __init__(self):
        self.songTitle = "Nothing Playing"
        self.songArtist = ""
        self.songAlbum = ""

        self.mediaType = None

        self.shuffleEnabled = False
        self.playState = "stop"
        self.playIcon = "■"

        self.elapsed = 0.0
        self.duration = 0.0

        # MPD percentage from 0 through 100.
        self.volume = 0

        # Battery percentage from 0 through 100.
        # None means the battery monitor has not supplied a value.
        self.batteryLevel = None

        # Bluetooth display states:
        #
        # disabled:
        #     enabled = False
        #
        # enabled but idle/disconnected:
        #     enabled = True
        #     connected = False
        #     searching = False
        #
        # searching:
        #     enabled = True
        #     searching = True
        #
        # connected:
        #     enabled = True
        #     connected = True
        #     searching = False
        self.bluetoothEnabled = False
        self.bluetoothConnected = False
        self.bluetoothSearching = False

        self.audioOutput = "Headphones"

        # Incremented whenever State.update() is called.
        self.revision = 0

    # ================================================================
    # Main player update
    # ================================================================

    def update(self, player):
        song = player.currentSong()
        status = player.status()

        self.updateSong(song)
        self.updatePlayback(status)

        self.revision += 1

    # ================================================================
    # Song metadata
    # ================================================================

    def updateSong(self, song):
        if not song:
            self.songTitle = "Nothing Playing"
            self.songArtist = ""
            self.songAlbum = ""
            self.mediaType = None
            return

        filePath = song.get("file", "")

        fallbackName = filePath.rsplit("/", 1)[-1]
        fallbackName = fallbackName.rsplit(".", 1)[0]

        self.songTitle = (
            song.get("title")
            or fallbackName
            or "Unknown"
        )

        self.songArtist = song.get(
            "artist",
            "",
        )

        self.songAlbum = song.get(
            "album",
            "",
        )

        if self.isPodcastPath(filePath):
            self.mediaType = "podcast"

            if not self.songArtist:
                self.songArtist = self.podcastShowName(
                    filePath
                )
        else:
            self.mediaType = "music"

    # ================================================================
    # Playback
    # ================================================================

    def updatePlayback(self, status):
        self.playState = status.get(
            "state",
            "stop",
        )

        self.shuffleEnabled = (
            status.get("random", "0") == "1"
        )

        if self.playState == "play":
            self.playIcon = "▶"

        elif self.playState == "pause":
            self.playIcon = "Ⅱ"

        else:
            self.playIcon = "■"

        try:
            self.volume = int(
                status.get(
                    "volume",
                    0,
                )
            )
        except (TypeError, ValueError):
            self.volume = 0

        self.volume = max(
            0,
            min(100, self.volume),
        )

        try:
            self.elapsed = float(
                status.get(
                    "elapsed",
                    0,
                )
            )
        except (TypeError, ValueError):
            self.elapsed = 0.0

        try:
            self.duration = float(
                status.get(
                    "duration",
                    0,
                )
            )
        except (TypeError, ValueError):
            self.duration = 0.0

    # ================================================================
    # Battery and Bluetooth setters
    # ================================================================

    def setBatteryLevel(self, percentage):
        if percentage is None:
            self.batteryLevel = None
            self.revision += 1
            return

        try:
            percentage = int(percentage)
        except (TypeError, ValueError):
            return

        self.batteryLevel = max(
            0,
            min(100, percentage),
        )

        self.revision += 1

    def setBluetoothState(
        self,
        *,
        enabled,
        connected=False,
        searching=False,
    ):
        self.bluetoothEnabled = bool(enabled)
        self.bluetoothConnected = bool(
            connected
        )
        self.bluetoothSearching = bool(
            searching
        )

        # Connected is the normal clean state. Searching takes visual
        # precedence only while a search is actively occurring.
        if not self.bluetoothEnabled:
            self.bluetoothConnected = False
            self.bluetoothSearching = False

        elif self.bluetoothConnected:
            self.bluetoothSearching = False

        self.revision += 1

    # ================================================================
    # Podcast helpers
    # ================================================================

    def isPodcastPath(self, path):
        cleanedPath = str(path).lstrip("/")
        podcastRoot = self.PODCAST_ROOT + "/"

        return (
            cleanedPath == self.PODCAST_ROOT
            or cleanedPath.startswith(
                podcastRoot
            )
        )

    def podcastShowName(self, path):
        parts = str(path).split("/")

        if len(parts) >= 3:
            return parts[-2]

        return "Podcast"

    # ================================================================
    # Time formatting
    # ================================================================

    def formattedElapsed(self):
        return self.formatTime(
            self.elapsed
        )

    def formattedDuration(self):
        return self.formatTime(
            self.duration
        )

    def formatTime(self, seconds):
        try:
            totalSeconds = max(
                0,
                int(seconds),
            )
        except (TypeError, ValueError):
            totalSeconds = 0

        hours, remaining = divmod(
            totalSeconds,
            3600,
        )

        minutes, seconds = divmod(
            remaining,
            60,
        )

        if hours:
            return (
                f"{hours}:"
                f"{minutes:02d}:"
                f"{seconds:02d}"
            )

        return f"{minutes}:{seconds:02d}"

    # ================================================================
    # Bars retained for other possible screens
    # ================================================================

    def makeBar(
        self,
        value,
        segments=10,
    ):
        if segments <= 0:
            return ""

        value = max(
            0,
            min(100, value),
        )

        filled = round(
            (value / 100)
            * segments
        )

        return (
            "■" * filled
            + "□" * (
                segments - filled
            )
        )

    def volumeBar(self, segments=6):
        return self.makeBar(
            self.volume,
            segments,
        )

    def batteryBar(self, segments=6):
        if self.batteryLevel is None:
            return "□" * segments

        return self.makeBar(
            self.batteryLevel,
            segments,
        )