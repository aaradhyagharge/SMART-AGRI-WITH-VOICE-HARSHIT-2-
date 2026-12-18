
import random

def generate_sensor_reading(previous=None):
    previous = previous or {
        "moisture": 45,
        "temperature": 30,
        "humidity": 55
    }

    rainfall = round(random.uniform(0, 5), 1) if random.random() < 0.08 else 0

    return {
        "moisture": round(max(0, min(100,
            previous["moisture"] + random.uniform(-2, 2)
            + rainfall * 0.5)), 1),

        "temperature": round(max(10, min(50,
            previous["temperature"] + random.uniform(-1.5, 1.5))), 1),

        "humidity": round(max(10, min(100,
            previous["humidity"] + random.uniform(-3, 3))), 1),

        "rainfall": rainfall
    }
