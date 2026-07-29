import json
import os
import time
from pathlib import Path


class Player:
    """
    Owns MPD playback behavior and persistent podcast progress.
    """

    PODCAST_ROOT = "podcasts"

    PODCAST_BACK_SECONDS = 30
    PODCAST_FORWARD_SECONDS = 30
    DEFAULT_UNMUTE_VOLUME = 50
    RESTART_THRESHOLD = 10.0
    PODCAST_SAVE_INTERVAL = 10.0
    PODCAST_COMPLETION_MARGIN = 10.0

    def __init__(
        self,
        mpd,
        podcastStatePath=None,
    ):
        self.mpd = mpd

        if podcastStatePath is None:
            podcastStatePath = (
                Path(__file__).resolve().parent
                / "podcast_state.json"
            )

        self.podcastStatePath = Path(podcastStatePath)
        self.podcastPositions = self.loadPodcastPositions()

        self.lastPodcastSaveTime = 0.0
        self.lastKnownPodcastPath = None

    def status(self):
        try:
            return self.mpd.status()
        except Exception:
            return {}

    def currentSong(self):
        try:
            return self.mpd.currentsong()
        except Exception:
            return {}

    def currentPath(self):
        song = self.currentSong()
        return song.get("file", "")

    def isPodcastPath(self, path):
        cleanedPath = str(path).lstrip("/")
        podcastRoot = self.PODCAST_ROOT.rstrip("/") + "/"

        return (
            cleanedPath == self.PODCAST_ROOT
            or cleanedPath.startswith(podcastRoot)
        )

    def isPodcastPlaying(self):
        return self.isPodcastPath(self.currentPath())

    def playSongs(self, songs, startIndex=0):
        """
        Replace the queue with music and start at the selected track.
        """
        self.savePodcastProgress()

        validSongs = self.extractPaths(
            songs,
            mediaType="music",
        )

        if not validSongs:
            return

        startIndex = self.clamp(
            int(startIndex),
            minimum=0,
            maximum=len(validSongs) - 1,
        )

        self.mpd.clear()

        for path in validSongs:
            self.mpd.add(path)

        self.mpd.play(startIndex)

    def playPodcastEpisodes(
        self,
        episodes,
        startIndex=0,
        resume=True,
    ):
        """
        Replace the queue with podcast episodes, disable shuffle,
        and resume the selected episode at its saved position.
        """
        self.savePodcastProgress()

        validEpisodes = self.extractPaths(
            episodes,
            mediaType="podcast",
        )

        if not validEpisodes:
            return

        startIndex = self.clamp(
            int(startIndex),
            minimum=0,
            maximum=len(validEpisodes) - 1,
        )

        selectedPath = validEpisodes[startIndex]

        self.setShuffle(False)
        self.mpd.clear()

        for path in validEpisodes:
            self.mpd.add(path)

        self.mpd.play(startIndex)

        if resume:
            self.resumePodcast(selectedPath)
        else:
            self.clearPodcastProgress(selectedPath)
            self.seekToBeginning()        
        self.lastKnownPodcastPath = selectedPath
        self.lastPodcastSaveTime = time.monotonic()

    def extractPaths(self, items, mediaType=None):
        paths = []

        for item in items:
            path = item.get("path") or item.get("file")

            if not path:
                continue

            isPodcast = self.isPodcastPath(path)

            if mediaType == "music" and isPodcast:
                continue

            if mediaType == "podcast" and not isPodcast:
                continue

            paths.append(path)

        return paths

    def play(self, path=None):
        if path is None:
            self.mpd.play()
            return

        self.savePodcastProgress()

        self.mpd.clear()
        self.mpd.add(path)

        if self.isPodcastPath(path):
            self.setShuffle(False)

        self.mpd.play(0)

        if self.isPodcastPath(path):
            self.resumePodcast(path)

    def playPlaylist(self, playlistName, startIndex=0):
        self.savePodcastProgress()

        self.mpd.clear()
        self.mpd.load(playlistName)

        queue = self.mpd.playlistinfo()

        if not queue:
            return

        startIndex = self.clamp(
            int(startIndex),
            minimum=0,
            maximum=len(queue) - 1,
        )

        selectedPath = queue[startIndex].get("file", "")

        if self.isPodcastPath(selectedPath):
            self.setShuffle(False)

        self.mpd.play(startIndex)

        if self.isPodcastPath(selectedPath):
            self.resumePodcast(selectedPath)

    def pause(self):
        status = self.status()
        state = status.get("state", "stop")

        if state == "play":
            self.savePodcastProgress()
            self.mpd.pause(1)

        elif state == "pause":
            self.mpd.pause(0)

        else:
            queue = self.mpd.playlistinfo()

            if queue:
                self.mpd.play()

    def stop(self):
        self.savePodcastProgress()
        self.mpd.stop()

    def prepareForShutdown(self):
        """Persist podcast progress and leave MPD paused, not toggled."""
        self.savePodcastProgress(force=True)

        status = self.status()
        if status.get("state") == "play":
            try:
                self.mpd.pause(1)
            except Exception:
                pass

    def next(self):
        """
        Music: next track.
        Podcast: skip forward.
        """
        if self.isPodcastPlaying():
            self.seekRelative(
                self.PODCAST_FORWARD_SECONDS
            )
            return

        try:
            self.mpd.next()
        except Exception:
            pass

    def previous(self):
        """
        Music:
            Restart after ten seconds, otherwise previous track.

        Podcast:
            Skip backward fifteen seconds.
        """
        if self.isPodcastPlaying():
            self.seekRelative(
                -self.PODCAST_BACK_SECONDS
            )
            return

        status = self.status()

        try:
            elapsed = float(
                status.get("elapsed", 0)
            )
        except (TypeError, ValueError):
            elapsed = 0

        try:
            if elapsed > self.RESTART_THRESHOLD:
                self.mpd.seekcur(0)
            else:
                self.mpd.previous()
        except Exception:
            pass

    def setVolume(self, volume):
        volume = self.clamp(
            int(volume),
            minimum=0,
            maximum=100,
        )

        self.mpd.setvol(volume)

    def changeVolume(self, amount):
        status = self.status()

        try:
            currentVolume = int(
                status.get("volume", 0)
            )
        except (TypeError, ValueError):
            currentVolume = 0

        self.setVolume(currentVolume + amount)

    def toggleMute(self):
        """
        Toggle mute.

        Unmuting uses a safe fixed volume rather than restoring a
        potentially very loud previous setting.

        Returns True when the resulting state is muted.
        """
        status = self.status()

        try:
            currentVolume = int(
                status.get("volume", 0)
            )
        except (TypeError, ValueError):
            currentVolume = 0

        if currentVolume <= 0:
            self.setVolume(
                self.DEFAULT_UNMUTE_VOLUME
            )
            return False

        self.setVolume(0)
        return True

    def seekRelative(self, seconds):
        status = self.status()

        songPosition = status.get("song")
        elapsed = status.get("elapsed")
        duration = status.get("duration")

        if songPosition is None or elapsed is None:
            return

        try:
            newPosition = (
                float(elapsed) + float(seconds)
            )
        except (TypeError, ValueError):
            return

        newPosition = max(0.0, newPosition)

        try:
            if duration is not None:
                newPosition = min(
                    newPosition,
                    float(duration),
                )
        except (TypeError, ValueError):
            pass

        try:
            self.mpd.seek(
                songPosition,
                newPosition,
            )
        except Exception:
            return

        if self.isPodcastPlaying():
            self.savePodcastProgress(force=True)

    def queueSong(self, path):
        self.mpd.add(path)

    def clearQueue(self):
        self.savePodcastProgress()
        self.mpd.clear()

    def shuffleEnabled(self):
        status = self.status()
        return status.get("random", "0") == "1"

    def setShuffle(self, enabled):
        self.mpd.random(1 if enabled else 0)

    def toggleShuffle(self):
        if self.isPodcastPlaying():
            self.setShuffle(False)
            return False

        enabled = not self.shuffleEnabled()
        self.setShuffle(enabled)

        return enabled

    def resumePodcast(self, path):
        try:
            savedPosition = float(
                self.podcastPositions.get(path, 0)
            )
        except (TypeError, ValueError):
            savedPosition = 0

        if savedPosition <= 0:
            return

        try:
            self.mpd.seekcur(savedPosition)
        except Exception:
            pass

    def seekToBeginning(self):
        try:
            self.mpd.seekcur(0)
        except Exception:
            pass

    def clearPodcastProgress(self, path):
        """
        Forget the saved position for one podcast episode.
        """
        if path in self.podcastPositions:
            self.podcastPositions.pop(path, None)
            self.writePodcastPositions()

    def updatePodcastProgress(self):
        """
        Save podcast progress while
        actively playing.

        Pausing, stopping, changing media, and shutting down also trigger
        immediate saves elsewhere in Player.
        """
        if not self.isPodcastPlaying():
            return

        status = self.status()

        if status.get("state") != "play":
            return

        now = time.monotonic()

        if (
            now - self.lastPodcastSaveTime
            < self.PODCAST_SAVE_INTERVAL
        ):
            return

        self.savePodcastProgress(force=True)

    def savePodcastProgress(self, force=False):
        song = self.currentSong()
        path = song.get("file", "")

        if not self.isPodcastPath(path):
            return

        status = self.status()
        elapsed = status.get("elapsed")
        duration = status.get("duration")

        try:
            elapsed = max(0.0, float(elapsed))
        except (TypeError, ValueError):
            return

        try:
            duration = float(duration)
        except (TypeError, ValueError):
            duration = None

        # Finishing an episode resets its resume position.
        if (
            duration is not None
            and duration > 0
            and elapsed >= (
                duration
                - self.PODCAST_COMPLETION_MARGIN
            )
        ):
            self.podcastPositions.pop(path, None)
        else:
            self.podcastPositions[path] = round(
                elapsed,
                1,
            )

        self.writePodcastPositions()
        self.lastKnownPodcastPath = path
        self.lastPodcastSaveTime = time.monotonic()

    def loadPodcastPositions(self):
        try:
            with self.podcastStatePath.open(
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)
        except (
            FileNotFoundError,
            json.JSONDecodeError,
            OSError,
        ):
            return {}

        if not isinstance(data, dict):
            return {}

        positions = {}

        for path, position in data.items():
            try:
                positions[str(path)] = float(position)
            except (TypeError, ValueError):
                continue

        return positions

    def writePodcastPositions(self):
        """
        Write atomically so a power interruption is less likely to
        corrupt the state file.
        """
        try:
            self.podcastStatePath.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            temporaryPath = self.podcastStatePath.with_suffix(
                self.podcastStatePath.suffix + ".tmp"
            )

            with temporaryPath.open(
                "w",
                encoding="utf-8",
            ) as file:
                json.dump(
                    self.podcastPositions,
                    file,
                    indent=2,
                    sort_keys=True,
                )

                file.flush()
                os.fsync(file.fileno())

            temporaryPath.replace(
                self.podcastStatePath
            )

        except OSError:
            # Playback should continue even if progress cannot be saved.
            pass

    def clamp(self, value, minimum, maximum):
        return max(
            minimum,
            min(maximum, value),
        )