from datetime import date


class DateFormatter:
    """Render a day-first journal date."""

    def render(self, day: date) -> str:
        return day.strftime("%m/%d/%Y")
