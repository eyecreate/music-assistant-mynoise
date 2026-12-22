"""Tests of custom slider levels from myNoise links."""

import pytest

from mynoise.catalog import Machine, MachineLayer, parse_levels_link
from mynoise.streaming import resolve_layer_gains

THUNDER = "/noisemachines/thundernoisegenerator.php"


def test_parse_levels_link() -> None:
    """A Save to URL link gives its generator path and one level per two digits."""
    link = (
        "https://mynoise.net/NoiseMachines/thunderNoiseGenerator.php"
        "?l=40353025201510050099&a=1&am=s"
    )
    assert parse_levels_link(link) == (
        THUNDER,
        [0.4, 0.35, 0.3, 0.25, 0.2, 0.15, 0.1, 0.05, 0.0, 0.99],
    )


@pytest.mark.parametrize(
    "link",
    [
        "https://mynoise.net/NoiseMachines/thunderNoiseGenerator.php",
        "https://mynoise.net/NoiseMachines/thunderNoiseGenerator.php?l=403",
        "https://mynoise.net/NoiseMachines/custom.php?l=4035302520&m=THUNDER1~RAIN2",
        "https://mynoise.net/noiseMachines.php?l=4035302520",
        "not a link",
    ],
)
def test_parse_levels_link_rejects(link: str) -> None:
    """A link without a generator page or without whole slider levels is refused."""
    assert parse_levels_link(link) is None


def test_levels_replace_the_default_curve() -> None:
    """Given levels set the gains on the website's scale; missing bands keep their default."""
    machine = Machine(
        machine_id="THUNDER",
        name="Distant Thunder",
        layers=[MachineLayer(url_a="a", url_b="b", default_level=0.5) for _ in range(3)],
    )
    assert resolve_layer_gains(machine) == [1.0, 1.0, 1.0]
    assert resolve_layer_gains(machine, levels=[0.25, 0.0]) == [0.5, 0.0, 1.0]
