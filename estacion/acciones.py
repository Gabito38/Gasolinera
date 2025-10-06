import sqlite3
from datetime import datetime, timedelta
import cv2
import os

def conectar_db():
    conn = sqlite3.connect('dbestacion.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vehiculos(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            placa TEXT NOT NULL UNIQUE,
            foto BLOB NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cargas(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha_hora DATETIME NOT NULL,
            vehiculo_id INTEGER,
            FOREIGN KEY (vehiculo_id) REFERENCES vehiculos(id)
        )
    ''')
    conn.commit()
    return conn, cursor

def cerrar_db(conn):
    conn.close()

def capturar_foto(placa, carpeta="fotos"):
    if not os.path.exists(carpeta):
        os.makedirs(carpeta)  # crea la carpeta si no existe

    nombre_archivo = os.path.join(carpeta, f"{placa.upper()}.jpg")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ No se pudo acceder a la cámara.")
        return None
    ret, frame = cap.read()
    cap.release()
    if ret:
        cv2.imwrite(nombre_archivo, frame)
        print("📸 Foto capturada.")
        return nombre_archivo
    else:
        print("❌ No se pudo capturar la imagen.")
        return None

def guardar_vehiculo(placa, ruta_imagen, conn):
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM vehiculos WHERE placa = ?", (placa,))
    if cursor.fetchone() is None:
        with open(ruta_imagen, 'rb') as file:
            blob = file.read()
        cursor.execute("INSERT INTO vehiculos (placa, foto) VALUES (?, ?)", (placa, blob))
        conn.commit()
        print(f"✅ Vehículo {placa} registrado.")
    else:
        print(f"ℹ️ Vehículo {placa} ya está registrado.")

def registrar_carga(placa, conn, horas_minimas_entre_cargas=6):
    cursor = conn.cursor()

    # Obtener id del vehículo
    cursor.execute("SELECT id FROM vehiculos WHERE placa = ?", (placa,))
    resultado = cursor.fetchone()
    if resultado is None:
        print(f"🚫 Vehículo con placa {placa} no registrado.")
        return
    vehiculo_id = resultado[0]

    ahora = datetime.now()

    # Obtener la última fecha y hora de carga
    cursor.execute("SELECT MAX(fecha_hora) FROM cargas WHERE vehiculo_id = ?", (vehiculo_id,))
    resultado = cursor.fetchone()
    ultima_fecha_hora = resultado[0]

    if ultima_fecha_hora:
        fecha_ultima_carga = datetime.strptime(ultima_fecha_hora, "%Y-%m-%d %H:%M:%S")
        diferencia = ahora - fecha_ultima_carga

        if diferencia < timedelta(hours=horas_minimas_entre_cargas):
            tiempo_restante = timedelta(hours=horas_minimas_entre_cargas) - diferencia
            print(f"🚫 El vehículo con placa {placa} no puede cargar todavía. Falta(n) {tiempo_restante} para la próxima carga.")
            return

    # Registrar nueva carga
    cursor.execute("INSERT INTO cargas (fecha_hora, vehiculo_id) VALUES (?, ?)", (ahora.strftime("%Y-%m-%d %H:%M:%S"), vehiculo_id))
    conn.commit()
    print(f"✅ Carga registrada para el vehículo con placa {placa} en {ahora}.")

if __name__ == "__main__":
    conn, cursor = conectar_db()
    # Ejemplo para probar:
    placa = input("Ingrese la placa del vehículo: ").strip().upper()
    ruta = capturar_foto(placa)
    if ruta:
         guardar_vehiculo(placa, ruta, conn)
    registrar_carga(placa, conn)
    cerrar_db(conn)
 