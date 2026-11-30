from dataclasses import dataclass


@dataclass(frozen=True)
class ServerProfile:
    cpu_cores: int
    ram_gb: int
    storage_gb: int
    min_power_w: float
    max_power_w: float


SERVER_PROFILES = {
    "SMALL": ServerProfile(
        cpu_cores=2,
        ram_gb=8,
        storage_gb=256,
        min_power_w=50,
        max_power_w=150,
    ),
    "MEDIUM": ServerProfile(
        cpu_cores=4,
        ram_gb=16,
        storage_gb=512,
        min_power_w=80,
        max_power_w=250,
    ),
    "LARGE": ServerProfile(
        cpu_cores=8,
        ram_gb=32,
        storage_gb=1024,
        min_power_w=120,
        max_power_w=450,
    ),
}


def get_server_profile(size: str) -> ServerProfile:
    return SERVER_PROFILES[size]
