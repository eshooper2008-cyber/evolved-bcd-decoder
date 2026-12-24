# Waits for the FPGA to send its genome, then prints and checks it.
# Start this BEFORE programming the board. The genome is only sent once.
import serial
from check import show

port = serial.Serial("COM4", 9600)
print("waiting for the board...")
show(int.from_bytes(port.read(33), "little"))
