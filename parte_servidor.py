import socket
import threading
import random
import time
from datetime import datetime

# config do server
HOST = '127.0.0.1'
PORT = 5000

motorista_status = {
    "conectado": False,
    "em_corrida": False,
    "ultima_chamada": None,
    "posicao_fila": 1
}

lock = threading.Lock()

def receber_comandos(conn):
    global motorista_status

    while True:
        try:
            comando = conn.recv(1024).decode()

            if not comando:
                break

            with lock:

                if comando == ":accept":
                    if motorista_status["ultima_chamada"]:
                        motorista_status["em_corrida"] = True
                        conn.send(f"Você executou: ACCEPT\n".encode())
                    else:
                        conn.send("[INFO] Nenhuma chamada disponível.\n".encode())

                elif comando == ":cancel":
                    motorista_status["em_corrida"] = False
                    motorista_status["ultima_chamada"] = None
                    conn.send(f"Você executou: CANCEL\n".encode())

                elif comando == ":status":
                    status = "EM CORRIDA" if motorista_status["em_corrida"] else "LIVRE"
                    msg = f"[STATUS] Posição: {motorista_status['posicao_fila']} | Estado: {status}\n"
                    conn.send(msg.encode())

                elif comando == ":quit":
                    motorista_status["conectado"] = False
                    conn.send("[INFO] Desconectando...\n".encode())
                    break

        except:
            break

    conn.close()