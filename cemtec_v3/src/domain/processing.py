import numpy as np

def load_from_csv(file_path):
    # Importação local para evitar import circular
    from src.domain.data_models import FrameData
    
    data = np.loadtxt(file_path, delimiter=",")
    
    return FrameData(data=data)

def counts_to_radiance(matrix_counts):
    a, b = 223.14, 4112.52
    return (matrix_counts - b) / a

def radiance_to_counts(matrix_radiance):
    a, b = 223.14, 4112.52
    return (matrix_radiance * a) + b