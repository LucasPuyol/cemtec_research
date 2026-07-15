import pandas as pd
import numpy as np
from models.data_models import ThermalFrame

class FileService:
    @staticmethod
    def load_thermal_csv(filepath: str) -> ThermalFrame:
        # Usando pandas para performance, similar ao seu V2
        df = pd.read_csv(filepath, header=None)
        matrix = df.to_numpy()
        
        return ThermalFrame(
            data=matrix,
            max_temp=float(np.max(matrix)),
            min_temp=float(np.min(matrix)),
            avg_temp=float(np.mean(matrix))
        )