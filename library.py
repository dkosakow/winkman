class Library:
    """
    Provides MPD-backed browsing data to Browser.

    Music and podcasts share MPD for playback, but are presented as
    separate media libraries.
    """

    MUSIC_ROOT = "music"
    PODCAST_ROOT = "podcasts"

    def __init__(self, mpd):
        self.mpd = mpd

    def browseMusic(self):
        return self.browse(self.MUSIC_ROOT)

    def browsePodcasts(self):
        return self.browse(self.PODCAST_ROOT)

    def browse(self, path=""):
        try:
            entries = self.mpd.lsinfo(path)
        except Exception:
            return []

        items = []

        for entry in entries:
            if "directory" in entry:
                items.append(self.makeDirectoryItem(entry))

            elif "file" in entry:
                items.append(self.makePlayableItem(entry))

        return self.sortBrowseItems(items)

    def musicEntries(self):
        """
        Return every music file beneath the music root.

        Podcasts are excluded because they live beneath the separate
        podcasts root.
        """
        try:
            entries = self.mpd.listallinfo(self.MUSIC_ROOT)
        except Exception:
            return []

        return [
            entry
            for entry in entries
            if "file" in entry
        ]

    def allSongs(self):
        items = [
            self.makeSongItem(entry)
            for entry in self.musicEntries()
        ]

        return self.sortSongs(items)

    def listArtists(self):
        """
        Return one browser item for each artist represented in music.
        """
        artists = {}

        for entry in self.musicEntries():
            artist = self.artistName(entry)
            key = artist.casefold()

            if key not in artists:
                artists[key] = {
                    "kind": "artist",
                    "name": artist,
                    "artist": artist,
                }

        return sorted(
            artists.values(),
            key=lambda item: item["name"].casefold(),
        )

    def albumsForArtist(self, artist):
        """
        Return albums containing songs by the selected artist.
        """
        albums = {}

        for entry in self.musicEntries():
            if self.artistName(entry).casefold() != artist.casefold():
                continue

            album = self.albumName(entry)
            key = album.casefold()

            if key not in albums:
                albums[key] = {
                    "kind": "album",
                    "name": album,
                    "album": album,
                    "artist": artist,
                }

        return sorted(
            albums.values(),
            key=lambda item: item["name"].casefold(),
        )

    def listAlbums(self):
        """
        Return albums across the complete music library.

        Artist is included in the key so identically named albums from
        different artists remain separate.
        """
        albums = {}

        for entry in self.musicEntries():
            artist = self.artistName(entry)
            album = self.albumName(entry)

            key = (
                artist.casefold(),
                album.casefold(),
            )

            if key in albums:
                continue

            displayName = album

            if artist != "Unknown Artist":
                displayName = f"{album} — {artist}"

            albums[key] = {
                "kind": "album",
                "name": displayName,
                "album": album,
                "artist": artist,
            }

        return sorted(
            albums.values(),
            key=lambda item: (
                item["album"].casefold(),
                item["artist"].casefold(),
            ),
        )

    def songsForAlbum(self, album, artist=None):
        """
        Return songs from an album, optionally restricted to an artist.
        """
        songs = []

        for entry in self.musicEntries():
            if self.albumName(entry).casefold() != album.casefold():
                continue

            if (
                artist is not None
                and self.artistName(entry).casefold()
                != artist.casefold()
            ):
                continue

            songs.append(self.makeSongItem(entry))

        return self.sortSongs(songs)

    def listPlaylists(self):
        try:
            playlists = self.mpd.listplaylists()
        except Exception:
            return []

        items = []

        for playlist in playlists:
            name = playlist.get("playlist")

            if not name:
                continue

            item = dict(playlist)
            item["kind"] = "playlist"
            item["name"] = name
            item["path"] = name

            items.append(item)

        return sorted(
            items,
            key=lambda item: item["name"].casefold(),
        )

    def playlistContents(self, playlistName):
        try:
            entries = self.mpd.listplaylistinfo(playlistName)
        except Exception:
            return []

        items = []

        for index, entry in enumerate(entries):
            if "file" not in entry:
                continue

            item = self.makePlayableItem(entry)
            item["playlist"] = playlistName
            item["playlistIndex"] = index
            items.append(item)

        return items

    def makeDirectoryItem(self, entry):
        item = dict(entry)
        path = entry["directory"]

        item["kind"] = "directory"
        item["path"] = path
        item["name"] = self.pathName(path)

        return item

    def makePlayableItem(self, entry):
        path = entry.get("file", "")

        if self.isPodcastPath(path):
            return self.makePodcastItem(entry)

        return self.makeSongItem(entry)

    def makeSongItem(self, entry):
        item = dict(entry)
        path = entry["file"]

        item["kind"] = "song"
        item["mediaType"] = "music"
        item["path"] = path
        item["name"] = self.songName(entry)

        return item

    def makePodcastItem(self, entry):
        item = dict(entry)
        path = entry["file"]

        item["kind"] = "podcast"
        item["mediaType"] = "podcast"
        item["path"] = path
        item["name"] = self.podcastName(entry)

        return item

    def isPodcastPath(self, path):
        cleanedPath = str(path).lstrip("/")
        podcastRoot = self.PODCAST_ROOT.rstrip("/") + "/"

        return (
            cleanedPath == self.PODCAST_ROOT
            or cleanedPath.startswith(podcastRoot)
        )

    def artistName(self, entry):
        return (
            entry.get("albumartist")
            or entry.get("artist")
            or "Unknown Artist"
        )

    def albumName(self, entry):
        return entry.get("album") or "Unknown Album"

    def songName(self, song):
        title = song.get("title")

        if title:
            return title

        return (
            self.filenameWithoutExtension(
                song.get("file", "")
            )
            or "Unknown Track"
        )

    def podcastName(self, episode):
        title = episode.get("title")

        if title:
            return title

        return (
            self.filenameWithoutExtension(
                episode.get("file", "")
            )
            or "Unknown Episode"
        )

    def filenameWithoutExtension(self, path):
        filename = self.pathName(path)

        if "." in filename:
            filename = filename.rsplit(".", 1)[0]

        return filename

    def pathName(self, path):
        cleanedPath = str(path).rstrip("/")

        if not cleanedPath:
            return "/"

        return cleanedPath.rsplit("/", 1)[-1]

    def sortBrowseItems(self, items):
        def sortKey(item):
            kindOrder = (
                0
                if item.get("kind") == "directory"
                else 1
            )

            return (
                kindOrder,
                item.get("name", "").casefold(),
            )

        return sorted(items, key=sortKey)

    def sortSongs(self, items):
        def numericValue(value):
            if value is None:
                return 0

            try:
                return int(str(value).split("/", 1)[0])
            except (TypeError, ValueError):
                return 0

        def sortKey(item):
            return (
                self.artistName(item).casefold(),
                self.albumName(item).casefold(),
                numericValue(item.get("disc")),
                numericValue(item.get("track")),
                item.get(
                    "title",
                    item.get("name", ""),
                ).casefold(),
                item.get("file", "").casefold(),
            )

        return sorted(items, key=sortKey)