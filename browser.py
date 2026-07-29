class Browser:
    """
    navigation, frame, selection, and pagination state.
    """

    def __init__(
        self,
        library,
        visibleRows=8,
        initialRootKind="playlistsRoot",
    ):
        self.library = library
        self.visibleRows = max(1, visibleRows)

        rootItems = self.makeRootItems()

        self.frames = [
            {
                "title": "Home",
                "items": rootItems,
                "selected": self.findRootIndex(
                    rootItems,
                    initialRootKind,
                ),
            }
        ]

        self.revision = 0

    def makeRootItems(self):
        return [
            {
                "kind": "podcastsRoot",
                "name": "Podcasts",
            },
            {
                "kind": "playlistsRoot",
                "name": "Playlists",
            },
            {
                "kind": "artistsRoot",
                "name": "Artists",
            },
            {
                "kind": "albumsRoot",
                "name": "Albums",
            },
            {
                "kind": "settingsRoot",
                "name": "Settings",
            },
        ]

    def findRootIndex(
        self,
        items,
        requestedKind,
    ):
        for index, item in enumerate(items):
            if item.get("kind") == requestedKind:
                return index

        return 0

    def makePlaylistItems(self):
        return [
            {
                "kind": "allSongsRoot",
                "name": "All Songs",
            }
        ] + self.library.listPlaylists()

    def makeSettingsItems(self):
        return [
            {
                "kind": "setting",
                "name": "Bluetooth",
                "setting": "bluetooth",
            },
            {
                "kind": "setting",
                "name": "Audio Output",
                "setting": "audioOutput",
            },
            {
                "kind": "setting",
                "name": "Display",
                "setting": "display",
            },
            {
                "kind": "setting",
                "name": "Power",
                "setting": "power",
            },
            {
                "kind": "setting",
                "name": "About",
                "setting": "about",
            },
        ]

    def currentFrame(self):
        return self.frames[-1]

    def currentTitle(self):
        return self.currentFrame()["title"]

    def currentItems(self):
        return self.currentFrame()["items"]

    def selectedIndex(self):
        return self.currentFrame()["selected"]

    def currentSelection(self):
        items = self.currentItems()

        if not items:
            return None

        selectedIndex = self.selectedIndex()

        if selectedIndex < 0:
            return None

        if selectedIndex >= len(items):
            return None

        return items[selectedIndex]

    def pageCount(self):
        itemCount = len(self.currentItems())

        if itemCount == 0:
            return 0

        return (
            itemCount + self.visibleRows - 1
        ) // self.visibleRows

    def pageNumber(self):
        if not self.currentItems():
            return 0

        return (
            self.selectedIndex()
            // self.visibleRows
        ) + 1

    def pageStartIndex(self):
        if not self.currentItems():
            return 0

        return (
            self.selectedIndex()
            // self.visibleRows
        ) * self.visibleRows

    def visibleItems(self):
        startIndex = self.pageStartIndex()
        endIndex = startIndex + self.visibleRows

        return self.currentItems()[
            startIndex:endIndex
        ]

    def selectedVisibleIndex(self):
        if not self.currentItems():
            return 0

        return (
            self.selectedIndex()
            - self.pageStartIndex()
        )

    def markChanged(self):
        self.revision += 1

    def setCurrentItems(self, items):
        frame = self.currentFrame()
        frame["items"] = items

        if not items:
            frame["selected"] = 0

        elif frame["selected"] >= len(items):
            frame["selected"] = len(items) - 1

        elif frame["selected"] < 0:
            frame["selected"] = 0

        self.markChanged()

    def moveUp(self):
        items = self.currentItems()

        if not items:
            return False

        frame = self.currentFrame()
        previousSelection = frame["selected"]

        frame["selected"] -= 1

        if frame["selected"] < 0:
            frame["selected"] = len(items) - 1

        changed = (
            frame["selected"]
            != previousSelection
        )

        if changed:
            self.markChanged()

        return changed

    def moveDown(self):
        items = self.currentItems()

        if not items:
            return False

        frame = self.currentFrame()
        previousSelection = frame["selected"]

        frame["selected"] += 1

        if frame["selected"] >= len(items):
            frame["selected"] = 0

        changed = (
            frame["selected"]
            != previousSelection
        )

        if changed:
            self.markChanged()

        return changed

    def pushFrame(
        self,
        title,
        items,
    ):
        self.frames.append(
            {
                "title": title,
                "items": items,
                "selected": 0,
            }
        )

        self.markChanged()

    def back(self):
        if len(self.frames) <= 1:
            return False

        self.frames.pop()
        self.markChanged()

        return True

    def enter(self):
        item = self.currentSelection()

        if item is None:
            return None

        kind = item.get("kind")

        if kind == "podcastsRoot":
            self.pushFrame(
                title="Podcasts",
                items=self.library.browsePodcasts(),
            )
            return None

        if kind == "playlistsRoot":
            self.pushFrame(
                title="Playlists",
                items=self.makePlaylistItems(),
            )
            return None

        if kind == "allSongsRoot":
            self.pushFrame(
                title="All Songs",
                items=self.library.allSongs(),
            )
            return None

        if kind == "artistsRoot":
            self.pushFrame(
                title="Artists",
                items=self.library.listArtists(),
            )
            return None

        if kind == "artist":
            artist = item["artist"]

            self.pushFrame(
                title=artist,
                items=self.library.albumsForArtist(
                    artist
                ),
            )
            return None

        if kind == "albumsRoot":
            self.pushFrame(
                title="Albums",
                items=self.library.listAlbums(),
            )
            return None

        if kind == "album":
            album = item["album"]
            artist = item.get("artist")

            self.pushFrame(
                title=album,
                items=self.library.songsForAlbum(
                    album,
                    artist,
                ),
            )
            return None

        if kind == "settingsRoot":
            self.pushFrame(
                title="Settings",
                items=self.makeSettingsItems(),
            )
            return None

        if kind == "directory":
            self.pushFrame(
                title=item["name"],
                items=self.library.browse(
                    item["path"]
                ),
            )
            return None

        if kind == "playlist":
            self.pushFrame(
                title=item["name"],
                items=self.library.playlistContents(
                    item["name"]
                ),
            )
            return None

        return item