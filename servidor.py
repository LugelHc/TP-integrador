import socket
import threading as th
import datetime
import requests
import mysql.connector

DISCONNECT_MSG = "/DISCONNECT"
NOWMSG = "/NOW"
REPOS = "/REPOS"
FOLLOWERS = "/FOLLOWERS"

HOST = "127.0.0.1"
PORT = 12345


def conectar_mysql():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="8502",
        database="mibase"
    )

def crear_tablas():
    db = conectar_mysql()
    cur = db.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS repositorios (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nombre VARCHAR(255),
            url VARCHAR(255),
            owner VARCHAR(100)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS followers (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(255),
            url VARCHAR(255),
            owner VARCHAR(100)
        )
    """)

    db.commit()
    cur.close()
    db.close()

def guardar_repos(owner, repos):
    db = conectar_mysql()
    cur = db.cursor()

    for r in repos:
        cur.execute("""
            INSERT INTO repositorios (nombre, url, owner)
            VALUES (%s, %s, %s)
        """, (r["name"], r["html_url"], owner))

    db.commit()
    cur.close()
    db.close()

def guardar_followers(owner, followers):
    db = conectar_mysql()
    cur = db.cursor()

    for f in followers:
        cur.execute("""
            INSERT INTO followers (username, url, owner)
            VALUES (%s, %s, %s)
        """, (f["login"], f["html_url"], owner))

    db.commit()
    cur.close()
    db.close()

def obtener_repos_bd(owner):
    db = conectar_mysql()
    cur = db.cursor()

    cur.execute("SELECT nombre FROM repositorios WHERE owner=%s", (owner,))
    datos = cur.fetchall()

    cur.close()
    db.close()

    if datos:
        return owner, [d[0] for d in datos]
    else:
        return "F"

def obtener_followers_bd(owner):
    db = conectar_mysql()
    cur = db.cursor()

    cur.execute("SELECT username FROM followers WHERE owner=%s", (owner,))
    datos = cur.fetchall()

    cur.close()
    db.close()

    return [d[0] for d in datos]



def obtener_datos_api(url):
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()
    else:
        print("Error API:", response.status_code)
        return None

def obtener_repositorios(username):
    return obtener_datos_api(f"https://api.github.com/users/{username}/repos")

def obtener_followers(username):
    return obtener_datos_api(f"https://api.github.com/users/{username}/followers")


def manejar_cliente(cliente, addr):
    print(f"[NUEVA CONEXION] {addr} conectado.")
    
    usuario_actual = None
    

    while True:
        msg = cliente.recv(1024)
        if not msg:
            break

        msg = msg.decode("utf-8").strip()

        if msg == DISCONNECT_MSG:
            cliente.send("Adiós!".encode("utf-8"))
            break

        
        elif msg == NOWMSG:
            hora = datetime.datetime.now().strftime("%H:%M:%S")
            cliente.send(f"Hora actual: {hora}".encode("utf-8"))


        elif msg.upper() == REPOS:
            if usuario_actual:
                owner, lista = obtener_repos_bd(usuario_actual)
                cliente.send(f"Repos guardados: {lista}".encode("utf-8"))
            else:
                cliente.send("Primero envía un username".encode("utf-8"))


        elif msg.upper() == FOLLOWERS:
            if usuario_actual:
                followers = obtener_followers_bd(usuario_actual)
                cliente.send(f"Followers guardados: {followers}".encode("utf-8"))
            else:
                cliente.send("Primero envía un username".encode("utf-8"))


        else:
            usuario_actual = msg
            print(f"[{addr}] Usuario recibido: {usuario_actual}")

            resultado = obtener_repos_bd(usuario_actual)

            if resultado == "F":
                cliente.send("Usuario no en BD. Consultando API...".encode("utf-8"))

                repos = obtener_repositorios(usuario_actual)
                followers = obtener_followers(usuario_actual)

                if repos:
                    guardar_repos(usuario_actual, repos)
                if followers:
                    guardar_followers(usuario_actual, followers)

                cliente.send("Datos guardados correctamente.".encode("utf-8"))
            else:
                cliente.send(
                    "Usuario encontrado en BD. Envia /REPOS o /FOLLOWERS".encode("utf-8")
                )

    cliente.close()
    print(f"[DESCONECTADO] {addr} desconectado.")



def iniciar_servidor():
    crear_tablas()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(5)

    print(f"[SERVIDOR] Escuchando en {HOST}:{PORT}")

    while True:
        conn, addr = server.accept()
        hilo = th.Thread(target=manejar_cliente, args=(conn, addr))
        hilo.start()
        print(f"[CONEXIONES ACTIVAS] {th.active_count() - 1}")


iniciar_servidor()