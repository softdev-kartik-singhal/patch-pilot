from .duration import elapsed_minutes


def trip_summary(seconds: int) -> str:
    """Format elapsed time with a unit label."""
    minutes = elapsed_minutes(seconds)
    return f"{minutes} minutes"
