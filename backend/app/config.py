import os


def _default_page_size() -> int:
    value = os.getenv("NETPULSE_DEFAULT_PAGE_SIZE", "20")
    try:
        page_size = int(value)
    except ValueError as exc:
        raise ValueError("NETPULSE_DEFAULT_PAGE_SIZE must be an integer between 1 and 100") from exc
    if not 1 <= page_size <= 100:
        raise ValueError("NETPULSE_DEFAULT_PAGE_SIZE must be between 1 and 100")
    return page_size


DEFAULT_PAGE_SIZE = _default_page_size()
