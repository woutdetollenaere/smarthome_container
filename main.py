import json
import threading
import os
from fastapi import FastAPI, HTTPException
import uvicorn
from paho.mqtt import client as mqtt_client
from fastapi.staticfiles import StaticFiles
from starlette.responses import FileResponse
import ssl

app = FastAPI()

# Globale variabele voor de laatste afstandsdata
latest_distance = None
latest_water_level = 0.0  # Variabele voor het berekende waterniveau

# Kalibratiewaarde: de afstand in cm wanneer de emmer leeg is (dit is 0 cm water)
empty_level = 90.0
# Maximale diepte van de emmer, ingesteld op 22 cm
max_depth = 22.0

# MQTT-instellingen via environment variables of defaults
MQTT_BROKER = os.environ.get("MQTT_BROKER", "35.237.126.122")
MQTT_PORT = int(os.environ.get("MQTT_PORT", 8883))
MQTT_TOPIC = os.environ.get("MQTT_TOPIC", "afstand/meting")
MQTT_CLIENT_ID = os.environ.get("MQTT_CLIENT_ID", "fastapi_mqtt_client")
MQTT_USERNAME = os.environ.get("MQTT_USERNAME", "esp32")
MQTT_PASSWORD = os.environ.get("MQTT_PASSWORD", "woutdt")

# Het pad naar het CA-certificaat in de Docker container
# Dit pad is relatief aan de werkdirectory (/app) in de container.
CA_CERT_PATH = os.environ.get("CA_CERT_PATH", "app/mosquitto.crt")


def on_connect(client, userdata, flags, rc, properties=None):
    """
    Callback functie die wordt aangeroepen bij een succesvolle connectie.
    """
    if rc == 0:
        print("MQTT: Verbonden met broker")
        client.subscribe(MQTT_TOPIC)
    else:
        print("MQTT: Verbinding mislukt, return code", rc)


def on_message(client, userdata, msg):
    """
    Callback functie die wordt aangeroepen wanneer een bericht binnenkomt.
    """
    global latest_distance, latest_water_level
    try:
        payload = msg.payload.decode()
        data = json.loads(payload)

        distance = data.get("distance")
        if distance is not None:
            latest_distance = distance

            # Bereken de waterhoogte direct in de backend
            water_level_calc = empty_level - latest_distance
            if water_level_calc < 0:
                latest_water_level = 0.0
            elif water_level_calc > max_depth:
                latest_water_level = max_depth
            else:
                latest_water_level = water_level_calc

            print(f"Ontvangen afstandsmeting: {latest_distance} cm. Berekend waterniveau: {latest_water_level:.2f} cm")
        else:
            print("Fout: 'distance' niet gevonden in de JSON-payload.")

    except json.JSONDecodeError:
        print("Fout: Ontvangen bericht is geen geldige JSON.")
    except Exception as e:
        print("Fout bij verwerken bericht:", e)


def mqtt_loop():
    """
    De main loop voor de MQTT-client in een aparte thread.
    """
    # Gebruik de nieuwste callback API versie
    client = mqtt_client.Client(mqtt_client.CallbackAPIVersion.VERSION2, client_id=MQTT_CLIENT_ID)
    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

    # Gebruik de TLS-set van je werkende code
    try:
        if os.path.exists(CA_CERT_PATH):
            client.tls_set(ca_certs=CA_CERT_PATH)
            client.tls_insecure_set(True)  # Dit is nodig voor self-signed certs met ca_certs
            print("TLS context succesvol ingesteld met CA-certificaat.")
        else:
            print(f"CA-certificaat niet gevonden op {CA_CERT_PATH}. Schakel TLS verificatie uit.")
            client.tls_set(cert_reqs=ssl.CERT_NONE)
            client.tls_insecure_set(True)
    except Exception as e:
        print("Fout bij instellen TLS:", e)

    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    except Exception as e:
        print(f"MQTT Verbinding fout: {e}")
        return

    client.loop_forever()


# Start de MQTT-client in een achtergrondthread
mqtt_thread = threading.Thread(target=mqtt_loop, daemon=True)
mqtt_thread.start()


@app.get("/distance")
def get_distance():
    """
    Retourneert de laatst ontvangen afstandsdata en berekende waterhoogte.
    """
    if latest_distance is not None:
        return {"distance": latest_distance, "waterLevel": latest_water_level}
    raise HTTPException(status_code=404, detail="Geen afstandsdata beschikbaar")


@app.get("/waterlevel")
def get_waterlevel():
    if latest_water_level is not None:
        return {"waterLevel": latest_water_level}
    raise HTTPException(status_code=404, detail="Geen waterhoogte beschikbaar")


# Mount de static map op /static
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def read_index():
    return FileResponse("static/index.html")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
