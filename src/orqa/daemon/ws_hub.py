from typing import Protocol


class WsConnection(Protocol):
    def send (self , message : dict[str , object]) -> None : ...


class WsHub:
    def __init__(self) -> None:
        self._connections : set[WsConnection] = set()

    def register_connection(self,conn : WsConnection) -> None:
        self._connections.add(conn)
    
    def unregister_connection(self , conn : WsConnection) -> None:
        self._connections.discard(conn)

    @property
    def connection_count(self) -> int:
        """How many connections are live right now."""
        return len(self._connections)

    def broadcast_all(self , message : dict[str , object]) -> None:
        for conn in self._connections:
            conn.send(message)
