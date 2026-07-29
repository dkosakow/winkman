from mpd import MPDClient
from mpd.base import ConnectionError


class MPDConnection:
    """
    Owns the project's single MPDClient connection.

    Other classes receive this object and call MPD methods through it.
    If MPD restarts or drops the connection, commands automatically
    attempt one reconnect.
    """

    def __init__(
        self,
        host="localhost",
        port=6600,
        password=None,
        timeout=10,
    ):
        self.host = host
        self.port = port
        self.password = password
        self.timeout = timeout

        self.client = MPDClient()
        self.client.timeout = timeout
        self.client.idletimeout = None

        self.connected = False

    def connect(self):
        if self.connected:
            return

        self.client.connect(self.host, self.port)

        if self.password:
            self.client.password(self.password)

        self.connected = True

    def disconnect(self):
        if not self.connected:
            return

        try:
            self.client.close()
        except Exception:
            pass

        try:
            self.client.disconnect()
        except Exception:
            pass

        self.connected = False

    def reconnect(self):
        self.disconnect()

        self.client = MPDClient()
        self.client.timeout = self.timeout
        self.client.idletimeout = None

        self.connect()

    def command(self, methodName, *args, **kwargs):
        """
        Run an MPDClient method.

        If the existing MPD connection is stale, reconnect once and
        retry the command.
        """
        method = getattr(self.client, methodName)

        try:
            return method(*args, **kwargs)

        except (
            ConnectionError,
            BrokenPipeError,
            ConnectionResetError,
            OSError,
        ):
            self.reconnect()

            method = getattr(self.client, methodName)
            return method(*args, **kwargs)

    def __getattr__(self, methodName):
        """
        Forward unknown attributes to MPDClient methods.

        This allows:

            mpd.status()
            mpd.lsinfo("")
            mpd.playlistinfo("Favorites")

        while keeping connection recovery in one place.
        """

        def forwardedCommand(*args, **kwargs):
            return self.command(methodName, *args, **kwargs)

        return forwardedCommand