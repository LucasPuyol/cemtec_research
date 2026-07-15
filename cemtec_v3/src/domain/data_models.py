import numpy as np

from src.domain.processing import counts_to_radiance, radiance_to_counts

class FrameData:
    def __init__(self, data, unit="COUNTS", width=None, height=None):
        self.data = data  # O dado que está na memória agora
        self.unit = unit
        self.width = width if width else data.shape[1]
        self.height = height if height else data.shape[0]

    def convert_to_radiance(self):
        if self.unit == "COUNTS":
            # Converte o que está na tela agora
            self.data = counts_to_radiance(self.data)
            self.unit = "RADIANCE"
            
            return True
        return False

    def convert_to_counts(self):
        if self.unit == "RADIANCE":
            # Faz a conta inversa sobre o dado atual
            self.data = radiance_to_counts(self.data)
            self.unit = "COUNTS"
            
            return True
        return False

    @property
    def stats(self):
        return {
            "max": np.max(self.data),
            "min": np.min(self.data),
            "avg": np.mean(self.data),
            "count": self.data.size
        }