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

def gerar_chamadas(conn):
    global motorista_status

    while motorista_status["conectado"]:
        time.sleep(random.randint(5, 10))

        with lock:
            if not motorista_status["em_corrida"]:
                distancia_inicio = random.randint(1, 10)
                distancia_corrida = random.randint(5, 30)
                valor = random.randint(20, 100)

                motorista_status["ultima_chamada"] = {
                    "dist_inicio": distancia_inicio,
                    "dist_corrida": distancia_corrida,
                    "valor": valor
                }

                alerta = (
                    f"\n[ALERTA] NOVA CORRIDA!\n"
                    f"Distância até passageiro: {distancia_inicio} km\n"
                    f"Distância da corrida: {distancia_corrida} km\n"
                    f"Valor: R$ {valor}\n"
                    f"Digite :accept para aceitar.\n"
                )

                conn.send(alerta.encode())

                # tempo para aceitar
                time.sleep(8)

                if not motorista_status["em_corrida"]:
                    aumentar = random.choice([True, False])

                    if aumentar:
                        motorista_status["ultima_chamada"]["valor"] += 10
                        conn.send(
                            "[INFO] Passageiro aumentou o valor em R$10!\n".encode()
                        )
                    else:
                        motorista_status["ultima_chamada"] = None
                        conn.send(
                            "[INFO] Passageiro cancelou a corrida.\n".encode()
                        )

def iniciar_servidor():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(1)

    print("Servidor aguardando conexão...")

    conn, addr = server.accept()

    with lock:
        motorista_status["conectado"] = True

    horario = datetime.now().strftime("%H:%M:%S")
    conn.send(f"{horario}: CONECTADO!!\n".encode())

    thread_comandos = threading.Thread(target=receber_comandos, args=(conn,))
    thread_eventos = threading.Thread(target=gerar_chamadas, args=(conn,))

    thread_comandos.start()
    thread_eventos.start()

    thread_comandos.join()
    thread_eventos.join()

    print("Motorista desconectado.")
    server.close()


iniciar_servidor()