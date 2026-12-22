"""Scheduled myNoise layers play both takes, the B take half a period after A."""

from __future__ import annotations

from mynoise.catalog import Machine, MachineLayer
from mynoise.streaming import build_ffmpeg_args, schedule_period


def test_schedule_period_matches_the_website() -> None:
    """The period is the average take length, rounded to 1/8 s, times the stretch."""
    assert schedule_period(39.0, 39.0, 1) == 39.0
    assert schedule_period(30.06, 29.94, 2) == 60.0


def test_scheduled_layer_mixes_both_takes_half_a_period_apart() -> None:
    """A layer with a period gets both takes as inputs and delays the B take."""
    machine = Machine(
        machine_id="NOTWHITE",
        name="Brownish White",
        layers=[
            MachineLayer(url_a="staged/a.flac", url_b="staged/b.flac", stretch=1, period=39.0),
            MachineLayer(url_a="staged/seamless.mp3", url_b="staged/seamless-b.mp3"),
        ],
    )
    args = build_ffmpeg_args(machine, [1.0, 1.0])
    inputs = [args[i + 1] for i, arg in enumerate(args) if arg == "-i"]
    assert inputs == ["staged/a.flac", "staged/b.flac", "staged/seamless.mp3"]
    graph = args[args.index("-filter_complex") + 1]
    assert "[1:a]volume=1.000,adelay=19500:all=1[b0]" in graph
    assert "amix=inputs=3" in graph
