ANSI_COLORS: dict[str, str] = {
    "black": "\033[30m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[38;2;255;255;0m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "white": "\033[37m",
    "gray": "\033[90m",
    "orange": "\033[38;5;208m",
    "gold": "\033[38;5;220m",
    "purple": "\033[38;5;129m",
    "violet": "\033[38;5;177m",
    "lime": "\033[38;5;46m",
    "brown": "\033[38;5;130m",
    "crimson": "\033[38;5;161m",
    "darkred": "\033[38;5;88m",
    "maroon": "\033[38;5;52m",
}

DEFAULT_COLOR = "\033[30;103m"

BELOW_THRESHOLD = "\033[38;2;255;255;255;48;2;0;255;80m"

ABOVE_THRESHOLD = "\033[97;48;5;201m"

ERROR_BG_RED = "\033[41m"

RESET = "\033[0m"
