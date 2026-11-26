import json
from typing import Protocol


_SENSOR_KEYS = ("moisture_raw", "mq4_raw")
_MAX_LINES_PER_POLL = 200
MOISTURE_DRY_DIRECTIONS = (
    "Lower readings indicate dry",
    "Higher readings indicate dry",
)
MAX_SENSOR_HISTORY_POINTS = 1800
SIMULATED_SENSOR_SAMPLE = {"moisture_raw": 618, "mq4_raw": 286}


class SerialReader(Protocol):
    @property
    def in_waiting(self) -> int: ...

    def readline(self) -> bytes: ...


def read_sensor_sample_or_demo(read_sample, port):
    try:
        sample, invalid_lines = read_sample(port)
    except (OSError, TimeoutError, ValueError) as exc:
        return SIMULATED_SENSOR_SAMPLE.copy(), 0, True, str(exc)
    return sample, invalid_lines, False, None


def parse_sensor_line(line: str | bytes) -> dict[str, int]:
    if isinstance(line, bytes):
        try:
            line = line.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Sensor data is not valid UTF-8.") from exc

    try:
        payload = json.loads(line)
    except json.JSONDecodeError as exc:
        raise ValueError("Sensor data is not valid JSON.") from exc

    if not isinstance(payload, dict):
        raise ValueError("Sensor data must be a JSON object.")

    sample = {}
    for key in _SENSOR_KEYS:
        value = payload.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 1023:
            raise ValueError(f"{key} must be an integer from 0 to 1023.")
        sample[key] = value

    return sample


def is_moisture_dry(
    moisture_raw: int, threshold: int, dry_direction: str
) -> bool:
    for name, value in (("moisture_raw", moisture_raw), ("threshold", threshold)):
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 1023:
            raise ValueError(f"{name} must be an integer from 0 to 1023.")
    if dry_direction not in MOISTURE_DRY_DIRECTIONS:
        raise ValueError("Choose a supported moisture dry direction.")

    if dry_direction == "Lower readings indicate dry":
        return moisture_raw <= threshold
    return moisture_raw >= threshold


def is_moisture_reading_at_adc_limit(moisture_raw: int) -> bool:
    if (
        isinstance(moisture_raw, bool)
        or not isinstance(moisture_raw, int)
        or not 0 <= moisture_raw <= 1023
    ):
        raise ValueError("moisture_raw must be an integer from 0 to 1023.")
    return moisture_raw in (0, 1023)


def append_sensor_sample(
    history: list[dict[str, int | str]],
    sample: dict[str, int],
    received_at: str,
    max_points: int = MAX_SENSOR_HISTORY_POINTS,
) -> list[dict[str, int | str]]:
    if max_points < 1:
        raise ValueError("max_points must be greater than zero.")
    return [*history, {"received_at": received_at, **sample}][-max_points:]


def read_latest_sample(connection: SerialReader) -> tuple[dict[str, int] | None, int]:
    latest_sample = None
    invalid_lines = 0
    lines_read = 0

    while connection.in_waiting > 0 and lines_read < _MAX_LINES_PER_POLL:
        line = connection.readline()
        lines_read += 1
        if not line:
            continue
        try:
            latest_sample = parse_sensor_line(line)
        except ValueError:
            invalid_lines += 1

    return latest_sample, invalid_lines
