"""Versioned SI inputs and preflight bounds for the planar coupon."""
from dataclasses import dataclass
import json
from math import isfinite
import re


@dataclass(frozen=True)
class Geometry:
    length: float
    span: float
    gap: float
    base: float
    cover: float

    def boxes(self):
        """SI bounds ordered x, y, z. The computational interface is y=0."""
        return {
            "solid": ((0, -self.base, 0), (self.length, 0, self.span)),
            "fluid": ((0, 0, 0), (self.length, self.gap, self.span)),
            "cover": ((0, self.gap, 0), (self.length, self.gap + self.cover, self.span)),
        }


@dataclass(frozen=True)
class Medium:
    fluid_density: float
    fluid_viscosity: float
    fluid_cp: float
    fluid_k: float
    solid_k: float


@dataclass(frozen=True)
class Boundary:
    bulk_velocity: float
    inlet_temperature: float
    slab_hot_temperature: float
    heater_flux: float


@dataclass(frozen=True)
class Case:
    case_id: str
    geometry: Geometry
    medium: Medium
    boundary: Boundary
    coarse: tuple[int, int, int]
    multipliers: tuple[int, ...]

    def cells(self, multiplier):
        return tuple(count * multiplier for count in self.coarse)


def read_positive(cls, section):
    if not isinstance(section, dict) or set(section) != set(cls.__annotations__):
        raise ValueError(f"Invalid {cls.__name__} keys")
    if any(type(value) not in (int, float) or not isfinite(value) or value <= 0
           for value in section.values()):
        raise ValueError(f"{cls.__name__} values must be finite and positive")
    return cls(**section)


def load(path):
    return parse(path.read_bytes())


def parse(content):
    data = json.loads(content)
    keys = {"schema", "case_id", "geometry_m", "medium_si", "boundary_si",
            "coarse_cells_x_fluid_solid", "refinement_multipliers"}
    if not isinstance(data, dict) or set(data) != keys or type(data["schema"]) is not int or data["schema"] != 1:
        raise ValueError("Expected exactly the schema 1 keys")
    case_id = data["case_id"]
    if not isinstance(case_id, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,36}", case_id):
        raise ValueError("Invalid case ID")
    geometry = read_positive(Geometry, data["geometry_m"])
    medium = read_positive(Medium, data["medium_si"])
    boundary = read_positive(Boundary, data["boundary_si"])
    counts = data["coarse_cells_x_fluid_solid"]
    ratios = data["refinement_multipliers"]
    if (not isinstance(counts, list) or len(counts) != 3
            or any(type(n) is not int or not 4 <= n <= 250 for n in counts)):
        raise ValueError("Expected three coarse cell counts in [4, 250]")
    if ratios != [1, 2, 4] or any(type(n) is not int for n in ratios):
        raise ValueError("Expected refinement multipliers [1, 2, 4]")
    if 16 * counts[0] * sum(counts[1:]) > 500_000:
        raise ValueError("Finest mesh exceeds 500,000 cells")
    if any(not 1e-4 <= size <= limit for size, limit in zip(vars(geometry).values(), (.065, .03, .025, .012, .008))):
        raise ValueError("Coupon dimensions exceed the supported 1:1 drawing envelope")
    if boundary.slab_hot_temperature <= boundary.inlet_temperature:
        raise ValueError("Slab hot face must be hotter than its cold face")
    pe = (1.5 * boundary.bulk_velocity * medium.fluid_density * medium.fluid_cp
          * geometry.length / (counts[0] * medium.fluid_k))
    reynolds = 2 * geometry.gap * medium.fluid_density * boundary.bulk_velocity / medium.fluid_viscosity
    if pe > 2 or reynolds > 1000:
        raise ValueError("Coupon requires coarse streamwise cell Pe ≤ 2 and Re ≤ 1000")
    return Case(case_id, geometry, medium, boundary, tuple(counts), tuple(ratios))
