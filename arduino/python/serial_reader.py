import serial
import mysql.connector
import re

PORT = "COM3"
BAUD_RATE = 9600

arduino = serial.Serial(PORT, BAUD_RATE)

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="company_energy_monitor",
)
cursor = db.cursor(buffered=True)  # buffered helps avoid unread-result issues

insert_energy = """
INSERT INTO energy_production (Monitor_ID, Timestamp, Production_Value)
VALUES (%s, NOW(), %s)
"""

insert_env = """
INSERT INTO environmental_data (Monitor_ID, Timestamp, Light_Intensity, Temperature, Humidity)
VALUES (%s, NOW(), %s, %s, %s)
"""

try:
    while True:
        data = arduino.readline().decode(errors="ignore").strip()
        if not data:
            continue

        print("Received:", data)

        nums = re.findall(r"\d+(?:\.\d+)?", data)
        if len(nums) < 4:
            continue  # skip incomplete lines

        hum, temp, power, light = map(float, nums[:4])

        cursor.execute(insert_energy, (1, power))
        cursor.execute(insert_env, (1, light, temp, hum))
        db.commit()

except KeyboardInterrupt:
    print("Stopping...")
    empty_table_query = "DELETE FROM energy_production, environmental_data WHERE YEAR(Timestamp) > 2025"
    cursor.execute(empty_table_query)
    db.commit()

finally:
    cursor.close()
    db.close()
    arduino.close()
