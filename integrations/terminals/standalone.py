from uuid import uuid4


def create_session_id() -> str:
    """Generate a terminal-independent session identifier."""

    return f"standalone-{uuid4().hex}"