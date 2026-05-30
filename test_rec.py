from data_fusion.rov_telemetry import ROVTelemetryRecorder
import time
import pandas as pd

rec = ROVTelemetryRecorder()
rec.start()
print('In ascolto sulla porta 8500 per 10 secondi...')
time.sleep(10)
rec.stop()

csv_path = '/tmp/test_telemetry.csv'
rec.save_to_csv(csv_path)
print('Salvato. Prime righe:')
print(pd.read_csv(csv_path).head())
