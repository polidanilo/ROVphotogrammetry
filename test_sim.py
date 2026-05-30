from data_fusion.rov_telemetry import ROVTelemetrySimulator
import time

sim = ROVTelemetrySimulator()
sim.start()
print('Simulatore avviato, invio pacchetti su localhost:8500...')
time.sleep(30)
sim.stop()
print('Simulazione terminata.')
