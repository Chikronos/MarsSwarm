from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    width: int = 20
    height: int = 20
    obstacles: int = 40
    rocky: int = 55
    ice_deposits: int = 8
    mineral_deposits: int = 8
    min_resource: int = 40
    max_resource: int = 100
    max_turns: int = 500
    storm_spawn_probability: float = 0.12
    storm_move_probability: float = 0.65
    storm_min_duration: int = 6
    storm_max_duration: int = 18
    max_storms: int = 4
    base_temperature: float = -63.0
    base_pressure: float = 0.6
    target_ice: int = 300
    target_mineral: int = 300
    sensor_accuracy: float = 0.8
    storm_sensor_accuracy: float = 0.6
    gamma: float = 0.9
    horizon: int = 5
    coordination: bool = True
    dynamic_agents: bool = False

    def __post_init__(self):
        if min(self.width, self.height) < 5:
            raise ValueError('El mapa debe medir al menos 5 x 5')
        counts = (self.obstacles, self.rocky, self.ice_deposits, self.mineral_deposits)
        if min(counts) < 0 or sum(counts) > self.width * self.height - 5:
            raise ValueError('Cantidad de celdas incompatible con el mapa')
        if not 0 < self.min_resource <= self.max_resource:
            raise ValueError('Rango de recursos inválido')
        if not 0 < self.storm_min_duration <= self.storm_max_duration:
            raise ValueError('Duración de tormenta inválida')
        if min(self.target_ice,self.target_mineral)<1:
            raise ValueError("Metas positivas")
        if not 2 <= self.horizon <= 6 or self.gamma >= 1:
            raise ValueError("Horizonte 2–6 y gamma menor a 1")
        if self.max_storms < 0 or self.max_turns < 1:
            raise ValueError('Límites inválidos')
        for p in (self.storm_spawn_probability, self.storm_move_probability,
                  self.sensor_accuracy, self.storm_sensor_accuracy, self.gamma):
            if not 0 <= p <= 1:
                raise ValueError('Probabilidad fuera de rango')
